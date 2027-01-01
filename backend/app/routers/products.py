"""Product routes: public catalog + producer-owned CRUD (soft delete)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_role
from app.enums import Category, Role
from app.models import User, utcnow
from app.schemas import ProductCreate, ProductListOut, ProductOut, ProductUpdate
from app.services import products as product_service
from app.services.seasonality import load_season_lookup

router = APIRouter(prefix="/api/products", tags=["produits"])

ProducerUser = Annotated[User, Depends(require_role(Role.PRODUCTEUR))]
ProductId = Annotated[int, Path(ge=1, description="Identifiant du produit")]
LimitQuery = Annotated[int, Query(ge=1, le=100, description="Nombre maximum d'éléments")]
OffsetQuery = Annotated[int, Query(ge=0, description="Décalage de pagination")]
SeasonQuery = Annotated[
    bool, Query(description="Si vrai, ne garde que les produits de saison courante")
]


def _to_list_out(items: list, total: int, limit: int, offset: int, db: Session) -> ProductListOut:
    now = utcnow()
    season_lookup = load_season_lookup(db)
    return ProductListOut(
        items=[
            product_service.build_product_out(item, now=now, season_lookup=season_lookup)
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("", response_model=ProductListOut, summary="Catalogue public des produits actifs")
def list_products(
    db: Session = Depends(get_db),
    q: Annotated[
        str | None,
        Query(max_length=120, description="Recherche dans le nom et la description"),
    ] = None,
    category: Annotated[Category | None, Query(description="Filtrer par catégorie")] = None,
    producer_id: Annotated[int | None, Query(ge=1, description="Filtrer par producteur")] = None,
    season: SeasonQuery = False,
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> ProductListOut:
    now = utcnow()
    season_lookup = load_season_lookup(db)
    items, total = product_service.list_public_products(
        db,
        q=q,
        category=category,
        producer_id=producer_id,
        season=season,
        now=now,
        season_lookup=season_lookup,
        limit=limit,
        offset=offset,
    )
    return ProductListOut(
        items=[
            product_service.build_product_out(item, now=now, season_lookup=season_lookup)
            for item in items
        ],
        total=total,
        limit=limit,
        offset=offset,
    )


# Static path must be declared before /{product_id}.
@router.get(
    "/mine",
    response_model=ProductListOut,
    summary="Produits du producteur connecté (actifs et désactivés)",
)
def list_my_products(
    producer: ProducerUser,
    db: Session = Depends(get_db),
    limit: LimitQuery = 50,
    offset: OffsetQuery = 0,
) -> ProductListOut:
    items, total = product_service.list_producer_products(db, producer, limit=limit, offset=offset)
    return _to_list_out(items, total, limit, offset, db)


@router.get("/{product_id}", response_model=ProductOut, summary="Détail d'un produit actif")
def get_product(product_id: ProductId, db: Session = Depends(get_db)) -> ProductOut:
    product = product_service.get_public_product(db, product_id)
    now = utcnow()
    return product_service.build_product_out(product, now=now, season_lookup=load_season_lookup(db))


@router.post(
    "",
    response_model=ProductOut,
    status_code=status.HTTP_201_CREATED,
    summary="Créer un produit (producteur)",
)
def create_product(
    payload: ProductCreate,
    producer: ProducerUser,
    db: Session = Depends(get_db),
) -> ProductOut:
    product = product_service.create_product(db, producer, payload)
    now = utcnow()
    return product_service.build_product_out(product, now=now, season_lookup=load_season_lookup(db))


@router.patch(
    "/{product_id}",
    response_model=ProductOut,
    summary="Modifier ou réactiver un de ses produits (producteur propriétaire)",
)
def update_product(
    product_id: ProductId,
    payload: ProductUpdate,
    producer: ProducerUser,
    db: Session = Depends(get_db),
) -> ProductOut:
    product = product_service.update_product(db, producer, product_id, payload)
    now = utcnow()
    return product_service.build_product_out(product, now=now, season_lookup=load_season_lookup(db))


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Désactiver un de ses produits (suppression logique)",
)
def deactivate_product(
    product_id: ProductId,
    producer: ProducerUser,
    db: Session = Depends(get_db),
) -> Response:
    product_service.deactivate_product(db, producer, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
