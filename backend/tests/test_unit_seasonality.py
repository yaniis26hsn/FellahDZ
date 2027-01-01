"""Unit tests for seasonality CSV normalization, parsing and cleanup rules."""

import pytest

from app.services.seasonality import (
    SEASONS_FILE,
    parse_months,
    parse_seasons_csv,
    parse_seasons_file,
)


def test_normalize_name_removes_accents_case_and_punctuation():
    from app.services.seasonality import normalize_name

    assert normalize_name("  Tomates  de Campagne, bio ! ") == "tomates de campagne bio"
    assert normalize_name("Pommes de terre à l'étouffée") == "pommes de terre a l etouffee"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("6", (6,)),
        ("6;7", (6, 7)),
        ("juin;juillet", (6, 7)),
        ("août", (8,)),
        ("Toute l'année", tuple(range(1, 13))),
        ("TOUTE L’ANNÉE", tuple(range(1, 13))),
    ],
)
def test_parse_months_accepts_numbers_names_and_full_year(raw, expected):
    assert parse_months(raw) == expected


@pytest.mark.parametrize("raw", ["13", "0", "jamais", "6;faux", ""])
def test_parse_months_rejects_invalid_values(raw):
    with pytest.raises(ValueError):
        parse_months(raw)


def test_parse_seasons_csv_merges_duplicates_and_reports_rejected_rows():
    text = (
        "nom,mois\n"
        " Tomates  de Campagne ,6;7\n"
        "  TOMATES   DE CAMPAGNE ,juillet;8\n"
        "Courge,13\n"
        ",5\n"
        "Navet,1,2\n"
        "\n"
    )

    parsed = parse_seasons_csv(text)

    assert list(parsed.entries) == ["tomates de campagne"]
    entry = parsed.entries["tomates de campagne"]
    assert entry.months == (6, 7, 8)
    assert parsed.duplicates_merged == 1
    assert parsed.lines_read == 5
    assert len(parsed.rejected) == 3
    assert parsed.rejected[0].line == 4
    assert "mois invalide" in parsed.rejected[0].reason
    assert parsed.rejected[1].reason == "nom manquant"
    assert "2 colonnes" in parsed.rejected[2].reason


def test_bundled_dirty_csv_is_cleanable_and_reports_errors():
    parsed = parse_seasons_file(SEASONS_FILE)

    assert parsed.entries["tomates de campagne"].months == (6, 7, 8, 9)
    assert parsed.entries["miel de jujubier"].months == tuple(range(1, 13))
    assert parsed.duplicates_merged >= 2
    assert len(parsed.rejected) >= 3
