"""FastAPI application factory: CORS, global error handlers and routers."""

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.routers import auth, cart, health, orders, products, seasonality, suborders
from app.services.errors import DomainError

logger = logging.getLogger("panierlocal.api")

API_DESCRIPTION = """
API REST de **PanierLocal** (DZ-Fellah Lite) — marketplace de circuit court.

**Périmètre Sprint 1 :** authentification JWT (rôles `client` / `producteur`),
catalogue public (recherche, catégorie, producteur, filtre de saison), gestion des produits du
producteur, panier serveur, validation atomique du panier en 1 commande parente + N sous-commandes
producteurs, machine à états des sous-commandes, remise anti-gaspi dynamique (-40 %) et calendrier
de saisonnalité nettoyé.
"""


def create_app() -> FastAPI:
    settings = get_settings()
    application = FastAPI(
        title=settings.app_name,
        version="0.2.0",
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
    application.include_router(seasonality.router)
    application.include_router(cart.router)
    application.include_router(orders.router)
    application.include_router(suborders.router)
    return application


app = create_app()
