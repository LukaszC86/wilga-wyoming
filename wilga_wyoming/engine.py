"""Wilga models and voices, behind a small interface the handler can use."""

from __future__ import annotations

import logging
import os
import threading
from dataclasses import dataclass
from typing import Protocol

import numpy as np

_LOGGER = logging.getLogger(__name__)

SAMPLE_RATE = 24000
SAMPLE_WIDTH = 2
CHANNELS = 1

# Wilga's voices per language, in the model's order. Kept here so `describe` works before models load.
VOICES: dict[str, tuple[str, ...]] = {
    "pl": ("dorota", "marta", "zosia", "nela", "tomasz", "kuba", "jerzy"),
    "en": ("emma", "james", "henry"),
}
DEFAULT_VOICE = {"pl": "dorota", "en": "emma"}
LOCALES = {"pl": "pl_PL", "en": "en_US"}
GENDERS = {
    "dorota": "female",
    "marta": "female",
    "zosia": "female",
    "nela": "female",
    "tomasz": "male",
    "kuba": "male",
    "jerzy": "male",
    "emma": "female",
    "james": "male",
    "henry": "male",
}


@dataclass(frozen=True)
class Voice:
    name: str
    language: str  # "pl" or "en"

    @property
    def locale(self) -> str:
        return LOCALES[self.language]

    @property
    def description(self) -> str:
        return f"{self.name.capitalize()} ({self.locale})"


@dataclass(frozen=True)
class SpeechOptions:
    speed: float = 1.0
    pitch_shift: float = 0.0
    pitch_range: float = 1.0
    sentence_gap: float = 0.0


class Engine(Protocol):
    """What the Wyoming handler needs from a synthesizer."""

    voices: list[Voice]
    default_voice: Voice

    def find_voice(self, name: str | None, language: str | None = None) -> Voice: ...

    def synthesize(self, text: str, voice: Voice) -> np.ndarray:
        """Text -> float32 mono audio at SAMPLE_RATE. Empty array if nothing can be read."""
        ...

    def sentences(self, text: str, language: str) -> list[str]: ...


class VoiceCatalog:
    """Voice lookup shared by the real engine and test fakes."""

    def __init__(self, languages: list[str], default_voice: str | None) -> None:
        self.voices = [Voice(name, lang) for lang in languages for name in VOICES[lang]]
        if not self.voices:
            raise ValueError("no languages selected")
        by_name = {v.name: v for v in self.voices}
        if default_voice and default_voice not in by_name:
            raise ValueError(f"unknown default voice {default_voice!r}; choose from {sorted(by_name)}")
        self._by_name = by_name
        self.default_voice = by_name[default_voice] if default_voice else by_name[DEFAULT_VOICE[languages[0]]]

    def find_voice(self, name: str | None, language: str | None = None) -> Voice:
        if name:
            voice = self._by_name.get(name.lower())
            if voice is not None:
                return voice
            _LOGGER.warning("Unknown voice %r, using %s", name, self.default_voice.name)
        if language:
            lang = language.lower().replace("-", "_").split("_")[0]
            if lang == self.default_voice.language:
                return self.default_voice
            if lang in VOICES and DEFAULT_VOICE[lang] in self._by_name:
                return self._by_name[DEFAULT_VOICE[lang]]
        return self.default_voice


class WilgaEngine(VoiceCatalog):
    """Loads one Wilga model per language (ONNX Runtime, CPU) and speaks with it."""

    def __init__(
        self,
        languages: list[str],
        default_voice: str | None = None,
        options: SpeechOptions | None = None,
        threads: int | None = None,
        model_dir: str | None = None,
    ) -> None:
        super().__init__(languages, default_voice)
        import wilga  # imported here so tests can run without the models

        self._wilga = wilga
        self.options = options or SpeechOptions()
        self.version = wilga.__version__
        self._models = {}
        self._locks = {}
        for lang in languages:
            local = os.path.join(model_dir, lang) if model_dir else None
            _LOGGER.info("Loading Wilga model %s%s", lang, f" from {local}" if local else "")
            self._models[lang] = wilga.Wilga(lang, model_dir=local, threads=threads)
            self._locks[lang] = threading.Lock()
        _LOGGER.info("Loaded %d voices: %s", len(self.voices), ", ".join(v.name for v in self.voices))

    def sentences(self, text: str, language: str) -> list[str]:
        return self._wilga.sentences(text, language)

    def synthesize(self, text: str, voice: Voice) -> np.ndarray:
        model = self._models[voice.language]
        o = self.options
        try:
            with self._locks[voice.language]:
                return model.speak(
                    text,
                    voice=voice.name,
                    speed=o.speed,
                    pitch_shift=o.pitch_shift,
                    pitch_range=o.pitch_range,
                    sentence_gap=o.sentence_gap,
                )
        except self._wilga.NothingToPronounce:
            return np.zeros(0, dtype=np.float32)


def to_pcm16(audio: np.ndarray) -> bytes:
    """Float samples in [-1, 1] -> little-endian 16-bit PCM."""
    return (np.clip(audio, -1.0, 1.0) * 32767).round().astype("<i2").tobytes()
