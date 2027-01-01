"""CLI: import and clean the dirty Algerian seasonality CSV (idempotent).

Run from ``backend/`` after applying migrations:

    python -m app.scripts.import_seasons
    python -m app.scripts.import_seasons --file path/to/csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.database import SessionLocal
from app.services.seasonality import SEASONS_FILE, import_seasonality


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Importer et nettoyer le calendrier des saisons (CSV)."
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=SEASONS_FILE,
        help="Chemin du fichier CSV (par défaut : backend/data/saisons_algerie.csv)",
    )
    args = parser.parse_args(argv)
    if not args.file.is_file():
        print(f"Fichier introuvable : {args.file}", file=sys.stderr)
        return 1

    db = SessionLocal()
    try:
        report = import_seasonality(db, args.file)
    except OperationalError as exc:
        print(
            "Base de données non initialisée. Exécutez d'abord : alembic upgrade head",
            file=sys.stderr,
        )
        print(f"Détail : {exc.orig}", file=sys.stderr)
        return 1
    except SQLAlchemyError as exc:
        print(f"Échec de l'import des saisons : {exc}", file=sys.stderr)
        return 1
    finally:
        db.close()

    print(
        "Import des saisons terminé : "
        f"{report.lines_read} ligne(s) lue(s), "
        f"{report.entries_created} entrée(s) créée(s), "
        f"{report.entries_updated} mise(s) à jour, "
        f"{report.entries_unchanged} inchangée(s), "
        f"{report.duplicates_merged} doublon(s) fusionné(s), "
        f"{len(report.rejected)} ligne(s) rejetée(s)."
    )
    for rejected in report.rejected:
        print(f"  ligne {rejected.line} ignorée : {rejected.reason}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
