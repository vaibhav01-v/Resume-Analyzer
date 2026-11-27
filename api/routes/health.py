"""Health check route verifying operational status and API version."""

from __future__ import annotations

from fastapi import APIRouter

from api.schemas import HealthResponse

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return operational status and deployed system version."""
    return HealthResponse(status="ok", version="0.1.0")
