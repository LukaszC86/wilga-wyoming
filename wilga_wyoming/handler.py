"""Wyoming event handler: describe, synthesize and streaming synthesis."""

from __future__ import annotations

import asyncio
import logging
import time

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Attribution, Describe, Info, TtsProgram, TtsVoice
from wyoming.server import AsyncEventHandler
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
)

from . import __version__
from .engine import CHANNELS, SAMPLE_RATE, SAMPLE_WIDTH, Engine, Voice, to_pcm16

_LOGGER = logging.getLogger(__name__)

WILGA_ATTRIBUTION = Attribution(name="lion-ai", url="https://huggingface.co/lion-ai/wilga")
SERVER_ATTRIBUTION = Attribution(name="LukaszC86", url="https://github.com/LukaszC86/wilga-wyoming")
CHUNK_SAMPLES = SAMPLE_RATE // 10  # 100 ms per audio-chunk
SILENCE = b"\x00\x00" * (SAMPLE_RATE // 10)


def build_info(engine: Engine, wilga_version: str | None = None) -> Info:
    voices = [
        TtsVoice(
            name=voice.name,
            description=voice.description,
            attribution=WILGA_ATTRIBUTION,
            installed=True,
            version=wilga_version,
            languages=[voice.locale],
        )
        for voice in engine.voices
    ]
    return Info(
        tts=[
            TtsProgram(
                name="wilga",
                description="Wilga – small Polish and English text-to-speech",
                attribution=SERVER_ATTRIBUTION,
                installed=True,
                version=__version__,
                voices=voices,
                supports_synthesize_streaming=True,
            )
        ]
    )


class WilgaEventHandler(AsyncEventHandler):
    """One client connection."""

    def __init__(self, info: Info, engine: Engine, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.info = info
        self.engine = engine
        self._streaming = False
        self._stream_voice: Voice | None = None
        self._stream_text = ""

    async def handle_event(self, event: Event) -> bool:
        try:
            return await self._handle(event)
        except Exception as err:  # report to the client instead of dropping the connection
            _LOGGER.exception("Error handling %s", event.type)
            await self.write_event(Error(text=str(err), code=err.__class__.__name__).event())
            return False

    async def _handle(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self.info.event())
            return True

        if SynthesizeStart.is_type(event.type):
            start = SynthesizeStart.from_event(event)
            self._streaming = True
            self._stream_text = ""
            self._stream_voice = self._voice(start.voice)
            _LOGGER.debug("Streaming started, voice %s", self._stream_voice.name)
            return True

        if SynthesizeChunk.is_type(event.type):
            if not self._streaming or self._stream_voice is None:
                return True
            self._stream_text += SynthesizeChunk.from_event(event).text
            await self._speak_finished_sentences(self._stream_voice)
            return True

        if Synthesize.is_type(event.type):
            if self._streaming:
                return True  # the full text sent for backwards compatibility; already handled by chunks
            synthesize = Synthesize.from_event(event)
            await self._speak(synthesize.text, self._voice(synthesize.voice))
            return True

        if SynthesizeStop.is_type(event.type):
            if self._streaming and self._stream_voice is not None:
                rest = self._stream_text.strip()
                if rest:
                    await self._speak(rest, self._stream_voice)
            self._streaming = False
            self._stream_text = ""
            await self.write_event(SynthesizeStopped().event())
            _LOGGER.debug("Streaming stopped")
            return True

        return True

    def _voice(self, requested) -> Voice:
        if requested is None:
            return self.engine.default_voice
        return self.engine.find_voice(requested.name, requested.language)

    async def _speak_finished_sentences(self, voice: Voice) -> None:
        """Speak every complete sentence in the stream buffer, keep the unfinished last one."""
        parts = self.engine.sentences(self._stream_text, voice.language)
        if len(parts) < 2:
            return
        trailing = " " if self._stream_text[-1:].isspace() else ""
        self._stream_text = parts[-1] + trailing
        await self._speak(" ".join(parts[:-1]), voice)

    async def _speak(self, text: str, voice: Voice) -> None:
        started = time.monotonic()
        audio = await asyncio.to_thread(self.engine.synthesize, text, voice)
        pcm = to_pcm16(audio) if audio.size else SILENCE
        _LOGGER.debug(
            "Spoke %d chars with %s: %.2f s of audio in %.3f s",
            len(text),
            voice.name,
            len(pcm) / (SAMPLE_RATE * SAMPLE_WIDTH),
            time.monotonic() - started,
        )
        fmt = {"rate": SAMPLE_RATE, "width": SAMPLE_WIDTH, "channels": CHANNELS}
        await self.write_event(AudioStart(**fmt).event())
        step = CHUNK_SAMPLES * SAMPLE_WIDTH
        for i in range(0, len(pcm), step):
            await self.write_event(AudioChunk(audio=pcm[i : i + step], **fmt).event())
        await self.write_event(AudioStop().event())
