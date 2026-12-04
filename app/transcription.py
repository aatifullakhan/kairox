"""Audio transcription backend.

In fake mode (the default -- see app.config.Settings.fake_mode) we produce a
deterministic, plausible-looking transcript derived from the video's
metadata. This keeps the whole pipeline runnable with zero GPU, zero model
downloads and zero API keys, which is what a free hosting tier needs.

When fake mode is turned off and the optional `faster-whisper` dependency is
installed, `transcribe_audio` will use it to transcribe a real audio file at
`audio_path`. The ingestion endpoint in this demo never downloads real
audio, so wiring a real audio source in is the one piece left for a
production deployment.
"""
from __future__ import annotations

import hashlib

from app.config import settings

_FILLER_SENTENCES = [
    "In this video we take a close look at {topic}.",
    "A lot of creators are getting {topic} wrong, so let's break it down.",
    "Here's the step-by-step workflow we use for {topic} on our channel.",
    "By the end of this video you'll understand exactly how {topic} works.",
    "Let's compare a few approaches to {topic} and see which one wins.",
]


def _topic_from_title(title: str) -> str:
    words = [w.strip(".,!?").lower() for w in title.split() if len(w) > 3]
    return " ".join(words[:4]) if words else "this topic"


def fake_transcribe(title: str, description: str) -> str:
    """Deterministically "transcribe" a video from its metadata.

    Deterministic (hash-seeded) rather than random so the same video always
    produces the same transcript -- useful for tests and for demoing a
    stable pipeline.
    """
    topic = _topic_from_title(title)
    seed = int(hashlib.sha256(title.encode("utf-8")).hexdigest(), 16)
    lines = []
    for i, template in enumerate(_FILLER_SENTENCES):
        if (seed >> i) & 1 or i == 0:
            lines.append(template.format(topic=topic))
    if description:
        lines.append(description.strip())
    return " ".join(lines)


def transcribe_audio(audio_path: str) -> str:
    """Transcribe a real audio file using faster-whisper, if available."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "faster-whisper is not installed; set KAIROX_FAKE_MODE=1 or "
            "install the optional 'faster-whisper' extra."
        ) from exc

    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path)
    return " ".join(segment.text.strip() for segment in segments)


def transcribe(title: str, description: str, audio_path: str | None = None) -> str:
    if settings.fake_mode or audio_path is None:
        return fake_transcribe(title, description)
    return transcribe_audio(audio_path)
