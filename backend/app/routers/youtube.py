"""YouTube integration API routes."""

from datetime import datetime
from fastapi import APIRouter, HTTPException
from fastapi.responses import RedirectResponse
from backend.app.models.database import database, projects
from backend.app.models.schemas import YouTubeUploadRequest
from backend.app.services.youtube_service import (
    get_auth_url,
    handle_oauth_callback,
    upload_video,
    is_authenticated,
)

router = APIRouter(prefix="/api/youtube", tags=["youtube"])


@router.get("/status")
async def youtube_status():
    """Check YouTube connection status."""
    return {"connected": is_authenticated()}


@router.get("/auth")
async def youtube_auth():
    """Start YouTube OAuth2 flow."""
    try:
        url = get_auth_url()
        return {"auth_url": url}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to generate auth URL: {str(e)}")


@router.get("/callback")
async def youtube_callback(code: str):
    """Handle YouTube OAuth2 callback."""
    try:
        result = handle_oauth_callback(code)
        return RedirectResponse(url="/?youtube=connected")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OAuth callback failed: {str(e)}")


@router.post("/upload")
async def upload_to_youtube(request: YouTubeUploadRequest):
    """Upload a project's video to YouTube."""
    if not is_authenticated():
        raise HTTPException(status_code=401, detail="YouTube account not connected")

    row = await database.fetch_one(
        projects.select().where(projects.c.id == request.project_id)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    row_dict = dict(row._mapping)
    if not row_dict.get("video_path"):
        raise HTTPException(status_code=400, detail="No video found. Generate video first.")

    title = request.title or row_dict.get("youtube_title") or row_dict["title"]
    description = request.description or row_dict.get("youtube_description", "")
    tags = request.tags or (row_dict.get("youtube_tags", "").split(",") if row_dict.get("youtube_tags") else [])

    try:
        await database.execute(
            projects.update()
            .where(projects.c.id == request.project_id)
            .values(status="uploading", updated_at=datetime.utcnow())
        )

        result = await upload_video(
            video_path=row_dict["video_path"],
            title=title,
            description=description,
            tags=tags,
            privacy_status=request.privacy_status,
        )

        await database.execute(
            projects.update()
            .where(projects.c.id == request.project_id)
            .values(
                youtube_video_id=result["video_id"],
                status="published",
                published_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
            )
        )

        return result
    except Exception as e:
        await database.execute(
            projects.update()
            .where(projects.c.id == request.project_id)
            .values(status="failed", updated_at=datetime.utcnow())
        )
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
