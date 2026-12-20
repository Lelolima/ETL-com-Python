# ETL com Python — Dashboard Ibovespa

Dashboard Dash para demonstrar transformação e apresentação de observações do Ibovespa.
Por padrão, roda offline com dados fictícios, sem chave ou serviço externo. O repositório também traz módulos ETL genéricos (cliente REST com API key, transformador
pandas e carregador SQLAlchemy) que **não estão ligados ao dashboard**.

> ⚠️ **Fonte de dados indisponível (verificado em 2026-11-22):** o endpoint
> `https://www.infomoney.com.br/wp-json/infomoney/v1/cotacoes/ibovespa` (e o de bitcoin) responde **HTTP 404**.
> A consulta HTTP é opcional; a disponibilidade atual não foi verificada. Se não houver
> uma nova observação válida, o painel não inventa valor nem apresenta dados antigos como atuais.

Até 2026-11-22 o código estava só dentro de um `.zip` gerado pelo Bolt; ele foi extraído para a árvore do
repositório (o zip continua disponível no histórico do git).

[![Demonstração fictícia: leituras 100.000 e 102.000, média 101.000 e resposta vazia marcada como desatualizada](docs/assets/ibovespa-demo.svg)](docs/assets/ibovespa-demo.svg)

A visualização explica as três etapas sem scripts. Ao abrir o SVG diretamente
em um navegador compatível, é possível realçar cada etapa; visualizações
embutidas podem mostrar apenas a imagem. A interação com o dashboard ocorre
na demonstração local, sem conexão com o mercado.

<details>
<summary>Como conferir as três etapas no painel</summary>

1. Inicie com `python -m src.main` e abra [o painel local](http://127.0.0.1:8050).
2. Passe o cursor sobre o gráfico para inspecionar a hora de observação da
   amostra. Na segunda atualização, confira a média de 101.000 pontos e a
   variação mais recente de +2%.
3. Na terceira atualização, confira **Desatualizado**. A média e o último
   valor não devem mudar. Reinicie o servidor para repetir.

</details>

## Estrutura

```
src/
├── main.py                     # ponto de entrada (python -m src.main)
├── config/settings.py          # URLs, timeout, intervalo de atualização, cores
├── dashboard/                  # app Dash + componentes (gráficos e estatísticas)
├── extract/                    # ibovespa_client, infomoney_client (bitcoin), api_client (genérico, exige API_KEY)
├── transform/                  # transformadores Ibovespa, Bitcoin e genérico
├── load/database.py            # carga via SQLAlchemy (exige DB_CONNECTION)
└── utils/                      # logger, cache em memória, estatísticas
tests/                          # pytest/unittest
```

## Instalação

Use Python 3.12 para reproduzir a configuração testada.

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

Abre o servidor em http://127.0.0.1:8050. A cada 60 s, a demonstração percorre
um cenário fictício: 100.000 pontos, 102.000 pontos (+2%) e uma resposta vazia.
A média das duas observações fica em 101.000, e a resposta vazia não altera os
indicadores: o painel mantém o último valor e o marca como desatualizado. O
volume zero da primeira observação é preservado. Reinicie o servidor para
repetir a sequência.

Para tentar usar a fonte HTTP histórica, execute `python -m src.main --live`.
O painel distingue horário informado pela fonte de horário de ingestão (ambos
em UTC). Sem horário da fonte com fuso, a atualidade é desconhecida e a
observação não entra no eixo temporal. A observação fica desatualizada quando a
fonte falha, retorna um valor inválido ou passam mais de dois minutos desde o
horário da fonte. O processo local serializa as consultas e limita a fonte a uma
tentativa por intervalo de 60 segundos, mesmo se mais de uma aba estiver aberta.
Leituras e limitação não são compartilhadas entre processos; não é um deploy multiusuário.

## Variáveis de ambiente

Veja `.env.example` (sem valores reais). `API_KEY` e `DB_CONNECTION` só são exigidas por `APIClient` e
`DatabaseLoader`; o dashboard não as usa. `DASH_DEBUG=1` liga o modo debug do Dash.

## Testes e lint

```bash
ruff check .
pytest -q tests
```

Os testes não acessam a rede (o cliente HTTP é substituído por `patch` onde necessário). CI em
`.github/workflows/ci.yml`.

## Licença

Não há arquivo `LICENSE` no repositório (o README antigo citava MIT).
