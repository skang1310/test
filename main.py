"""Shorts Automation Service - Main Application."""

import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from backend.app.models.database import database, create_tables
from backend.app.routers import projects, generation, youtube

app = FastAPI(
    title="Shorts Automation Service",
    description="YouTube Shorts 자동 생성 및 업로드 웹서비스",
    version="1.0.0",
)

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "backend", "static")
os.makedirs(static_dir, exist_ok=True)
app.mount("/static", StaticFiles(directory=static_dir), name="static")

# Include routers
app.include_router(projects.router)
app.include_router(generation.router)
app.include_router(youtube.router)


@app.on_event("startup")
async def startup():
    create_tables()
    await database.connect()


@app.on_event("shutdown")
async def shutdown():
    await database.disconnect()


@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = os.path.join(os.path.dirname(__file__), "templates", "index.html")
    with open(html_path, encoding="utf-8") as f:
        return HTMLResponse(content=f.read())


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
