"""Application configuration settings"""
import os
from datetime import timedelta

from dotenv import load_dotenv

load_dotenv()


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Variável de ambiente {name} inválida: {raw!r} (esperado número)") from exc


def _env_int(name: str, default: int) -> int:
    value = _env_float(name, default)
    if value != int(value) or value < 0:
        raise ValueError(f"Variável de ambiente {name} inválida: {value!r} (esperado inteiro >= 0)")
    return int(value)


# Fontes de dados (adaptadores em src/extract/sources/). Troque aqui ou via .env.
IBOVESPA_SOURCE = os.getenv("IBOVESPA_SOURCE", "yahoo")
BITCOIN_SOURCE = os.getenv("BITCOIN_SOURCE", "coinbase")

# HTTP: timeout por tentativa, nº de novas tentativas e backoff exponencial (base * 2**tentativa)
HTTP_TIMEOUT = _env_float("HTTP_TIMEOUT", 10.0)  # seconds
HTTP_MAX_RETRIES = _env_int("HTTP_MAX_RETRIES", 3)
HTTP_BACKOFF_SECONDS = _env_float("HTTP_BACKOFF_SECONDS", 0.5)
# Algumas APIs públicas (Yahoo) respondem 429 ao User-Agent padrão do requests
HTTP_USER_AGENT = os.getenv(
    "HTTP_USER_AGENT", "ETL-com-Python/1.0 (+https://github.com/Lelolima/ETL-com-Python)"
)

# Mantido por compatibilidade (usado por APIClient)
API_TIMEOUT = HTTP_TIMEOUT

# Dashboard Settings
UPDATE_INTERVAL = 60  # seconds
MAX_DATA_POINTS = 100  # Maximum number of points to show on graphs
CACHE_TIMEOUT = timedelta(minutes=5)

# Chart Colors
COLORS = {
    'positive': '#00ff00',
    'negative': '#ff0000',
    'neutral': '#808080',
    'background': '#ffffff',
    'text': '#000000'
}
