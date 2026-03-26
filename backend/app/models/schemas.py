from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProjectCreate(BaseModel):
    title: str
    topic: str
    youtube_title: Optional[str] = None
    youtube_description: Optional[str] = None
    youtube_tags: Optional[str] = None  # comma-separated tags


class ProjectUpdate(BaseModel):
    title: Optional[str] = None
    topic: Optional[str] = None
    script: Optional[str] = None
    youtube_title: Optional[str] = None
    youtube_description: Optional[str] = None
    youtube_tags: Optional[str] = None
    scheduled_at: Optional[datetime] = None


class ProjectResponse(BaseModel):
    id: int
    title: str
    topic: Optional[str]
    script: Optional[str]
    status: str
    video_path: Optional[str]
    audio_path: Optional[str]
    thumbnail_path: Optional[str]
    youtube_video_id: Optional[str]
    youtube_title: Optional[str]
    youtube_description: Optional[str]
    youtube_tags: Optional[str]
    scheduled_at: Optional[datetime]
    published_at: Optional[datetime]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]


class ScriptGenerateRequest(BaseModel):
    topic: str
    style: str = "informative"  # informative, funny, educational, dramatic
    duration: int = 30  # target duration in seconds
    language: str = "ko"


class ScriptGenerateResponse(BaseModel):
    script: str
    estimated_duration: int


class VideoGenerateRequest(BaseModel):
    project_id: int
    background_color: str = "#000000"
    font_size: int = 60
    font_color: str = "#FFFFFF"
    text_position: str = "center"  # top, center, bottom
    add_subtitles: bool = True


class ScheduleCreate(BaseModel):
    project_id: int
    cron_expression: str
    is_active: bool = True


class NewsUrlRequest(BaseModel):
    url: str
    style: str = "informative"
    duration: int = 30
    language: str = "ko"
    auto_generate: bool = True  # auto-run full pipeline after scraping


class YouTubeUploadRequest(BaseModel):
    project_id: int
    title: Optional[str] = None
    description: Optional[str] = None
    tags: Optional[list[str]] = None
    privacy_status: str = "private"  # private, public, unlisted
