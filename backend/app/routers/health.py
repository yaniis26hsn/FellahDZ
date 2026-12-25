"""Lightweight health endpoints (no database access) for cold-start detection."""

from fastapi import APIRouter

router = APIRouter(tags=["santé"])

HEALTH_PAYLOAD = {"status": "ok", "service": "PanierLocal API"}


@router.get("/health", summary="Vérification de santé (racine)")
def health_check() -> dict[str, str]:
    return HEALTH_PAYLOAD


@router.get("/api/health", summary="Vérification de santé (API)")
def api_health_check() -> dict[str, str]:
    return HEALTH_PAYLOAD
