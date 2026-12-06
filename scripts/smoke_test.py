"""Connects to a running server, lists voices and synthesizes a Polish sentence.

Usage: python scripts/smoke_test.py [tcp://127.0.0.1:10200] [out.wav]"""

import asyncio
import sys
import time
import wave

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncClient
from wyoming.info import Describe, Info
from wyoming.tts import Synthesize, SynthesizeVoice

TEXT = "Dzień dobry! Temperatura w salonie wynosi 21,5°C, a wywóz śmieci jest jutro o 7:00."


async def main(uri: str, out: str | None) -> None:
    async with AsyncClient.from_uri(uri) as client:
        await client.write_event(Describe().event())
        info = Info.from_event(await client.read_event())
        voices = [v.name for v in info.tts[0].voices]
        print("voices:", ", ".join(voices))
        assert "marta" in voices

    async with AsyncClient.from_uri(uri) as client:
        started = time.monotonic()
        await client.write_event(Synthesize(TEXT, voice=SynthesizeVoice(name="marta")).event())
        audio, rate = b"", 0
        while True:
            event = await client.read_event()
            assert event is not None, "connection closed"
            if AudioStart.is_type(event.type):
                rate = AudioStart.from_event(event).rate
            elif AudioChunk.is_type(event.type):
                audio += AudioChunk.from_event(event).audio
            elif AudioStop.is_type(event.type):
                break
        elapsed = time.monotonic() - started
    seconds = len(audio) / (rate * 2)
    print(f"{seconds:.2f} s of audio in {elapsed:.2f} s ({seconds / elapsed:.0f}x real time)")
    assert seconds > 2, "audio too short"
    if out:
        with wave.open(out, "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(audio)
        print("saved", out)


if __name__ == "__main__":
    asyncio.run(
        main(sys.argv[1] if len(sys.argv) > 1 else "tcp://127.0.0.1:10200", sys.argv[2] if len(sys.argv) > 2 else None)
    )
