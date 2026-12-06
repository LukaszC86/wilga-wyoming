"""Runs the real Wilga models. Needs internet on first run (Hugging Face download).

Enabled with WILGA_REAL_MODELS=1 (done in CI)."""

import os

import numpy as np
import pytest

pytestmark = pytest.mark.skipif(os.environ.get("WILGA_REAL_MODELS") != "1", reason="set WILGA_REAL_MODELS=1")


@pytest.fixture(scope="module")
def real_engine():
    from wilga_wyoming.engine import WilgaEngine

    return WilgaEngine(["pl", "en"], "marta", threads=2)


@pytest.mark.parametrize(
    ("text", "voice"),
    [
        ("Temperatura w salonie: 21,5°C. Wywóz śmieci jutro o 7:00.", "marta"),
        ("Ktoś dzwoni do drzwi!", "jerzy"),
        ("The washing machine has finished.", "emma"),
    ],
)
def test_speaks(real_engine, text, voice):
    audio = real_engine.synthesize(text, real_engine.find_voice(voice))
    assert audio.dtype == np.float32
    assert 0.5 < len(audio) / 24000 < 15
    assert np.isfinite(audio).all() and np.abs(audio).max() <= 1.0


def test_nothing_to_pronounce(real_engine):
    assert real_engine.synthesize("...", real_engine.default_voice).size == 0
