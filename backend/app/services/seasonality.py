"""Seasonality CSV cleaning, idempotent import and in-season lookups."""

from __future__ import annotations

import csv
import io
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import BACKEND_DIR
from app.models import SeasonalCalendar

if TYPE_CHECKING:
    from collections.abc import Iterable

SEASONS_FILE = BACKEND_DIR / "data" / "saisons_algerie.csv"

MONTH_NAMES: dict[str, int] = {
    "janvier": 1,
    "fevrier": 2,
    "mars": 3,
    "avril": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "aout": 8,
    "septembre": 9,
    "octobre": 10,
    "novembre": 11,
    "decembre": 12,
}
MONTH_ALIASES: dict[str, int] = {
    "janv": 1,
    "jan": 1,
    "fevr": 2,
    "fev": 2,
    "avr": 4,
    "juil": 7,
    "sept": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}
FULL_YEAR_PHRASES = frozenset(
    {
        "toute l annee",
        "toute lannee",
        "toute annee",
        "toute les saisons",
        "toutes les saisons",
    }
)
HEADER_NAMES = frozenset({"nom", "produit", "name", "product"})
HEADER_MONTHS = frozenset({"mois", "month", "months", "saison", "saisons"})


def _without_accents(value: str) -> str:
    decomposed = unicodedata.normalize("NFKD", value)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def normalize_name(value: str) -> str:
    """Normalize a product/season name for matching (NFKD, lowercase, spaces)."""
    cleaned = _without_accents(value).lower()
    cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
    return " ".join(cleaned.split())


def clean_display_name(value: str) -> str:
    """Collapse whitespace while keeping the original casing/accents."""
    return " ".join(value.split())


def parse_months(raw: str) -> tuple[int, ...]:
    """Parse month numbers, French month names or ``Toute l'année``."""
    if raw is None:
        raise ValueError("mois manquant")
    cleaned = normalize_name(raw)
    if not cleaned:
        raise ValueError("mois manquant")
    if cleaned in FULL_YEAR_PHRASES:
        return tuple(range(1, 13))

    months: set[int] = set()
    for token in cleaned.split():
        if token.isdigit():
            month = int(token)
            if not 1 <= month <= 12:
                raise ValueError(f"mois invalide : {token}")
        else:
            month_value = MONTH_NAMES.get(token) or MONTH_ALIASES.get(token)
            if month_value is None:
                raise ValueError(f"mois invalide : {token}")
            month = month_value
        months.add(month)
    return tuple(sorted(months))


def format_months(months: Iterable[int]) -> str:
    """Store months as a sorted comma-separated string (e.g. ``6,7,8``)."""
    return ",".join(str(month) for month in sorted(set(months)))


@dataclass(frozen=True)
class RejectedRow:
    line: int
    reason: str

    def as_dict(self) -> dict[str, object]:
        return {"line": self.line, "reason": self.reason}


@dataclass(frozen=True)
class SeasonImportReport:
    lines_read: int
    entries_created: int
    entries_updated: int
    entries_unchanged: int
    duplicates_merged: int
    rejected: tuple[RejectedRow, ...]

    def as_dict(self) -> dict[str, object]:
        return {
            "lines_read": self.lines_read,
            "entries_created": self.entries_created,
            "entries_updated": self.entries_updated,
            "entries_unchanged": self.entries_unchanged,
            "duplicates_merged": self.duplicates_merged,
            "rejected": [row.as_dict() for row in self.rejected],
        }


@dataclass(frozen=True)
class ParsedSeason:
    normalized_name: str
    display_name: str
    months: tuple[int, ...]


@dataclass(frozen=True)
class ParsedSeasonFile:
    entries: dict[str, ParsedSeason]
    lines_read: int
    duplicates_merged: int
    rejected: tuple[RejectedRow, ...]


