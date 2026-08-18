from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models
from .database import engine
from .routers import applications, skills

models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Bewerbungs-Tracker",
    description=(
        "Verwaltet Bewerbungen als Kanban-Board und gleicht Stellenanzeigen "
        "gegen das eigene Skill-Profil ab."
    ),
    version="0.1.0",
)

app.include_router(applications.router)
app.include_router(skills.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}


STATIC_DIR = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC_DIR / "index.html")
