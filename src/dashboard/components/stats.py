"""Dashboard statistics components"""
from dash import html
from typing import Dict

def create_stats_panel(stats: Dict[str, float | None]) -> html.Div:
    """Create statistics panel"""
    def display(key, suffix=""):
        value = stats[key]
        return "—" if value is None else f"{value:.2f}{suffix}"

    return html.Div([
        html.Div([
            html.H3('Daily Statistics'),
            html.Div([
                create_stat_card('Daily Change', display("daily_change", "%")),
                create_stat_card('Average', display("avg_value")),
                create_stat_card('Min', display("min_value")),
                create_stat_card('Max', display("max_value"))
            ], style={'display': 'flex', 'justifyContent': 'space-between'})
        ])
    ], className='stats-panel')

def create_stat_card(label: str, value: str) -> html.Div:
    """Create individual stat card"""
    return html.Div([
        html.P(label, className='stat-label'),
        html.H4(value, className='stat-value')
    ], className='stat-card')