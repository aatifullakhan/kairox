import json
from contextlib import asynccontextmanager

from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.db import get_session, init_db
from app.events import event_bus
from app.insights import analyze
from app.models import Video, VideoStatus
from app.schemas import InsightsOut, VideoCreate, VideoOut
from app.transcription import transcribe


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="KairoX",
    version="0.1.0",
    description=(
        "Backend-first SaaS that ingests competitor YouTube videos, "
        "auto-transcribes them, and surfaces SEO insights through async "
        "FastAPI APIs with a real-time WebSocket event bus."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok", "fake_mode": settings.fake_mode}


async def _process_video(video_id: int) -> None:
    """Background pipeline: transcribe -> analyze -> broadcast events."""
    async for session in get_session():
        video = await session.get(Video, video_id)
        if video is None:
            return

        video.status = VideoStatus.TRANSCRIBING
        await session.commit()

        transcript = transcribe(video.title, video.description)
        video.transcript = transcript
        video.status = VideoStatus.TRANSCRIBED
        await session.commit()
        await event_bus.broadcast(
            "transcript_ready", {"video_id": video.id, "transcript": transcript}
        )

        insights = analyze(video.title, video.description, transcript)
        video.insights_json = json.dumps(insights)
        video.status = VideoStatus.ANALYZED
        await session.commit()
        await event_bus.broadcast(
            "insights_ready", {"video_id": video.id, "insights": insights}
        )
        return


@app.post("/videos", response_model=VideoOut, status_code=201)
async def ingest_video(
    payload: VideoCreate,
    background_tasks: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> Video:
    video = Video(
        url=payload.url,
        title=payload.title,
        channel=payload.channel,
        description=payload.description,
        status=VideoStatus.INGESTED,
    )
    session.add(video)
    await session.commit()
    await session.refresh(video)

    await event_bus.broadcast(
        "video_ingested",
        {"video_id": video.id, "title": video.title, "channel": video.channel},
    )
    background_tasks.add_task(_process_video, video.id)
    return video


@app.get("/videos", response_model=list[VideoOut])
async def list_videos(session: AsyncSession = Depends(get_session)) -> list[Video]:
    result = await session.execute(select(Video).order_by(Video.id.desc()))
    return list(result.scalars().all())


@app.get("/videos/{video_id}", response_model=VideoOut)
async def get_video(video_id: int, session: AsyncSession = Depends(get_session)) -> Video:
    video = await session.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    return video


@app.get("/videos/{video_id}/insights", response_model=InsightsOut)
async def get_insights(video_id: int, session: AsyncSession = Depends(get_session)) -> dict:
    video = await session.get(Video, video_id)
    if video is None:
        raise HTTPException(status_code=404, detail="Video not found")
    if not video.insights_json:
        raise HTTPException(status_code=409, detail="Insights not ready yet")
    data = json.loads(video.insights_json)
    return {"video_id": video.id, **data}


@app.websocket("/ws/events")
async def ws_events(websocket: WebSocket) -> None:
    await event_bus.connect(websocket)
    try:
        while True:
            # Clients don't need to send anything; this just keeps the
            # connection open and lets us detect disconnects promptly.
            await websocket.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        await event_bus.disconnect(websocket)
