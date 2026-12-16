from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import require_role
from app.models import Category, Product, Role, SeasonalCalendar, User, utcnow
from app.schemas import ProductCreate, ProductOut, SeasonEntryOut
from app.services.errors import ForbiddenError, NotFoundError
from app.services.seasonality import (
    is_in_season,
    load_season_map,
    months_from_str,
    normalize_name,
)
from app.services.serializers import product_to_out

router = APIRouter(tags=["Produits"])


def _product_out(
    product: Product,
    season_map: dict[str, SeasonalCalendar],
    now: datetime | None = None,
) -> ProductOut:
    return product_to_out(product, season_map, now)


def _get_product_or_404(db: Session, product_id: int) -> Product:
    product = db.scalar(
        select(Product).where(Product.id == product_id).options(joinedload(Product.producer))
    )
    if product is None:
        raise NotFoundError("Produit introuvable.")
    return product


def _get_owned_product(db: Session, producer: User, product_id: int) -> Product:
    product = _get_product_or_404(db, product_id)
    if product.producer_id != producer.id:
        raise ForbiddenError("Ce produit ne vous appartient pas.")
    return product


@router.get("/products", response_model=list[ProductOut])
def list_products(
    category: Category | None = Query(default=None),
    season: bool | None = Query(default=None),
    producer_id: int | None = Query(default=None),
    q: Annotated[str | None, Query(max_length=100)] = None,
    db: Session = Depends(get_db),
) -> list[ProductOut]:
    stmt = (
        select(Product)
        .where(Product.is_active.is_(True))
        .options(joinedload(Product.producer))
        .order_by(Product.name.asc())
    )
    if category is not None:
        stmt = stmt.where(Product.category == category.value)
    if producer_id is not None:
        stmt = stmt.where(Product.producer_id == producer_id)
    if q:
        stmt = stmt.where(Product.name.ilike(f"%{q.strip()}%"))

    products = list(db.scalars(stmt).unique().all())
    now = utcnow()
    season_map = load_season_map(db)

    if season is not None:
        filtered = []
        for product in products:
            entry = season_map.get(normalize_name(product.name))
            months = months_from_str(entry.months) if entry else []
            in_season = is_in_season(months, now.month)
            if in_season == season:
                filtered.append(product)
        products = filtered

    return [_product_out(product, season_map, now) for product in products]


@router.get("/products/mine", response_model=list[ProductOut])
def list_my_products(
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> list[ProductOut]:
    stmt = (
        select(Product)
        .where(Product.producer_id == current_user.id)
        .options(joinedload(Product.producer))
        .order_by(Product.created_at.desc(), Product.id.desc())
    )
    products = list(db.scalars(stmt).unique().all())
    now = utcnow()
    season_map = load_season_map(db)
    return [_product_out(product, season_map, now) for product in products]


@router.get("/products/{product_id}", response_model=ProductOut)
def get_product(product_id: int, db: Session = Depends(get_db)) -> ProductOut:
    product = _get_product_or_404(db, product_id)
    return _product_out(product, load_season_map(db))


@router.post("/products", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = Product(
        producer_id=current_user.id,
        name=payload.name,
        description=payload.description,
        category=payload.category.value,
        unit_type=payload.unit_type.value,
        price_per_unit=payload.price_per_unit,
        stock=payload.stock,
        is_fresh=payload.is_fresh,
        harvest_date=payload.harvest_date,
        waste_threshold=payload.waste_threshold,
    )
    db.add(product)
    db.commit()
    reloaded = _get_product_or_404(db, product.id)
    return _product_out(reloaded, load_season_map(db))


@router.put("/products/{product_id}", response_model=ProductOut)
def update_product(
    product_id: int,
    payload: ProductCreate,
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> ProductOut:
    product = _get_owned_product(db, current_user, product_id)
    product.name = payload.name
    product.description = payload.description
    product.category = payload.category.value
    product.unit_type = payload.unit_type.value
    product.price_per_unit = payload.price_per_unit
    product.stock = payload.stock
    product.is_fresh = payload.is_fresh
    product.harvest_date = payload.harvest_date
    product.waste_threshold = payload.waste_threshold
    db.commit()
    reloaded = _get_product_or_404(db, product_id)
    return _product_out(reloaded, load_season_map(db))


@router.delete("/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    current_user: User = Depends(require_role(Role.PRODUCTEUR)),
    db: Session = Depends(get_db),
) -> Response:
    product = _get_owned_product(db, current_user, product_id)
    product.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/seasonality", response_model=list[SeasonEntryOut])
def get_seasonality(db: Session = Depends(get_db)) -> list[SeasonEntryOut]:
    entries = db.scalars(select(SeasonalCalendar).order_by(SeasonalCalendar.display_name)).all()
    month = utcnow().month
    return [
        SeasonEntryOut(
            normalized_name=entry.normalized_name,
            display_name=entry.display_name,
            months=months_from_str(entry.months),
            in_season=is_in_season(entry.months, month),
        )
        for entry in entries
    ]
