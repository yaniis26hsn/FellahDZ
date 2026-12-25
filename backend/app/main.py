"""FastAPI application factory: CORS, global error handlers and routers."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import auth, health, products
from app.services.errors import DomainError

logger = logging.getLogger("panierlocal.api")

API_DESCRIPTION = """
API REST de **PanierLocal** (DZ-Fellah Lite) — marketplace de circuit court.

**Périmètre Semaine 1 :** authentification JWT (rôles `client` / `producteur`),
catalogue public (recherche, catégorie, producteur) et gestion des produits du producteur.
Les commandes, sous-commandes, la remise anti-gaspi et la saisonnalité arrivent aux jours 6–10.
"""


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=API_DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "Accept"],
    )

    @application.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(
            status_code=exc.status_code, content={"detail": exc.detail}, headers=headers
        )

    @application.exception_handler(Exception)
    async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled error on %s %s", request.method, request.url.path, exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": "Erreur interne du serveur."})

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(products.router)
    return application


app = create_app()
