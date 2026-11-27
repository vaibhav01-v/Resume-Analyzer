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


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle manager.
    
    Loads heavy NLP assets and prepares the database once on startup.
    """
    # 1. Initialize SQLite tables
    init_db()
    
    # 2. Warm up / load spaCy pipeline once
    config = load_yaml_config()
    spacy_model_name = config.get("spacy_model", "en_core_web_sm")
    try:
        app.state.nlp = spacy.load(spacy_model_name)
    except Exception:
        # Fallback if specific model cannot be loaded
        app.state.nlp = spacy.blank("en")
        
    # 3. Load skills taxonomy once into memory
    app.state.skills_taxonomy = load_skills_taxonomy()
    
    yield
    
    # Cleanup on shutdown (if any)
    app.state.nlp = None
    app.state.skills_taxonomy = None


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    config = load_yaml_config()
    allowed_origins = config.get("api", {}).get(
        "allowed_origins", ["http://localhost:8501"]
    )

    app = FastAPI(
        title="Resume Screening API",
        description="Explainable, modular resume ranking and screening backend",
        version="0.1.0",
        lifespan=lifespan,
    )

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
