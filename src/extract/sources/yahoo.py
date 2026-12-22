"""Ibovespa via endpoint público de gráfico do Yahoo Finance (sem chave, sem cadastro).

API não oficial: os termos do Yahoo restringem o uso a fins pessoais/não comerciais e não permitem
redistribuir os dados. Este projeto só exibe a cotação em tempo de execução e não grava os dados.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

import requests

from ..http import DataSourceError, HttpConfig, get_json
from .base import IbovespaQuote


class YahooIbovespaSource:
    name = "yahoo"
    URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5EBVSP"
    PARAMS = {"range": "1d", "interval": "1d"}

    def __init__(self, config: Optional[HttpConfig] = None, session: Optional[requests.Session] = None, sleep=None):
        self.config = config
        self.session = session
        self.sleep = sleep

    def fetch(self) -> IbovespaQuote:
        kwargs: dict[str, Any] = {"params": self.PARAMS, "config": self.config, "session": self.session}
        if self.sleep is not None:
            kwargs["sleep"] = self.sleep
        payload = get_json(self.URL, source=self.name, **kwargs)
        return self.parse(payload)

    @classmethod
    def parse(cls, payload: Any) -> IbovespaQuote:
        try:
            chart = payload["chart"]
            if chart.get("error"):
                raise DataSourceError(cls.name, f"erro da API: {chart['error']}")
            meta = chart["result"][0]["meta"]
            price = float(meta["regularMarketPrice"])
            previous = float(meta.get("chartPreviousClose") or meta.get("previousClose") or 0)
            volume = float(meta.get("regularMarketVolume") or 0)
            timestamp = int(meta["regularMarketTime"])
        except DataSourceError:
            raise
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise DataSourceError(cls.name, f"formato de resposta inesperado ({exc.__class__.__name__}: {exc})") from exc

        variation = round((price - previous) / previous * 100, 4) if previous else 0.0
        return {
            "value": price,
            "variation": variation,
            "volume": volume,
            "as_of": datetime.fromtimestamp(timestamp, tz=timezone.utc).isoformat(),
            "source": cls.name,
        }
