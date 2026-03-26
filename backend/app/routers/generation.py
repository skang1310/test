"""Script, TTS, and video generation API routes."""

from datetime import datetime
from fastapi import APIRouter, HTTPException, BackgroundTasks
from backend.app.models.database import database, projects
from backend.app.models.schemas import ScriptGenerateRequest, VideoGenerateRequest, NewsUrlRequest
from backend.app.services.script_generator import generate_script_with_api, generate_script_from_news
from backend.app.services.news_scraper import scrape_news_article
from backend.app.services.tts_service import generate_tts
from backend.app.services.video_generator import generate_video, generate_thumbnail

router = APIRouter(prefix="/api/generate", tags=["generation"])


@router.post("/script")
async def generate_script(request: ScriptGenerateRequest):
    """Generate a script for YouTube Shorts."""
    result = await generate_script_with_api(
        topic=request.topic,
        style=request.style,
        duration=request.duration,
        language=request.language,
    )
    return result


@router.post("/script/{project_id}")
async def generate_and_save_script(project_id: int, request: ScriptGenerateRequest):
    """Generate a script and save it to a project."""
    row = await database.fetch_one(projects.select().where(projects.c.id == project_id))
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    result = await generate_script_with_api(
        topic=request.topic,
        style=request.style,
        duration=request.duration,
        language=request.language,
    )

    await database.execute(
        projects.update()
        .where(projects.c.id == project_id)
        .values(script=result["script"], updated_at=datetime.utcnow())
    )

    return {"project_id": project_id, **result}


@router.post("/tts/{project_id}")
async def generate_project_tts(project_id: int):
    """Generate TTS audio for a project's script."""
    row = await database.fetch_one(projects.select().where(projects.c.id == project_id))
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    row_dict = dict(row._mapping)
    if not row_dict.get("script"):
        raise HTTPException(status_code=400, detail="Project has no script. Generate a script first.")

    audio_path = await generate_tts(row_dict["script"])

    await database.execute(
        projects.update()
        .where(projects.c.id == project_id)
        .values(audio_path=audio_path, updated_at=datetime.utcnow())
    )

    return {"project_id": project_id, "audio_path": audio_path}


async def _generate_video_task(project_id: int, request: VideoGenerateRequest):
    """Background task for video generation."""
    try:
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(status="generating", updated_at=datetime.utcnow())
        )

        row = await database.fetch_one(projects.select().where(projects.c.id == project_id))
        row_dict = dict(row._mapping)

        video_path = await generate_video(
            script=row_dict["script"],
            audio_path=row_dict["audio_path"],
            project_id=project_id,
            bg_color=request.background_color,
            font_size=request.font_size,
            font_color=request.font_color,
            text_position=request.text_position,
            add_subtitles=request.add_subtitles,
        )

        thumb_path = await generate_thumbnail(row_dict["title"], project_id)

        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(
                video_path=video_path,
                thumbnail_path=thumb_path,
                status="ready",
                updated_at=datetime.utcnow(),
            )
        )
    except Exception as e:
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(status="failed", updated_at=datetime.utcnow())
        )
        raise e


@router.post("/video/{project_id}")
async def generate_project_video(
    project_id: int,
    request: VideoGenerateRequest,
    background_tasks: BackgroundTasks,
):
    """Generate video for a project (runs in background)."""
    row = await database.fetch_one(projects.select().where(projects.c.id == project_id))
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    row_dict = dict(row._mapping)
    if not row_dict.get("script"):
        raise HTTPException(status_code=400, detail="No script found. Generate a script first.")
    if not row_dict.get("audio_path"):
        raise HTTPException(status_code=400, detail="No audio found. Generate TTS first.")

    background_tasks.add_task(_generate_video_task, project_id, request)
    return {"project_id": project_id, "status": "generating", "message": "Video generation started"}


