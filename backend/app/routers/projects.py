"""Project management API routes."""

from datetime import datetime
from fastapi import APIRouter, HTTPException
from backend.app.models.database import database, projects
from backend.app.models.schemas import ProjectCreate, ProjectUpdate, ProjectResponse

router = APIRouter(prefix="/api/projects", tags=["projects"])


@router.get("/")
async def list_projects():
    query = projects.select().order_by(projects.c.created_at.desc())
    rows = await database.fetch_all(query)
    return [dict(row._mapping) for row in rows]


@router.get("/{project_id}")
async def get_project(project_id: int):
    query = projects.select().where(projects.c.id == project_id)
    row = await database.fetch_one(query)
    if not row:
        raise HTTPException(status_code=404, detail="Project not found")
    return dict(row._mapping)


@router.post("/")
async def create_project(project: ProjectCreate):
    query = projects.insert().values(
        title=project.title,
        topic=project.topic,
        youtube_title=project.youtube_title or project.title,
        youtube_description=project.youtube_description or "",
        youtube_tags=project.youtube_tags or "",
        status="draft",
    )
    project_id = await database.execute(query)
    return {"id": project_id, "status": "created"}


@router.put("/{project_id}")
async def update_project(project_id: int, project: ProjectUpdate):
    values = {k: v for k, v in project.dict().items() if v is not None}
    values["updated_at"] = datetime.utcnow()
    query = projects.update().where(projects.c.id == project_id).values(**values)
    await database.execute(query)
    return {"id": project_id, "status": "updated"}


@router.delete("/{project_id}")
async def delete_project(project_id: int):
    query = projects.delete().where(projects.c.id == project_id)
    await database.execute(query)
    return {"id": project_id, "status": "deleted"}
