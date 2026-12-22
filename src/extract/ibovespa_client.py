from typing import Optional

from ..utils.logger import get_logger
from .http import DataSourceError
from .sources import IbovespaSource, get_ibovespa_source

logger = get_logger(__name__)


class IbovespaClient:
    """Extrator do Ibovespa. A interface (fetch_ibovespa_data -> dict com value/variation/volume)
    não depende da fonte; a fonte é um adaptador escolhido por IBOVESPA_SOURCE."""

    def __init__(self, source: Optional[IbovespaSource] = None):
        self.source = source or get_ibovespa_source()

    def fetch_ibovespa_data(self):
        """Fetch current Ibovespa data from the configured source"""
        try:
            logger.info("Fetching Ibovespa data from %s", self.source.name)
            return self.source.fetch()
        except DataSourceError as e:
            logger.error(f"Failed to fetch Ibovespa data: {e}")
            raise