@router.post("/full-pipeline/{project_id}")
async def full_pipeline(
    project_id: int,
    background_tasks: BackgroundTasks,
):
    """Run the full pipeline: script -> TTS -> video generation."""
    row = await database.fetch_one(projects.select().where(projects.c.id == project_id))
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")

    row_dict = dict(row._mapping)

    await database.execute(
        projects.update()
        .where(projects.c.id == project_id)
        .values(status="generating", updated_at=datetime.utcnow())
    )

    # Step 1: Generate script if not exists
    if not row_dict.get("script"):
        result = await generate_script_with_api(
            topic=row_dict.get("topic", row_dict["title"]),
            style="informative",
            duration=30,
            language="ko",
        )
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(script=result["script"], updated_at=datetime.utcnow())
        )
        script = result["script"]
    else:
        script = row_dict["script"]

    # Step 2: Generate TTS
    audio_path = await generate_tts(script)
    await database.execute(
        projects.update()
        .where(projects.c.id == project_id)
        .values(audio_path=audio_path, updated_at=datetime.utcnow())
    )

    # Step 3: Generate video in background
    request = VideoGenerateRequest(project_id=project_id)
    background_tasks.add_task(_generate_video_task, project_id, request)

    return {"project_id": project_id, "status": "generating", "message": "Full pipeline started"}


@router.post("/from-url")
async def generate_from_news_url(
    request: NewsUrlRequest,
    background_tasks: BackgroundTasks,
):
    """One-click: News URL -> scrape -> project -> script -> TTS -> video.

    The main entry point for URL-based Shorts automation.
    Accepts a news URL and runs the entire pipeline automatically.
    """
    # Step 1: Scrape the news article
    try:
        article = await scrape_news_article(request.url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to scrape URL: {str(e)}")

    if not article.get("title"):
        raise HTTPException(status_code=400, detail="Could not extract article title from URL")

    title = article["title"]
    content = article.get("content", "")
    keywords = article.get("keywords", "")

    # Step 2: Create project automatically
    project_id = await database.execute(
        projects.insert().values(
            title=title[:200],
            topic=title,
            source_url=request.url,
            youtube_title=title[:100],
            youtube_description=f"원문: {request.url}\n\n{article.get('description', '')}",
            youtube_tags=keywords[:500] if keywords else "shorts,뉴스,news",
            status="generating",
        )
    )

    # Step 3: Generate script from news content
    try:
        script_result = await generate_script_from_news(
            title=title,
            content=content,
            style=request.style,
            duration=request.duration,
            language=request.language,
        )
        script = script_result["script"]

        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(script=script, updated_at=datetime.utcnow())
        )
    except Exception as e:
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(status="failed", updated_at=datetime.utcnow())
        )
        raise HTTPException(status_code=500, detail=f"Script generation failed: {str(e)}")

    if not request.auto_generate:
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(status="draft", updated_at=datetime.utcnow())
        )
        return {
            "project_id": project_id,
            "title": title,
            "script": script,
            "status": "draft",
            "message": "Project created with script. Run pipeline manually.",
        }

    # Step 4: Generate TTS
    try:
        audio_path = await generate_tts(script, language=request.language)
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(audio_path=audio_path, updated_at=datetime.utcnow())
        )
    except Exception as e:
        await database.execute(
            projects.update()
            .where(projects.c.id == project_id)
            .values(status="failed", updated_at=datetime.utcnow())
        )
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {str(e)}")

    # Step 5: Generate video in background
    video_request = VideoGenerateRequest(project_id=project_id)
    background_tasks.add_task(_generate_video_task, project_id, video_request)

    return {
        "project_id": project_id,
        "title": title,
        "script": script,
        "source_url": request.url,
        "status": "generating",
        "message": "News article scraped and pipeline started. Video is generating in background.",
    }


@router.post("/scrape-preview")
async def scrape_preview(url: str):
    """Preview what will be extracted from a news URL before running the pipeline."""
    try:
        article = await scrape_news_article(url)
        return {
            "title": article.get("title", ""),
            "content_preview": article.get("content", "")[:500],
            "content_length": len(article.get("content", "")),
            "description": article.get("description", ""),
            "keywords": article.get("keywords", ""),
            "og_image": article.get("og_image", ""),
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to scrape: {str(e)}")
