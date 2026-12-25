"""Shared domain enumerations (persisted as strings, portable across databases)."""

from enum import StrEnum


class Role(StrEnum):
    CLIENT = "client"
    PRODUCTEUR = "producteur"


class Category(StrEnum):
    FRUITS = "fruits"
    LEGUMES = "legumes"
    AUTRES = "autres"


class UnitType(StrEnum):
    UNITE = "unite"
    POIDS = "poids"
