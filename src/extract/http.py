"""Cliente HTTP compartilhado pelos adaptadores: timeout, retry com backoff exponencial e erro claro."""
from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Callable, Mapping, Optional

import requests

from ..config import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)

# Respostas transitórias: vale tentar de novo
RETRYABLE_STATUS = frozenset({429, 500, 502, 503, 504})


class DataSourceError(requests.exceptions.RequestException):
    """Falha ao obter dados de uma fonte externa.

    Herda de ``requests.exceptions.RequestException`` para manter compatível quem já capturava
    os erros do ``requests`` levantados pelos clientes antigos.
    """

    def __init__(self, source: str, message: str):
        self.source = source
        super().__init__(f"[{source}] {message}")


@dataclass(frozen=True)
class HttpConfig:
    timeout: float = settings.HTTP_TIMEOUT
    max_retries: int = settings.HTTP_MAX_RETRIES
    backoff_seconds: float = settings.HTTP_BACKOFF_SECONDS
    user_agent: str = settings.HTTP_USER_AGENT


def get_json(
    url: str,
    *,
    source: str,
    params: Optional[Mapping[str, Any]] = None,
    config: Optional[HttpConfig] = None,
    session: Optional[requests.Session] = None,
    sleep: Callable[[float], None] = time.sleep,
) -> Any:
    """GET que devolve o JSON decodificado.

    Tenta de novo (até ``max_retries`` vezes, esperando ``backoff * 2**n``) em timeout, erro de
    conexão e HTTP 429/5xx. Erros definitivos (4xx, JSON inválido) falham na hora.
    Sempre levanta ``DataSourceError`` com a fonte, a URL e a causa.
    """
    cfg = config or HttpConfig()
    http = session or requests
    headers = {"User-Agent": cfg.user_agent, "Accept": "application/json"}
    attempts = cfg.max_retries + 1
    last_reason = "sem tentativa"

    for attempt in range(attempts):
        if attempt:
            delay = cfg.backoff_seconds * (2 ** (attempt - 1))
            logger.warning("%s: tentativa %d/%d em %.1fs (%s)", source, attempt + 1, attempts, delay, last_reason)
            sleep(delay)
        try:
            response = http.get(url, params=params, headers=headers, timeout=cfg.timeout)
        except requests.exceptions.Timeout:
            last_reason = f"timeout após {cfg.timeout}s"
            continue
        except requests.exceptions.ConnectionError as exc:
            last_reason = f"erro de conexão ({exc.__class__.__name__})"
            continue
        except requests.exceptions.RequestException as exc:
            raise DataSourceError(source, f"falha na requisição para {url}: {exc}") from exc

        status = response.status_code
        if status in RETRYABLE_STATUS:
            last_reason = f"HTTP {status}"
            continue
        if status >= 400:
            raise DataSourceError(source, f"HTTP {status} em {url} (erro definitivo, sem nova tentativa)")
        try:
            return response.json()
        except ValueError as exc:
            raise DataSourceError(source, f"resposta não é JSON válido em {url}") from exc

    raise DataSourceError(source, f"indisponível após {attempts} tentativa(s) em {url}: {last_reason}")
