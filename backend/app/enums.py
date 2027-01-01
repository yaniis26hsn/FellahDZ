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


class SubOrderStatus(StrEnum):
    EN_ATTENTE = "en_attente"
    ACCEPTEE = "acceptee"
    EN_PREPARATION = "en_preparation"
    PRETE = "prete"
    LIVREE = "livree"
    REFUSEE = "refusee"


class OrderStatus(StrEnum):
    EN_ATTENTE = "en_attente"
    EN_COURS = "en_cours"
    LIVREE = "livree"
    REFUSEE = "refusee"
