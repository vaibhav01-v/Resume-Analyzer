"""FastAPI application factory and entry point."""

from contextlib import asynccontextmanager
from typing import AsyncGenerator

import spacy
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.db import init_db
from api.routes import health, screening
from resume_screener.features.skill_extractor import load_skills_taxonomy
from resume_screener.utils.config_loader import load_yaml_config

_CACHED_NLP = None
_CACHED_SKILLS = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle manager.

    Loads heavy NLP assets and prepares the database once on startup.
    """
    global _CACHED_NLP, _CACHED_SKILLS

    # 1. Initialize SQLite tables (uses app.state.db_path if set, else default)
    db_target = getattr(app.state, "db_path", None)
    init_db(db_path=db_target)

    # 2. Warm up / load spaCy pipeline once globally to prevent test slowdowns
    if _CACHED_NLP is None:
        config = load_yaml_config()
        spacy_model_name = config.get("spacy_model", "en_core_web_sm")
        try:
            _CACHED_NLP = spacy.load(spacy_model_name)
        except Exception:
            _CACHED_NLP = spacy.blank("en")
    app.state.nlp = _CACHED_NLP

    # 3. Load skills taxonomy once into memory
    if _CACHED_SKILLS is None:
        _CACHED_SKILLS = load_skills_taxonomy()
    app.state.skills_taxonomy = _CACHED_SKILLS

    yield


def create_app(db_path: str | None = None) -> FastAPI:
    """Create and configure the FastAPI application instance."""
    config = load_yaml_config()
    allowed_origins = config.get("api", {}).get("allowed_origins", ["http://localhost:8501"])

    app = FastAPI(
        title="Resume Screening API",
        description="Explainable, modular resume ranking and screening backend",
        version="0.1.0",
        lifespan=lifespan,
    )
    if db_path:
        app.state.db_path = db_path

    # Configure CORS - restricted to trusted UI frontends
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )

    # Register routers
    app.include_router(health.router)
    app.include_router(screening.router)

    return app


app = create_app()