def parse_seasons_csv(text: str) -> ParsedSeasonFile:
    """Clean and merge CSV rows; invalid lines are reported, not raised."""
    entries: dict[str, ParsedSeason] = {}
    rejected: list[RejectedRow] = []
    lines_read = 0
    duplicates_merged = 0
    reader = csv.reader(io.StringIO(text))
    header_checked = False

    for row in reader:
        line_number = reader.line_num
        if not row or all(not cell.strip() for cell in row):
            continue
        normalized_cells = [normalize_name(cell) for cell in row]
        if not header_checked:
            header_checked = True
            if (
                len(normalized_cells) >= 2
                and normalized_cells[0] in HEADER_NAMES
                and normalized_cells[1] in HEADER_MONTHS
            ):
                continue
        lines_read += 1
        if len(row) != 2:
            rejected.append(RejectedRow(line_number, "format attendu : nom,mois (2 colonnes)"))
            continue
        raw_name, raw_months = row
        display_name = clean_display_name(raw_name)
        normalized = normalize_name(raw_name)
        if not normalized or not display_name:
            rejected.append(RejectedRow(line_number, "nom manquant"))
            continue
        try:
            months = parse_months(raw_months)
        except ValueError as exc:
            rejected.append(RejectedRow(line_number, str(exc)))
            continue

        existing = entries.get(normalized)
        if existing is None:
            entries[normalized] = ParsedSeason(
                normalized_name=normalized,
                display_name=display_name,
                months=months,
            )
        else:
            merged_months = tuple(sorted(set(existing.months) | set(months)))
            entries[normalized] = ParsedSeason(
                normalized_name=normalized,
                display_name=existing.display_name,
                months=merged_months,
            )
            duplicates_merged += 1

    return ParsedSeasonFile(
        entries=entries,
        lines_read=lines_read,
        duplicates_merged=duplicates_merged,
        rejected=tuple(rejected),
    )


def parse_seasons_file(path: Path = SEASONS_FILE) -> ParsedSeasonFile:
    return parse_seasons_csv(path.read_text(encoding="utf-8-sig"))


def import_seasonality(
    db: Session, source_path: Path = SEASONS_FILE, *, commit: bool = True
) -> SeasonImportReport:
    """Upsert the seasonal calendar from the dirty CSV (idempotent)."""
    parsed = parse_seasons_file(source_path)
    existing = {
        entry.normalized_name: entry for entry in db.scalars(select(SeasonalCalendar)).all()
    }
    created = updated = unchanged = 0
    try:
        for normalized, item in parsed.entries.items():
            months = format_months(item.months)
            current = existing.get(normalized)
            if current is None:
                db.add(
                    SeasonalCalendar(
                        normalized_name=normalized,
                        display_name=item.display_name,
                        months=months,
                    )
                )
                created += 1
            elif current.display_name != item.display_name or current.months != months:
                current.display_name = item.display_name
                current.months = months
                updated += 1
            else:
                unchanged += 1
        if commit:
            db.commit()
        else:
            db.flush()
    except Exception:
        if commit:
            db.rollback()
        raise
    return SeasonImportReport(
        lines_read=parsed.lines_read,
        entries_created=created,
        entries_updated=updated,
        entries_unchanged=unchanged,
        duplicates_merged=parsed.duplicates_merged,
        rejected=parsed.rejected,
    )


@dataclass(frozen=True)
class SeasonLookup:
    entries: dict[str, SeasonalCalendar]

    def is_in_season(self, product_name: str, month: int) -> bool:
        entry = self.entries.get(normalize_name(product_name))
        return bool(entry is not None and entry.is_in_season(month))

    def in_season_names(self, month: int) -> set[str]:
        return {
            normalized for normalized, entry in self.entries.items() if entry.is_in_season(month)
        }


def load_season_lookup(db: Session) -> SeasonLookup:
    """Load the small seasonal calendar once per request (avoids N+1)."""
    entries = db.scalars(select(SeasonalCalendar).order_by(SeasonalCalendar.normalized_name)).all()
    return SeasonLookup(entries={entry.normalized_name: entry for entry in entries})


def list_seasonal_entries(db: Session) -> list[SeasonalCalendar]:
    return list(db.scalars(select(SeasonalCalendar).order_by(SeasonalCalendar.display_name)).all())
