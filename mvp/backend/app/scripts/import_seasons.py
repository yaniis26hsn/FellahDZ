"""Script d'importation et de nettoyage du CSV des saisons.

Usage :
    python -m app.scripts.import_seasons [chemin_vers_le_csv]
"""

import argparse
import sys

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.services.seasonality import import_seasons_csv


def run(csv_path=None) -> None:
    settings = get_settings()
    path = csv_path or settings.seasons_csv_file
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        report = import_seasons_csv(db, path)
    print(f"Lignes lues        : {report.rows_read}")
    print(f"Lignes ignorées    : {report.rows_skipped}")
    print(f"Entrées créées     : {report.entries_created}")
    print(f"Entrées mises à jour : {report.entries_updated}")
    print(f"Produits saisonniers : {report.entries_total}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Nettoyer et importer le calendrier des saisons.")
    parser.add_argument("csv_path", nargs="?", default=None, help="Chemin vers le fichier CSV")
    args = parser.parse_args()
    try:
        run(args.csv_path)
    except (OSError, ValueError) as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
