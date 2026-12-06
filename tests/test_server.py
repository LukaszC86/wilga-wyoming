"""End-to-end over TCP, the way Home Assistant talks to the server."""

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.info import Describe, Info
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
    SynthesizeVoice,
)


async def _read_until(client, stop_type):
    events = []
    while True:
        event = await client.read_event()
        assert event is not None, "connection closed"
        events.append(event)
        if stop_type(event.type):
            return events


def _audio(events):
    return b"".join(AudioChunk.from_event(e).audio for e in events if AudioChunk.is_type(e.type))


async def test_describe_lists_all_voices(server):
    async with AsyncTcpClient(server.host, server.port) as client:
        await client.write_event(Describe().event())
        info = Info.from_event(await client.read_event())
    tts = info.tts[0]
    assert tts.supports_synthesize_streaming
    names = {v.name for v in tts.voices}
    assert names == {"dorota", "marta", "zosia", "nela", "tomasz", "kuba", "jerzy", "emma", "james", "henry"}
    assert {lang for v in tts.voices for lang in v.languages} == {"pl_PL", "en_US"}
    assert all(v.installed for v in tts.voices)


async def test_synthesize_with_voice(server, engine):
    async with AsyncTcpClient(server.host, server.port) as client:
        await client.write_event(Synthesize("Dzień dobry!", voice=SynthesizeVoice(name="marta")).event())
        events = await _read_until(client, AudioStop.is_type)
    start = AudioStart.from_event(events[0])
    assert (start.rate, start.width, start.channels) == (24000, 2, 1)
    assert len(_audio(events)) == int(12 * 24000 * 0.01) * 2
    assert engine.calls == [("Dzień dobry!", "marta")]


async def test_synthesize_without_voice_uses_default(server, engine):
    async with AsyncTcpClient(server.host, server.port) as client:
        await client.write_event(Synthesize("Test.").event())
        await _read_until(client, AudioStop.is_type)
    assert engine.calls[0][1] == "dorota"


async def test_unpronounceable_text_gives_short_silence(server):
    async with AsyncTcpClient(server.host, server.port) as client:
        await client.write_event(Synthesize("...").event())
        events = await _read_until(client, AudioStop.is_type)
    audio = _audio(events)
    assert audio and set(audio) == {0}


async def test_streaming_speaks_sentence_by_sentence(server, engine):
    async with AsyncTcpClient(server.host, server.port) as client:
        await client.write_event(SynthesizeStart(voice=SynthesizeVoice(name="kuba")).event())
        for chunk in ["Pierwsze zda", "nie. Drugie ", "zdanie! Trze", "cie"]:
            await client.write_event(SynthesizeChunk(text=chunk).event())
        await client.write_event(
            Synthesize("Pierwsze zdanie. Drugie zdanie! Trzecie", voice=SynthesizeVoice(name="kuba")).event()
        )
        await client.write_event(SynthesizeStop().event())
        events = await _read_until(client, SynthesizeStopped.is_type)
    assert [text for text, _ in engine.calls] == ["Pierwsze zdanie.", "Drugie zdanie!", "Trzecie"]
    assert {voice for _, voice in engine.calls} == {"kuba"}
    assert sum(AudioStart.is_type(e.type) for e in events) == 3
