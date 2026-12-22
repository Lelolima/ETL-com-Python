"""Teste opt-in contra as APIs reais: ETL_NETWORK_TESTS=1 pytest -m network tests"""
import pytest

from src.extract.bitcoin_client import BitcoinClient
from src.extract.ibovespa_client import IbovespaClient

pytestmark = pytest.mark.network


def test_ibovespa_real():
    quote = IbovespaClient().fetch_ibovespa_data()
    assert quote["source"] == "yahoo"
    assert 10_000 < quote["value"] < 10_000_000
    assert -50 < quote["variation"] < 50


def test_bitcoin_real():
    quote = BitcoinClient().fetch_bitcoin_price()
    assert quote["source"] == "coinbase" and quote["currency"] == "USD"
    assert quote["price"] > 0
