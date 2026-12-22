# ETL com Python — Dashboard Ibovespa

Dashboard Dash que busca a cotação do Ibovespa, transforma em DataFrame e exibe estatísticas e gráficos com
atualização periódica. O repositório também traz módulos ETL genéricos (cliente REST com API key, transformador
pandas e carregador SQLAlchemy) que **não estão ligados ao dashboard**.

## Fontes de dados

A API da InfoMoney usada originalmente (`/wp-json/infomoney/v1/cotacoes/...`) responde **HTTP 404** desde
2026-11. Desde 2026-12-22 as cotações vêm de fontes públicas, gratuitas, **sem chave e sem cadastro**,
isoladas atrás de adaptadores em `src/extract/sources/`:

| Dado | Fonte padrão | Endpoint | Observações |
|---|---|---|---|
| Ibovespa (`^BVSP`): pontos, variação % | `yahoo` | `query1.finance.yahoo.com/v8/finance/chart/%5EBVSP` | API **não oficial** do Yahoo Finance; os termos do Yahoo permitem só uso pessoal/não comercial e proíbem redistribuir os dados. O projeto só exibe a cotação em tempo de execução, não grava. A cotação pode ter atraso, e o volume do índice vem `0` nessa fonte. |
| Bitcoin (BTC-USD spot) | `coinbase` | `api.coinbase.com/v2/prices/BTC-USD/spot` | API pública de preços da Coinbase. |

Por que não o Banco Central (SGS/PTAX)? As séries do SGS com o Ibovespa (7 e 8) pararam em 2019, e o BCB
não publica cotação de Bitcoin. Para uso comercial do Ibovespa, troque o adaptador por um provedor licenciado
(por exemplo, dados de mercado da B3).

**Trocar a fonte:** escreva uma classe com `name` e `fetch()` que devolva o mesmo formato
(`IbovespaQuote`/`BitcoinQuote` em `sources/base.py`), registre em `sources/__init__.py` e defina
`IBOVESPA_SOURCE` / `BITCOIN_SOURCE`. `IbovespaClient.fetch_ibovespa_data()` e
`BitcoinClient.fetch_bitcoin_price()` não mudam (`InfoMoneyClient` continua como alias de `BitcoinClient`).

**Falhas:** cada requisição tem timeout (`HTTP_TIMEOUT`). Timeout, erro de conexão e HTTP 429/5xx levam a novas
tentativas com backoff exponencial (`HTTP_MAX_RETRIES`, `HTTP_BACKOFF_SECONDS` × 2ⁿ). Erros definitivos (4xx,
JSON inválido, formato inesperado) falham na hora. Tudo vira `DataSourceError` com a fonte, a URL e a causa
(subclasse de `requests.exceptions.RequestException`, por compatibilidade).

Até 2026-11-22 o código estava só dentro de um `.zip` gerado pelo Bolt; ele foi extraído para a árvore do
repositório (o zip continua disponível no histórico do git).

## Estrutura

```
src/
├── main.py                     # ponto de entrada (python -m src.main)
├── config/settings.py          # fontes, timeout/retry HTTP, intervalo de atualização, cores
├── dashboard/                  # app Dash + componentes (gráficos e estatísticas)
├── extract/                    # ibovespa_client, bitcoin_client, http (retry), sources/ (adaptadores), api_client (genérico, exige API_KEY)
├── transform/                  # transformadores Ibovespa, Bitcoin e genérico
├── load/database.py            # carga via SQLAlchemy (exige DB_CONNECTION)
└── utils/                      # logger, cache em memória, estatísticas
tests/                          # pytest/unittest; fixtures/ com respostas gravadas (valores sintéticos)
```

## Instalação

Python 3.10+ (testado com 3.12).

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt          # execução
pip install -r requirements-dev.txt      # + testes e lint
```

## Execução

```bash
python -m src.main
```

Abre o servidor em http://127.0.0.1:8050 (atualização a cada 60 s).

## Variáveis de ambiente

Veja `.env.example` (sem valores reais; o `.env` é lido com python-dotenv). Nenhuma é obrigatória para o
dashboard:

- `IBOVESPA_SOURCE` (padrão `yahoo`), `BITCOIN_SOURCE` (padrão `coinbase`): adaptador de cada fonte.
- `HTTP_TIMEOUT` (10 s), `HTTP_MAX_RETRIES` (3), `HTTP_BACKOFF_SECONDS` (0,5), `HTTP_USER_AGENT`: o Yahoo
  responde 429 ao User-Agent padrão do `requests`, por isso o projeto envia um próprio.
- `API_KEY` e `DB_CONNECTION`: só para `APIClient` e `DatabaseLoader`.
- `DASH_DEBUG=1`: liga o modo debug do Dash.

## Testes e lint

```bash
ruff check .
pytest -q tests
```

Os testes padrão não acessam a rede: os adaptadores recebem uma sessão falsa que devolve as respostas gravadas
em `tests/fixtures/` (estrutura real, valores sintéticos, porque as cotações dessas fontes não têm licença
livre; veja `tests/fixtures/README.md`). Para validar contra as APIs reais (opt-in, fora do CI):

```bash
ETL_NETWORK_TESTS=1 pytest -q -m network tests     # PowerShell: $env:ETL_NETWORK_TESTS=1; pytest -q -m network tests
```

CI em `.github/workflows/ci.yml`.

## Licença

Não há arquivo `LICENSE` no repositório (o README antigo citava MIT).
