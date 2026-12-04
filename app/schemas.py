from pydantic import BaseModel, ConfigDict

from app.models import VideoStatus


class VideoCreate(BaseModel):
    url: str
    title: str
    channel: str
    description: str = ""


class VideoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    title: str
    channel: str
    description: str
    status: VideoStatus
    transcript: str


class InsightsOut(BaseModel):
    video_id: int
    word_count: int
    top_keywords: list[str]
    suggested_tags: list[str]
    seo_score: int
    summary: str
