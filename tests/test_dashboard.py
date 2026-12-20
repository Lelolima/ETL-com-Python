import importlib
from itertools import count
from unittest.mock import patch

import pandas as pd
import pytest


def test_main_importa_como_pacote():
    # Antes: ImportError (import relativo além do pacote) / ModuleNotFoundError
    mod = importlib.import_module("src.main")
    assert callable(mod.main)


def test_dashboard_monta_layout_e_metodo_run():
    from src.dashboard.ibovespa_dashboard import IbovespaDashboard

    dash_app = IbovespaDashboard()
    assert dash_app.app.layout is not None
    # Dash 3 removeu run_server; o método run precisa usar app.run
    with patch.object(dash_app.app, "run") as run:
        dash_app.run(debug=False)
        run.assert_called_once_with(debug=False)


def test_estatisticas_e_cache():
    from datetime import timedelta

    from src.utils.cache import Cache
    from src.utils.data_processor import calculate_statistics

    df = pd.DataFrame({"index_value": [100.0, 110.0], "variation": [0.5, -1.0], "volume": [1, 2]})
    stats = calculate_statistics(df)
    assert stats == {"daily_change": -1.0, "avg_value": 105.0, "min_value": 100.0, "max_value": 110.0}
    assert calculate_statistics(pd.DataFrame())["avg_value"] is None
    c = Cache(timedelta(minutes=5))
    c.set("k", 1)
    assert c.get("k") == 1
    assert Cache(timedelta(seconds=0)).get("x") is None


def test_transformador_ibovespa():
    from src.transform.ibovespa_transformer import IbovespaTransformer

    df = IbovespaTransformer().transform_market_data({"value": 120000, "variation": 1.2, "volume": 10})
    assert df.loc[0, "index_value"] == 120000

@pytest.mark.parametrize("raw", [{}, {"value": None}, {"value": True}, {"value": float("inf")}, [], {"value": "0"}])
def test_transformador_nao_inventa_observacao(raw):
    from src.transform.ibovespa_transformer import IbovespaTransformer

    assert IbovespaTransformer().transform_market_data(raw).empty


def test_transformador_separa_evento_e_ingestao_e_preserva_zero():
    from datetime import UTC, datetime

    from src.transform.ibovespa_transformer import IbovespaTransformer

    at = datetime(2026, 12, 20, 13, tzinfo=UTC)
    tf = IbovespaTransformer()
    row = tf.transform_market_data(
        {"value": 0, "volume": 0, "timestamp": "2026-12-20T09:59:00-03:00"},
        ingested_at=at,
    ).iloc[0]
    assert row["index_value"] == row["volume"] == 0
    assert pd.isna(row["variation"])
    assert row["observed_at"].isoformat() == "2026-12-20T12:59:00+00:00"
    assert row["ingested_at"] == at
    assert pd.isna(tf.transform_market_data({"value": 42, "timestamp": "2026-12-20T12:59:00"}).iloc[0]["observed_at"])


def test_demo_exercita_callback_http_sem_rede_e_mantem_ultimo_valor(monkeypatch):
    from datetime import UTC, datetime

    from src.dashboard.ibovespa_dashboard import IbovespaDashboard

    def forbid_http(*args, **kwargs):
        pytest.fail("A demonstração não deve consultar a fonte HTTP")

    monkeypatch.setattr("requests.get", forbid_http)
    now = datetime(2026, 12, 20, 13, tzinfo=UTC)
    demo = IbovespaDashboard(demo=True, clock=lambda: now, monotonic_clock=count(0, 60).__next__)
    browser = demo.app.server.test_client()
    assert browser.get("/").status_code == 200
    assert "dados fictícios" in str(browser.get("/_dash-layout").json)
    output = next(iter(demo.app.callback_map))

    def advance(tick):
        result = browser.post("/_dash-update-component", json={
            "output": output,
            "outputs": [{"id": name, "property": "children"} for name in
                        ("source-status", "stats-container", "main-chart-container", "volume-chart-container")],
            "inputs": [{"id": "interval-component", "property": "n_intervals", "value": tick}],
            "state": [],
            "changedPropIds": ["interval-component.n_intervals"],
        })
        assert result.status_code == 200
        return result.json["response"]

    assert "janela" in advance(0)["source-status"]["children"]
    advance(1)
    response = advance(2)
    assert "Desatualizado" in response["source-status"]["children"]
    assert "101000.00" in str(response["stats-container"])
    assert "2.00%" in str(response["stats-container"])
    assert demo.data["index_value"].tolist() == [100000, 102000]


def test_falha_de_fonte_preserva_historico_e_timestamp_desconhecido_nao_e_fresco():
    from datetime import UTC, datetime

    from requests import ConnectionError

    from src.dashboard.ibovespa_dashboard import IbovespaDashboard

    class Source:
        calls = 0

        def fetch_ibovespa_data(self):
            self.calls += 1
            if self.calls == 1:
                return {"value": 0}
            raise ConnectionError("simulado")

    dashboard = IbovespaDashboard(
        client=Source(), clock=lambda: datetime(2026, 12, 20, tzinfo=UTC),
        monotonic_clock=count(0, 60).__next__,
    )
    assert "Atualidade desconhecida" in dashboard.refresh()
    status = dashboard.refresh()
    assert "Desatualizado" in status and "Fonte indisponível" in status
    assert dashboard.data["index_value"].tolist() == [0]


def test_repeticao_respeita_limite_de_idade_sem_duplicar():
    from datetime import UTC, datetime, timedelta

    from src.dashboard.ibovespa_dashboard import IbovespaDashboard

    observed_at = datetime(2026, 12, 20, tzinfo=UTC)
    moments = [observed_at + timedelta(seconds=n) for n in (0, 120, 121)]

    class Source:
        def fetch_ibovespa_data(self):
            return {"value": 0, "timestamp": observed_at.isoformat()}

    source = Source()
    now = moments[0]
    dashboard = IbovespaDashboard(
        client=source, clock=lambda: now, monotonic_clock=count(0, 60).__next__,
    )
    assert "janela" in dashboard.refresh()
    now = moments[1]
    assert "janela" in dashboard.refresh()
    now = moments[2]
    assert "Desatualizado" in dashboard.refresh()
    assert len(dashboard.data) == 1


def test_polls_sao_compartilhados_no_mesmo_processo():
    from datetime import UTC, datetime
    from unittest.mock import Mock

    from src.dashboard.ibovespa_dashboard import IbovespaDashboard

    source = Mock()
    source.fetch_ibovespa_data.return_value = {"value": 1}
    intervals = iter([0, 0, 59, 60])
    dashboard = IbovespaDashboard(
        client=source, clock=lambda: datetime(2026, 12, 20, tzinfo=UTC),
        monotonic_clock=lambda: next(intervals),
    )

    for _ in range(3):
        dashboard.refresh()
    assert source.fetch_ibovespa_data.call_count == 1
    dashboard.refresh()
    assert source.fetch_ibovespa_data.call_count == 2
