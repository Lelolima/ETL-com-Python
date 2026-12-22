"""Adaptadores de fonte com respostas gravadas (tests/fixtures) — sem rede."""
import pytest
import requests

from src.extract.bitcoin_client import BitcoinClient
from src.extract.http import DataSourceError, HttpConfig, get_json
from src.extract.ibovespa_client import IbovespaClient
from src.extract.sources import (
    CoinbaseBitcoinSource,
    YahooIbovespaSource,
    get_bitcoin_source,
    get_ibovespa_source,
)
from src.transform.bitcoin_transformer import BitcoinTransformer
from src.transform.ibovespa_transformer import IbovespaTransformer
from src.utils.data_processor import calculate_statistics
from tests.conftest import FakeResponse, FakeSession, fixture_response

CFG = HttpConfig(timeout=2.0, max_retries=3, backoff_seconds=0.5, user_agent="teste/1.0")


def yahoo(session, sleep):
    return YahooIbovespaSource(config=CFG, session=session, sleep=sleep)


def test_yahoo_parse_fixture(no_sleep):
    delays, sleep = no_sleep
    session = FakeSession(fixture_response("yahoo_bvsp_chart.json"))
    quote = yahoo(session, sleep).fetch()
    assert quote == {
        "value": 101000.0,
        "variation": 1.0,
        "volume": 0.0,
        "as_of": "2026-12-23T04:26:40+00:00",
        "source": "yahoo",
    }
    url, kwargs = session.calls[0]
    assert url == YahooIbovespaSource.URL
    assert kwargs["params"] == {"range": "1d", "interval": "1d"}
    assert kwargs["timeout"] == 2.0
    assert kwargs["headers"]["User-Agent"] == "teste/1.0"
    assert delays == []


def test_yahoo_simbolo_inexistente_404_sem_retry(no_sleep):
    delays, sleep = no_sleep
    session = FakeSession(fixture_response("yahoo_not_found.json", status_code=404))
    with pytest.raises(DataSourceError, match=r"\[yahoo\] HTTP 404 .*erro definitivo"):
        yahoo(session, sleep).fetch()
    assert len(session.calls) == 1 and delays == []


def test_yahoo_erro_no_corpo_e_formato_inesperado():
    with pytest.raises(DataSourceError, match="erro da API"):
        YahooIbovespaSource.parse({"chart": {"result": None, "error": {"code": "Not Found"}}})
    with pytest.raises(DataSourceError, match="formato de resposta inesperado"):
        YahooIbovespaSource.parse({"chart": {"result": [], "error": None}})


def test_coinbase_parse_fixture(no_sleep):
    _, sleep = no_sleep
    session = FakeSession(fixture_response("coinbase_btc_usd_spot.json"))
    quote = CoinbaseBitcoinSource(config=CFG, session=session, sleep=sleep).fetch()
    assert quote == {"price": 12345.67, "currency": "USD", "source": "coinbase"}
    assert session.calls[0][0] == "https://api.coinbase.com/v2/prices/BTC-USD/spot"
    with pytest.raises(DataSourceError, match="ativo inesperado"):
        CoinbaseBitcoinSource.parse({"data": {"amount": "1", "base": "ETH", "currency": "USD"}})
    with pytest.raises(DataSourceError, match="formato de resposta inesperado"):
        CoinbaseBitcoinSource.parse({"errors": [{"id": "not_found"}]})


def test_retry_com_backoff_em_timeout_e_5xx(no_sleep):
    delays, sleep = no_sleep
    session = FakeSession(
        requests.exceptions.Timeout(),
        FakeResponse(503, "indisponível"),
        requests.exceptions.ConnectionError("reset"),
        fixture_response("coinbase_btc_usd_spot.json"),
    )
    data = get_json("https://x.test", source="t", config=CFG, session=session, sleep=sleep)
    assert data["data"]["base"] == "BTC"
    assert len(session.calls) == 4
    assert delays == [0.5, 1.0, 2.0]  # backoff exponencial


def test_retry_esgotado_da_erro_claro(no_sleep):
    delays, sleep = no_sleep
    session = FakeSession(FakeResponse(429, "too many"))
    with pytest.raises(DataSourceError, match=r"\[t\] indisponível após 4 tentativa\(s\) .*HTTP 429"):
        get_json("https://x.test", source="t", config=CFG, session=session, sleep=sleep)
    assert len(session.calls) == 4 and len(delays) == 3


def test_timeout_esgotado_e_json_invalido(no_sleep):
    _, sleep = no_sleep
    with pytest.raises(DataSourceError, match="timeout após 2.0s"):
        get_json("https://x.test", source="t", config=CFG, session=FakeSession(requests.exceptions.Timeout()), sleep=sleep)
    with pytest.raises(DataSourceError, match="não é JSON válido"):
        get_json("https://x.test", source="t", config=CFG, session=FakeSession(FakeResponse(200, "<html>")), sleep=sleep)


def test_data_source_error_compativel_com_requests():
    # quem capturava requests.exceptions.RequestException nos clientes antigos continua funcionando
    assert issubclass(DataSourceError, requests.exceptions.RequestException)


def test_registro_de_fontes():
    assert isinstance(get_ibovespa_source(), YahooIbovespaSource)
    assert isinstance(get_bitcoin_source(" Coinbase "), CoinbaseBitcoinSource)
    with pytest.raises(ValueError, match="Fonte de Ibovespa desconhecida: 'infomoney'"):
        get_ibovespa_source("infomoney")


def test_pipeline_ibovespa_extrai_transforma_e_calcula(no_sleep):
    _, sleep = no_sleep
    client = IbovespaClient(source=yahoo(FakeSession(fixture_response("yahoo_bvsp_chart.json")), sleep))
    df = IbovespaTransformer().transform_market_data(client.fetch_ibovespa_data())
    assert df.loc[0, "index_value"] == 101000.0
    assert df.loc[0, "source"] == "yahoo"
    assert calculate_statistics(df)["daily_change"] == 1.0


def test_pipeline_bitcoin(no_sleep):
    _, sleep = no_sleep
    source = CoinbaseBitcoinSource(config=CFG, session=FakeSession(fixture_response("coinbase_btc_usd_spot.json")), sleep=sleep)
    df = BitcoinTransformer().transform_price_data(BitcoinClient(source=source).fetch_bitcoin_price())
    assert df.loc[0, "price_usd"] == 12345.67
    assert df.loc[0, "source"] == "coinbase"


def test_cliente_propaga_erro_da_fonte(no_sleep):
    _, sleep = no_sleep
    client = IbovespaClient(source=yahoo(FakeSession(FakeResponse(404, "{}")), sleep))
    with pytest.raises(DataSourceError):
        client.fetch_ibovespa_data()


def test_settings_rejeita_valor_invalido(monkeypatch):
    from src.config import settings

    monkeypatch.setenv("HTTP_MAX_RETRIES", "-1")
    with pytest.raises(ValueError, match="HTTP_MAX_RETRIES"):
        settings._env_int("HTTP_MAX_RETRIES", 3)
    monkeypatch.setenv("HTTP_TIMEOUT", "abc")
    with pytest.raises(ValueError, match="HTTP_TIMEOUT"):
        settings._env_float("HTTP_TIMEOUT", 10.0)
