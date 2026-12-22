"""Preço spot do Bitcoin via API pública de preços da Coinbase (sem chave, sem cadastro)."""
from __future__ import annotations

from typing import Any, Optional

import requests

from ..http import DataSourceError, HttpConfig, get_json
from .base import BitcoinQuote


class CoinbaseBitcoinSource:
    name = "coinbase"
    URL = "https://api.coinbase.com/v2/prices/BTC-{currency}/spot"

    def __init__(
        self,
        currency: str = "USD",
        config: Optional[HttpConfig] = None,
        session: Optional[requests.Session] = None,
        sleep=None,
    ):
        self.currency = currency.upper()
        self.config = config
        self.session = session
        self.sleep = sleep

    def fetch(self) -> BitcoinQuote:
        kwargs: dict[str, Any] = {"config": self.config, "session": self.session}
        if self.sleep is not None:
            kwargs["sleep"] = self.sleep
        payload = get_json(self.URL.format(currency=self.currency), source=self.name, **kwargs)
        return self.parse(payload)

    @classmethod
    def parse(cls, payload: Any) -> BitcoinQuote:
        try:
            data = payload["data"]
            if data.get("base") != "BTC":
                raise DataSourceError(cls.name, f"ativo inesperado na resposta: {data.get('base')!r}")
            return {"price": float(data["amount"]), "currency": str(data["currency"]), "source": cls.name}
        except DataSourceError:
            raise
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise DataSourceError(cls.name, f"formato de resposta inesperado ({exc.__class__.__name__}: {exc})") from exc
