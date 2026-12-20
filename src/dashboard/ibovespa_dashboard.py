"""Dash application for clearly labeled source observations."""

from datetime import UTC, datetime, timedelta
from threading import RLock
from time import monotonic

import dash
from dash import dcc, html
from dash.dependencies import Input, Output
import pandas as pd
from requests.exceptions import RequestException

from ..config.settings import MAX_DATA_POINTS, UPDATE_INTERVAL
from ..extract.ibovespa_client import IbovespaClient
from ..transform.ibovespa_transformer import IbovespaTransformer
from ..utils.data_processor import calculate_statistics
from .components.charts import create_main_chart, create_volume_chart
from .components.stats import create_stats_panel

STALE_AFTER = timedelta(minutes=2)


class IbovespaDashboard:
    def __init__(self, *, client=None, clock=None, monotonic_clock=None, demo=False):
        self.app = dash.Dash(__name__)
        self.clock = clock if clock is not None else lambda: datetime.now(UTC)
        if demo:
            from .demo import DemoIbovespaClient

            self.client = DemoIbovespaClient(self.clock) if client is None else client
        else:
            self.client = IbovespaClient() if client is None else client
        self.demo = demo
        self.transformer = IbovespaTransformer()
        self.data = pd.DataFrame()
        self._monotonic = monotonic if monotonic_clock is None else monotonic_clock
        self._lock = RLock()
        self._next_poll_at = float("-inf")
        self._last_reason = None

        self.setup_layout()
        self.setup_callbacks()

    def setup_layout(self):
        self.app.layout = html.Div([
            html.H1("Painel Ibovespa"),
            html.P("Demonstração offline — dados fictícios." if self.demo else
                   "Consulta à fonte configurada; disponibilidade não garantida."),
            html.P(f"Tentativa de atualização a cada {UPDATE_INTERVAL} segundos."),
            html.Div(id="source-status", role="status"),
            html.Div(id="stats-container"),
            html.Div(id="main-chart-container"),
            html.Div(id="volume-chart-container"),
            dcc.Interval(id="interval-component", interval=UPDATE_INTERVAL * 1000,
                         n_intervals=0),
        ])

    def refresh(self):
        """Retain valid history; failed sources do not create observations."""
        with self._lock:
            started = self._monotonic()
            if started >= self._next_poll_at:
                self._next_poll_at = started + UPDATE_INTERVAL
                self._last_reason = self._poll_source()
            return self._status(self.clock(), self._last_reason)

    def _poll_source(self):
        try:
            raw = self.client.fetch_ibovespa_data()
            reason = "Resposta sem valor válido"
        except (RequestException, ValueError):
            raw = None
            reason = "Fonte indisponível"

        now = self.clock()
        new_data = self.transformer.transform_market_data(raw, ingested_at=now)
        if not new_data.empty:
            observed_at = new_data["observed_at"].iloc[0]
            if pd.notna(observed_at) and observed_at > now:
                reason = "Horário da fonte está no futuro"
            else:
                if pd.notna(observed_at) and not self.data.empty:
                    known = self.data[self.data["observed_at"].notna()]
                    if not known.empty:
                        latest = known["observed_at"].max()
                        if observed_at < latest:
                            return "A fonte retornou uma observação anterior"
                        if observed_at == latest:
                            return None
                self.data = pd.concat([self.data, new_data], ignore_index=True).tail(MAX_DATA_POINTS)
                reason = None
        return reason

    def _status(self, now, reason):
        if self.data.empty:
            return f"Sem observações válidas. {reason}." if reason else "Sem observações válidas."
        last = self.data.iloc[-1]
        observed_at = last["observed_at"]
        ingested_at = last["ingested_at"].isoformat()
        if pd.isna(observed_at):
            label = "Desatualizado" if reason else "Atualidade desconhecida"
            suffix = f"{reason}. " if reason else ""
            return f"{label}: {suffix}horário da fonte indisponível. Recebido (UTC): {ingested_at}."
        if reason or now - observed_at > STALE_AFTER:
            label = f"Desatualizado: {reason or 'última observação fora da janela de 2 minutos'}."
        else:
            label = "Observação dentro da janela de 2 minutos."
        return f"{label} Observado (UTC): {observed_at.isoformat()}. Recebido (UTC): {ingested_at}."

    def setup_callbacks(self):
        @self.app.callback(
            Output("source-status", "children"),
            Output("stats-container", "children"),
            Output("main-chart-container", "children"),
            Output("volume-chart-container", "children"),
            Input("interval-component", "n_intervals"),
        )
        def update_dashboard(_):
            with self._lock:
                status = self.refresh()
                data = self.data
            stats = create_stats_panel(calculate_statistics(data))
            if data.empty:
                return status, stats, html.Div(), html.Div()
            plotted = data.dropna(subset=["observed_at"])
            if plotted.empty:
                return status, stats, html.P("Sem horários da fonte para plotar."), html.Div()
            return status, stats, create_main_chart(plotted), create_volume_chart(plotted)

    def run(self, debug=False):
        self.app.run(debug=debug)
