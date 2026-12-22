# Fixtures de resposta HTTP

Cada arquivo reproduz **a estrutura exata** da resposta real da API (campos, aninhamento e tipos,
conferidos contra uma chamada real em 2026-12-22), mas **os valores numéricos são sintéticos**.
As cotações do Yahoo Finance e da Coinbase não têm licença livre, então nenhuma resposta real delas
é gravada no repositório. Campos irrelevantes para o parser foram omitidos.

| Arquivo | Endpoint de origem do formato |
|---|---|
| `yahoo_bvsp_chart.json` | `GET https://query1.finance.yahoo.com/v8/finance/chart/%5EBVSP?range=1d&interval=1d` |
| `yahoo_not_found.json` | o mesmo endpoint com símbolo inexistente (HTTP 404) |
| `coinbase_btc_usd_spot.json` | `GET https://api.coinbase.com/v2/prices/BTC-USD/spot` |

Para conferir o formato contra a API de verdade, rode o teste opt-in de rede (veja o README).
