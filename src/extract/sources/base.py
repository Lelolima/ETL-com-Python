"""Contratos dos adaptadores de fonte de dados.

O resto do ETL só conhece estes formatos; trocar de fonte é escrever outro adaptador e
registrá-lo em ``sources/__init__.py``.
"""
from __future__ import annotations

from typing import Protocol, TypedDict


class IbovespaQuote(TypedDict):
    value: float  # pontos do índice
    variation: float  # variação % sobre o fechamento anterior
    volume: float  # volume informado pela fonte (pode ser 0 para índices)
    as_of: str  # ISO 8601 (UTC) do último negócio
    source: str


class BitcoinQuote(TypedDict):
    price: float
    currency: str
    source: str


class IbovespaSource(Protocol):
    name: str

    def fetch(self) -> IbovespaQuote: ...


class BitcoinSource(Protocol):
    name: str

    def fetch(self) -> BitcoinQuote: ...
