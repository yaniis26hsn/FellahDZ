from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import SeasonalCalendar
from app.services.seasonality import (
    import_seasons_csv,
    is_in_season,
    months_from_str,
    normalize_name,
    parse_months,
)


def memory_session():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_normalize_name_handles_case_accents_spaces_and_punctuation():
    assert normalize_name("  Pomme   de TERRE ") == "pomme de terre"
    assert normalize_name("Pêche") == "peche"
    assert normalize_name("Haricot-vert") == "haricot vert"
    assert normalize_name("  ÉPINARD   frais ") == "epinard frais"
    assert normalize_name("   ") == ""


def test_parse_months_understands_names_numbers_and_duplicates():
    assert parse_months("Juin;Juillet;aout") == [6, 7, 8]
    assert parse_months("6;06;7") == [6, 7]
    assert parse_months("Toute l'année") == list(range(1, 13))
    with pytest.raises(ValueError):
        parse_months("")
    with pytest.raises(ValueError):
        parse_months("foo;bar")


def test_is_in_season_helpers():
    assert is_in_season("6,7,8", 7) is True
    assert is_in_season("6,7,8", 1) is False
    assert is_in_season("", 7) is False
    assert is_in_season(None, 7) is False
    assert months_from_str("8,6,7") == [6, 7, 8]


def test_import_seasons_cleans_merges_and_is_idempotent(tmp_path: Path):
    csv_file = tmp_path / "saisons_sales.csv"
    csv_file.write_text(
        "produit,mois\n"
        '"  Tomate  ","6;7"\n'
        '"TOMATE","5;6;Juillet"\n'
        '"  Epinard","1;2;3"\n'
        '"ligne invalide",""\n',
        encoding="utf-8",
    )
    db = memory_session()
    first = import_seasons_csv(db, csv_file)
    assert first.rows_read == 4
    assert first.rows_skipped == 1
    assert first.entries_created == 2
    assert first.entries_total == 2

    entries = {e.normalized_name: e for e in db.query(SeasonalCalendar).all()}
    assert entries["tomate"].months == "5,6,7"
    assert entries["epinard"].months == "1,2,3"
    assert entries["tomate"].display_name == "Tomate"

    second = import_seasons_csv(db, csv_file)
    assert second.entries_created == 0
    assert second.entries_updated == 0
    assert db.query(SeasonalCalendar).count() == 2
