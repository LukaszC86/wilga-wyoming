"""Shared fixtures: a Wyoming server backed by a fake engine (no models needed)."""

from __future__ import annotations

import asyncio
import re
from functools import partial

import numpy as np
import pytest
from wyoming.server import AsyncTcpServer

from wilga_wyoming.engine import SAMPLE_RATE, Voice, VoiceCatalog
from wilga_wyoming.handler import WilgaEventHandler, build_info


class FakeEngine(VoiceCatalog):
    """0.01 s of audio per character; records what it was asked to speak."""

    def __init__(self, languages=("pl", "en"), default_voice=None):
        super().__init__(list(languages), default_voice)
        self.calls: list[tuple[str, str]] = []

    def sentences(self, text, language):
        return [p for p in re.split(r"(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ0-9])", text.strip()) if p]

    def synthesize(self, text: str, voice: Voice) -> np.ndarray:
        self.calls.append((text, voice.name))
        if not any(c.isalnum() for c in text):
            return np.zeros(0, dtype=np.float32)
        return np.full(int(len(text) * SAMPLE_RATE * 0.01), 0.5, dtype=np.float32)


@pytest.fixture
def engine():
    return FakeEngine()


@pytest.fixture
async def server(engine, unused_tcp_port):
    srv = AsyncTcpServer("127.0.0.1", unused_tcp_port)
    await srv.start(partial(WilgaEventHandler, build_info(engine, "test"), engine))
    yield srv
    await srv.stop()
    await asyncio.sleep(0)
