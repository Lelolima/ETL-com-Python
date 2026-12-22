"""Registro de adaptadores de fonte de dados. Para trocar de fonte, registre um adaptador novo aqui
e aponte IBOVESPA_SOURCE / BITCOIN_SOURCE para ele (settings ou .env)."""
from __future__ import annotations

from typing import Callable, Dict, Optional

from ...config import settings
from .base import BitcoinQuote, BitcoinSource, IbovespaQuote, IbovespaSource
from .coinbase import CoinbaseBitcoinSource
from .yahoo import YahooIbovespaSource

IBOVESPA_SOURCES: Dict[str, Callable[[], IbovespaSource]] = {"yahoo": YahooIbovespaSource}
BITCOIN_SOURCES: Dict[str, Callable[[], BitcoinSource]] = {"coinbase": CoinbaseBitcoinSource}


def _pick(registry: Dict[str, Callable], name: str, kind: str):
    try:
        return registry[name.strip().lower()]()
    except KeyError:
        raise ValueError(f"Fonte de {kind} desconhecida: {name!r}. Disponíveis: {', '.join(sorted(registry))}") from None


def get_ibovespa_source(name: Optional[str] = None) -> IbovespaSource:
    return _pick(IBOVESPA_SOURCES, name or settings.IBOVESPA_SOURCE, "Ibovespa")


def get_bitcoin_source(name: Optional[str] = None) -> BitcoinSource:
    return _pick(BITCOIN_SOURCES, name or settings.BITCOIN_SOURCE, "Bitcoin")


__all__ = [
    "BitcoinQuote",
    "BitcoinSource",
    "CoinbaseBitcoinSource",
    "IbovespaQuote",
    "IbovespaSource",
    "YahooIbovespaSource",
    "get_bitcoin_source",
    "get_ibovespa_source",
]
