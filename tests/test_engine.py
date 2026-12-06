import numpy as np
import pytest

from wilga_wyoming.engine import VoiceCatalog, to_pcm16


def test_default_voice_follows_first_language():
    assert VoiceCatalog(["pl", "en"], None).default_voice.name == "dorota"
    assert VoiceCatalog(["en", "pl"], None).default_voice.name == "emma"


def test_explicit_default_voice():
    assert VoiceCatalog(["pl", "en"], "marta").default_voice.name == "marta"


def test_unknown_default_voice_is_rejected():
    with pytest.raises(ValueError):
        VoiceCatalog(["pl"], "emma")


def test_find_voice():
    cat = VoiceCatalog(["pl", "en"], "marta")
    assert cat.find_voice("JERZY").name == "jerzy"
    assert cat.find_voice("nobody").name == "marta"
    assert cat.find_voice(None, "en-US").name == "emma"
    assert cat.find_voice(None, "pl_PL").name == "marta"
    assert cat.find_voice(None, "de").name == "marta"


def test_voice_locale_and_description():
    voice = VoiceCatalog(["pl"], None).voices[0]
    assert voice.locale == "pl_PL"
    assert voice.description == "Dorota (pl_PL)"


def test_to_pcm16_clips_and_scales():
    pcm = np.frombuffer(to_pcm16(np.array([0.0, 1.0, -1.0, 2.0], dtype=np.float32)), dtype="<i2")
    assert pcm.tolist() == [0, 32767, -32767, 32767]
