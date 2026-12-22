from typing import Optional

from ..utils.logger import get_logger
from .http import DataSourceError
from .sources import BitcoinSource, get_bitcoin_source

logger = get_logger(__name__)


class BitcoinClient:
    """Extrator do preço do Bitcoin (fetch_bitcoin_price -> dict com price); fonte via BITCOIN_SOURCE."""

    def __init__(self, source: Optional[BitcoinSource] = None):
        self.source = source or get_bitcoin_source()

    def fetch_bitcoin_price(self):
        """Fetch current Bitcoin price from the configured source"""
        try:
            logger.info("Fetching Bitcoin price from %s", self.source.name)
            return self.source.fetch()
        except DataSourceError as e:
            logger.error(f"Failed to fetch Bitcoin price: {e}")
            raise
