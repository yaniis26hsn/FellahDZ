"""Nettoyage et importation du calendrier des saisons (CSV externe)."""

import csv
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SeasonalCalendar

MONTH_NAMES: dict[str, int] = {
    "janvier": 1,
    "janv": 1,
    "fevrier": 2,
    "fevr": 2,
    "fev": 2,
    "mars": 3,
    "avril": 4,
    "avr": 4,
    "mai": 5,
    "juin": 6,
    "juillet": 7,
    "juil": 7,
    "aout": 8,
    "septembre": 9,
    "sept": 9,
    "sep": 9,
    "octobre": 10,
    "oct": 10,
    "novembre": 11,
    "nov": 11,
    "decembre": 12,
    "dec": 12,
}

YEAR_ROUND_MARKERS = {"toute", "toutes", "annee", "tous", "all"}


def normalize_name(value: str) -> str:
    """Minuscules, sans accents, sans ponctuation, espaces normalisés."""
    if not value:
        return ""
    decomposed = unicodedata.normalize("NFKD", value)
    without_accents = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    cleaned = re.sub(r"[^a-z0-9]+", " ", without_accents.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def parse_months(raw: str) -> list[int]:
    """Convertit une liste de mois (nombres ou noms français) en mois triés 1..12."""
    if not raw:
        raise ValueError("Colonne mois vide")
    tokens = [t for t in re.split(r"[^a-zA-Z0-9]+", raw) if t]
    months: set[int] = set()
    for token in tokens:
        token_norm = normalize_name(token)
        if token_norm.isdigit():
            month = int(token_norm)
            if 1 <= month <= 12:
                months.add(month)
        elif token_norm in MONTH_NAMES:
            months.add(MONTH_NAMES[token_norm])
        elif token_norm in YEAR_ROUND_MARKERS:
            months.update(range(1, 13))
    if not months:
        raise ValueError(f"Aucun mois exploitable dans : {raw!r}")
    return sorted(months)


def months_to_str(months: list[int] | set[int]) -> str:
    return ",".join(str(m) for m in sorted(set(months)))


def months_from_str(months: str) -> list[int]:
    if not months:
        return []
    return sorted({int(part) for part in months.split(",") if part.strip()})


def is_in_season(months: str | list[int] | None, month: int) -> bool:
    if not months:
        return False
    if isinstance(months, str):
        values = months_from_str(months)
    else:
        values = months
    return month in values


def load_season_map(db: Session) -> dict[str, SeasonalCalendar]:
    return {entry.normalized_name: entry for entry in db.scalars(select(SeasonalCalendar)).all()}


def _display_name(raw: str) -> str:
    cleaned = " ".join(raw.split())
    if not cleaned:
        return cleaned
    return cleaned[0].upper() + cleaned[1:].lower()


def _resolve_columns(fieldnames: list[str] | None) -> tuple[str, str]:
    if not fieldnames:
        raise ValueError("Le fichier CSV est vide ou sans en-tête")
    lookup = {normalize_name(name): name for name in fieldnames if name}
    name_col = next(
        (lookup[k] for k in ("produit", "product", "nom", "legume", "fruit") if k in lookup), None
    )
    months_col = next(
        (lookup[k] for k in ("mois", "months", "saison", "saisons") if k in lookup), None
    )
    if not name_col or not months_col:
        raise ValueError("Colonnes attendues : 'produit' et 'mois'")
    return name_col, months_col


@dataclass
class ImportReport:
    rows_read: int = 0
    rows_skipped: int = 0
    entries_created: int = 0
    entries_updated: int = 0
    entries_total: int = 0


def import_seasons_csv(db: Session, csv_path: Path) -> ImportReport:
    """Lit un CSV 'sale', nettoie les noms, fusionne les doublons et met à jour la table."""
    report = ImportReport()
    grouped: dict[str, dict] = {}

    with Path(csv_path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        name_col, months_col = _resolve_columns(reader.fieldnames)
        for row in reader:
            report.rows_read += 1
            raw_name = row.get(name_col) or ""
            normalized = normalize_name(raw_name)
            if not normalized:
                report.rows_skipped += 1
                continue
            try:
                months = parse_months(row.get(months_col) or "")
            except ValueError:
                report.rows_skipped += 1
                continue
            bucket = grouped.setdefault(
                normalized,
                {"display_name": _display_name(raw_name), "months": set()},
            )
            bucket["months"].update(months)

    existing = load_season_map(db)
    for normalized, data in grouped.items():
        months_str = months_to_str(data["months"])
        entry = existing.get(normalized)
        if entry is None:
            db.add(
                SeasonalCalendar(
                    normalized_name=normalized,
                    display_name=data["display_name"],
                    months=months_str,
                )
            )
            report.entries_created += 1
        elif entry.months != months_str:
            entry.months = months_str
            entry.display_name = data["display_name"]
            report.entries_updated += 1

    db.commit()
    report.entries_total = len(grouped)
    return report
