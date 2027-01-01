"""Seasonality calendar route (cleaned CSV data)."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import SeasonalEntryOut, SeasonalListOut
from app.services import seasonality as seasonality_service

router = APIRouter(prefix="/api/seasonality", tags=["saisonnalité"])


@router.get(
    "",
    response_model=SeasonalListOut,
    summary="Calendrier de saisonnalité nettoyé",
)
def list_seasonality(db: Session = Depends(get_db)) -> SeasonalListOut:
    entries = seasonality_service.list_seasonal_entries(db)
    return SeasonalListOut(
        items=[
            SeasonalEntryOut(
                normalized_name=entry.normalized_name,
                display_name=entry.display_name,
                months=list(entry.month_numbers()),
            )
            for entry in entries
        ],
        total=len(entries),
    )
