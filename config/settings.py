import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    APP_NAME: str = "Shorts Automation Service"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./shorts_automation.db"

    # File paths
    UPLOAD_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend", "static", "uploads")
    OUTPUT_DIR: str = os.path.join(os.path.dirname(os.path.dirname(__file__)), "backend", "static", "outputs")

    # YouTube API
    YOUTUBE_CLIENT_ID: str = ""
    YOUTUBE_CLIENT_SECRET: str = ""
    YOUTUBE_REDIRECT_URI: str = "http://localhost:8000/api/youtube/callback"

    # AI Script Generation (Claude API)
    ANTHROPIC_API_KEY: str = ""

    # TTS Settings
    TTS_LANGUAGE: str = "ko"
    TTS_SLOW: bool = False

    # Video Settings
    VIDEO_WIDTH: int = 1080
    VIDEO_HEIGHT: int = 1920
    VIDEO_FPS: int = 30
    VIDEO_MAX_DURATION: int = 60  # seconds

    # Scheduler
    SCHEDULER_ENABLED: bool = True

    class Config:
        env_file = ".env"


settings = Settings()
