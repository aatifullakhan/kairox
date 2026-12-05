# KairoX — AI YouTube Competitor Intelligence Platform

A backend-first SaaS that ingests competitor YouTube videos, auto-transcribes
their audio, and surfaces SEO insights through an async FastAPI API with a
real-time WebSocket event bus.

## Live demo

- **Frontend:** https://aatifullakhan.github.io/kairox/frontend/
- **API docs:** https://kairox-r85l.onrender.com/docs

> Hosted on Render's free tier — the backend spins down after inactivity, so
> the first request after a while can take ~50s to wake up.

## Stack

- **FastAPI** — async REST API
- **SQLAlchemy 2.0 (async) + aiosqlite** — persistence
- **Whisper-compatible transcription** — pluggable backend (see below)
- **WebSockets** — real-time event bus (`video_ingested`, `transcript_ready`,
  `insights_ready`)

## How it works

1. `POST /videos` ingests a competitor video's metadata (url, title,
   channel, description) and immediately returns a `201`.
2. A background task picks the video up, transcribes its audio, and runs a
   lightweight SEO analysis (keyword extraction, tag suggestions, a 0-100
   SEO score, and a short summary).
3. Every stage change is broadcast on `/ws/events` so a dashboard can update
   live instead of polling.
4. `GET /videos/{id}/insights` returns the finished analysis.

## Transcription backend

By default (`KAIROX_FAKE_MODE=1`, the default) transcription is produced
deterministically from the video's own metadata. This keeps the whole
pipeline runnable with zero GPU, zero model downloads, and zero API keys —
which is exactly what's needed on a free hosting tier, and what makes the
test suite fast and deterministic.

Set `KAIROX_FAKE_MODE=0` and install the optional `faster-whisper` package
to transcribe real audio files via `app.transcription.transcribe_audio`.

## Running locally

```bash
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Then open `http://localhost:8000/docs` for the interactive API, or connect a
WebSocket client to `ws://localhost:8000/ws/events`.

## Tests

```bash
pip install -r requirements.txt
pytest
```

## Docker

```bash
docker build -t kairox .
docker run -p 8000:8000 kairox
```
