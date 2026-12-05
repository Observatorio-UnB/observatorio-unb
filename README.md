# 🎓 Observatório de Retenção, Formatura e Evasão da UnB

> **Challenge 2 de Dados Abertos da UnB** — Metodologia *Challenge Based Learning* (CBL)  
> **Tema**: Mapeamento do tempo real de integralização curricular, retenção crítica e evasão nos cursos de graduação.  
> **Stakeholder**: Decanato de Ensino de Graduação (DEG/DAA) e Coordenações de Curso da UnB.  
> **Portal de Origem**: [dados.unb.br](https://dados.unb.br) (API CKAN 2.11).  
> 
> 📄 **Relatório geral**: [RELATORIO_GERAL_PROJETO_SEMANAS_1_E_2.md](RELATORIO_GERAL_PROJETO_SEMANAS_1_E_2.md), com as semanas 1 e 2 em detalhe (a lógica das bases e o valor para o DEG) e o que foi feito de 2 em 2 semanas até a semana 16, incluindo as entregas E2, E3 e E4.

---

## 📌 1. Visão Geral e Estrutura dos Entregáveis

Este repositório reúne o projeto inteiro, das semanas 1 e 2 (ingestão, medalhão e painel) às entregas E1 (fonte transacional em 3NF), E2 (lote, lago e CDC), E3 (camada analítica em dbt, testada e orquestrada) e E4 (camada semântica, ETL reverso, linhagem, LGPD e controle de acesso). Tudo é versionado e reprodutível do zero:

```
observatorio-unb/
├── docs/
│   ├── challenge_canvas.md          # Challenge Canvas v2 (Stakeholder, EQ, Challenge, 5 GQs)
│   ├── relatorio_qualidade.md       # Relatório de Qualidade (12 achados com evidência + Issue CPD)
│   ├── registro_privacidade_lgpd.md # Análise de privacidade, quase-identificadores e k-anonimato
│   ├── datasheet_gold.md            # Datasheet for Datasets (padrão Gebru et al.)
│   ├── dicionario_dados_gold.md     # Dicionário de dados formal da tabela Gold
│   ├── dicionario_dados_banco.md    # Dicionário de TODAS as tabelas do banco (gerado do catálogo)
│   ├── caderno_analise.md           # Caderno de análise com respostas às 5 GQs e dinâmicas
│   ├── arquitetura/                 # 3NF, modelagem dimensional, tuning (EXPLAIN) e DER
│   ├── explain/                     # Planos EXPLAIN (ANALYZE, BUFFERS) antes e depois, com a consulta
│   ├── testes_de_dados.md           # Testes de dados do dbt: tipos, limites e injeções
│   ├── orquestracao.md              # Grafo do Dagster, retry, agenda e backfill
│   ├── orquestracao/evidencias/     # Logs do retry com o banco derrubado, da falha e do backfill
│   ├── frescor_sla.md               # Métrica de frescor e SLA da view do painel
│   ├── verificacao_e3.md            # E3: verificação do zero, num banco vazio, item por item
│   ├── caracterizacao_da_carga.md   # E1: volume, escrita, leitura, acesso e latência do OLTP
│   ├── historico_da_origem.md       # E1: como a origem trata histórico e os carimbos de tempo
│   ├── camada_semantica_e_etl_reverso.md # E4: definição única das métricas e fila de intervenção
│   ├── controle_de_acesso.md        # E4: RLS por campus e recorte de coluna
│   ├── analise_lgpd.md              # E4: base legal, retenção, descarte e reidentificação
│   ├── catalogo/                    # E4: linhagem da fonte ao consumo (gerada e conferida no CI)
│   ├── diario/                      # Diário de bordo
│   └── adr/                         # Decisões de arquitetura (ADRs 0001 a 0034), uma por arquivo
├── db/
│   └── migrations/                  # Esquema versionado do PostgreSQL (0001 ... 0032)
├── transform/                       # Projeto dbt: staging, intermediate, marts e snapshot (SCD 2)
│   ├── models/
│   ├── snapshots/
│   └── tests/                       # Testes de distribuição, domínio, SCD e reconciliação
├── orquestracao/
│   └── definicoes.py                # Grafo de assets do Dagster (pipeline_mensal e backfill_lago)
├── scripts/
│   ├── rodar_pipeline.sh            # Pipeline completo em shell (Docker e quem roda sem o Dagster)
│   ├── dbt.sh                       # Roda o dbt com o DATABASE_URL do projeto
│   └── cdc.sh                       # Registra e remove o conector Debezium
├── src/
│   ├── ingestion/                   # Ingestão via API CKAN, INEP e CNPq, direto para bronze.*
│   ├── audit/                       # Auditoria automatizada de inconsistências
│   ├── privacy/                     # Avaliação de conformidade LGPD
│   ├── pipeline/                    # Silver e gold (CALL gold.atualizar_gold, ADR 0027)
│   ├── db/                          # Migrações, 3NF e star schema, lago Delta, frescor, export, Supabase
│   ├── cdc/                         # Consumidor do Debezium e demonstrações de entrega
│   ├── busca/                       # Busca semântica híbrida (embeddings + pgvector + texto sem acento)
│   ├── etl_reverso/                 # Fila de intervenção (push depois de cada carga) e a operação da coordenação
│   ├── governanca/                  # Catálogo e linhagem da fonte ao consumo (linhagem.py)
│   └── dashboard/                   # Painel em Streamlit: app.py (carga e navegação), abas/ (uma tela por módulo, inclusive a fila de intervenção), metricas.py (camada semântica), coortes.py (seletor de coortes), faixas.py, formatacao.py (número em pt-BR), resposta_e1.py (ranking da E1)
├── tests/                           # 32 arquivos: test_unit_* sem banco; os demais com banco
├── .github/workflows/               # Medalhão, atualização mensal, frescor, lint e keep-alive
├── docker-compose.yml               # Banco + pipeline + painel (+ Kafka e Debezium no profile cdc)
├── Dockerfile
├── requirements.txt                 # + requirements-dbt.txt e requirements-orquestracao.txt
└── README.md
```

---

## 🧾 Entrega E1 — Fonte transacional modelada e populada

| Item do checklist | Evidência |
|---|---|
| Domínio de dados abertos e pergunta de gestão em uma frase | Vínculos de graduação da UnB (dados.unb.br). *"Em quais cursos a taxa de retenção e atraso na integralização curricular é mais crítica, demandando intervenções institucionais prioritárias?"* ([challenge_canvas.md](docs/challenge_canvas.md)) |
| Esquema físico versionado, migrações executáveis do zero em ordem | `db/migrations/NNNN_*.sql`, aplicadas em ordem por `src/db/migrar.py`, com checksum ([ADR 0009](docs/adr/0009-postgres-migracoes-contrato.md)). OLTP na migração 0011: chaves, FKs, `CHECK` e partições |
| Carga reprodutível com um comando | `docker compose up --build` ou `bash scripts/rodar_pipeline.sh`: download pela API do CKAN, sem passo manual |
| Volume mínimo | 152.680 vínculos, 125.154 alunos, 205 MB no banco ([caracterização](docs/caracterizacao_da_carga.md)) |
| Caracterização da carga (passo 1: volume, escrita, leitura, acesso, latência) | [docs/caracterizacao_da_carga.md](docs/caracterizacao_da_carga.md) |
| Como a origem trata histórico (CRUD ou insert-only) | [docs/historico_da_origem.md](docs/historico_da_origem.md): sobrescreve a cada carga; o que isso permite e não permite perguntar |
| ADR sobre a modelagem do sistema de origem | [ADR 0032](docs/adr/0032-modelagem-do-sistema-de-origem.md): 3NF contra tabela larga e insert-only, histórico e carimbos de tempo |
| README para subir tudo com Docker Compose | [Atalho: tudo com Docker](#atalho-tudo-com-docker-um-comando) |

## 🧾 Entrega E2 — Ingestão em lote e captura de mudanças

| Item do checklist | Evidência |
|---|---|
| Ingestão em lote idempotente | `bash scripts/rodar_pipeline.sh`; `src/db/exportar_lago.py` regrava sem duplicar |
| Fluxo de mudanças a partir do OLTP | [Captura de mudanças](#captura-de-mudanças-cdc-com-debezium): `src/cdc/demonstrar.py` |
| Camada analítica em formato aberto | [Lago Delta/Parquet](#lago-em-formato-aberto-delta-lake), [ADR 0024](docs/adr/0024-lago-delta-parquet-zstd.md) |
| Semântica de entrega declarada e demonstrada | `src/cdc/demonstrar_reprocessamento.py`, [ADR 0025](docs/adr/0025-mecanismo-de-ingestao-recarga-e-cdc.md) |
| Dado atrasado e reprocessamento de janela | [ADR 0026](docs/adr/0026-dado-atrasado-marca-dagua.md), `exportar_lago.py --janelas-alteradas` |
| Serialização e compressão justificadas | ADR 0024 (ZSTD 3 medido contra Snappy e GZIP; partição por quinquênio) |
| ADR com a opção nula | ADR 0025 (recarga agendada contra CDC) |
| Diário das semanas 7 a 10 | [docs/diario/diario_de_bordo.md](docs/diario/diario_de_bordo.md) |
| Testes sem banco nem Kafka no CI | `python -m unittest discover -s tests -p "test_unit_*.py"` (job `testes-unitarios`) |

---

## 🧾 Entrega E3 — Camada analítica transformada, testada e orquestrada

| Item do checklist | Evidência |
|---|---|
| Modelo com fato e dimensão, grão declarado e dimensão de variação lenta | Fato `fct_retencao_curso`, "um registro por curso canônico" (`transform/models/marts/_marts.yml`, migração 0023). `dim_curso` em SCD tipo 2 na gold (migração 0025, [ADR 0028](docs/adr/0028-dim-curso-scd-tipo-2.md)) e no dbt (snapshot `snap_atributos_curso`) |
| Transformações versionadas em dbt, em camadas | [Transformações em dbt](#transformações-em-dbt-staging-intermediate-e-marts): staging, intermediate e marts, [ADR 0029](docs/adr/0029-transformacoes-em-dbt.md) |
| Testes de esquema, volume, unicidade, integridade e distribuição | [docs/testes_de_dados.md](docs/testes_de_dados.md); `tests/test_dbt_dado_ruim.py` prova que cada um falha com dado injetado |
| Orquestração agendada com grafo, retry e backfill demonstrado | [Orquestração (Dagster)](#orquestração-dagster), [docs/orquestracao.md](docs/orquestracao.md) e os logs em [docs/orquestracao/evidencias/](docs/orquestracao/evidencias/) |
| Consulta otimizada com `EXPLAIN (ANALYZE, BUFFERS)` antes e depois | [docs/explain/](docs/explain/) e a seção 5 de [03_ENGENHARIA_FISICA_E_TUNING_SGBD.md](docs/arquitetura/03_ENGENHARIA_FISICA_E_TUNING_SGBD.md): de 1.566 para 14 buffers e de 35,6 ms para 0,42 ms (migração 0024) |
| Frescor e SLA de uma tabela de consumo | [Frescor e SLA do painel](#frescor-e-sla-do-painel), [docs/frescor_sla.md](docs/frescor_sla.md) |
| ADR de modelagem analítica e ferramentas | [ADR 0030](docs/adr/0030-modelagem-analitica-e-ferramentas.md): estrela contra Data Vault e OBT, quatro grãos medidos, dbt e Dagster contra a opção nula |
| Painel que responde à pergunta da E1 | Visão Executiva do painel, a partir de `dbt_marts.painel_cursos_criticos` (roteiro na seção D abaixo) |

Cada item foi rodado de novo num banco vazio no dia da entrega, pelo mesmo job do agendamento mensal: [docs/verificacao_e3.md](docs/verificacao_e3.md), com o resultado de cada um e os dois problemas encontrados e corrigidos.

## 🧾 Entrega E4 — Plataforma completa, governada e defendida (em andamento)

| Item do checklist | Evidência |
|---|---|
| Consumo duplo: painel e camada semântica de métricas, com definição versionada | Fórmulas em `transform/macros/metricas.sql`, registro versionado em `transform/seeds/metricas_definicoes.csv`, recortes em `dbt_marts.metricas_por_recorte`, que o painel lê. Ver [docs/camada_semantica_e_etl_reverso.md](docs/camada_semantica_e_etl_reverso.md) |
| ETL reverso para um sistema onde alguém age | `src/etl_reverso/fila_intervencao.py` → `operacional.fila_intervencao` (migração 0029): a fila de intervenção da coordenação de curso e do DEG |
| Catálogo e linhagem da fonte ao consumo | [docs/catalogo/linhagem.md](docs/catalogo/linhagem.md), gerado por `src/governanca/linhagem.py`: grafo do portal ao painel e à fila, catálogo de ativos (quem grava, dado pessoal, quem lê) e trilhas de coluna do painel ao arquivo do portal. Consumidores como `exposures` do dbt (`transform/models/_exposures.yml`), também no dbt docs do GitHub Pages. O CI falha se a linhagem quebrar |
| Controle de acesso por linha e por coluna, com privilégio mínimo | Papel `secretaria_campus` (migração 0030): RLS por campus lotado e `id_discente` fora do grant de colunas em `silver.movimentacoes_vinculos`. Demonstração em `src/db/demonstrar_controle_de_acesso.py`, explicação em [docs/controle_de_acesso.md](docs/controle_de_acesso.md), atualização do [ADR 0010](docs/adr/0010-controle-de-acesso-leitura.md) |
| Análise de LGPD do que foi construído | [docs/analise_lgpd.md](docs/analise_lgpd.md): para cada dado pessoal, base legal, retenção, descarte e quem lê; reidentificação por cruzamento medida (PIBIC × vínculos: 1,0% dos planos com menos de 5 candidatos, só na bronze e na silver restritas); lacunas encaminhadas, e a do nome do responsável na fila já com prazo de 2 anos (migração 0034) |
| Portfólio dos 5 ADRs com gatilhos de revisão | [docs/adr/README.md](docs/adr/README.md): 0032 (E1), 0024 e 0025 (E2), 0030 (E3) e [0033](docs/adr/0033-disponibilizacao-camada-semantica-e-etl-reverso.md) (E4, disponibilização com a opção nula), cada um com o estado dos gatilhos no semestre |
| Retrospectiva do ciclo de vida, no diário de bordo | [docs/diario/diario_de_bordo.md](docs/diario/diario_de_bordo.md): semanas 15 e 16 e a retrospectiva da geração à disponibilização, com os gatilhos de ADR que dispararam e o que faríamos diferente |

---

## 🚀 2. Como Reproduzir o Projeto do Zero

### Atalho: tudo com Docker (um comando)
```bash
docker compose up --build
```
Sobe o PostgreSQL, roda o pipeline inteiro (API CKAN → bronze → silver → gold →
banco → vetorização) e abre o painel em http://localhost:8501. A primeira execução
baixa o modelo de embedding (~240 MB) e vetoriza ~12,5 mil planos de IC, o que leva
de vários minutos a meia hora em CPU, conforme a máquina; as seguintes só vetorizam o
que mudou. Para pular os planos de IC: `VETORIZAR_TIPOS=curso,documentacao`.

### A. Instalação do Ambiente
```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```
Todos os comandos abaixo assumem o `.venv` ativado (`deactivate` para sair).

### B. Execução do Pipeline de Dados (Bronze $\rightarrow$ Silver $\rightarrow$ Gold)
Cada etapa lê a camada anterior do PostgreSQL e grava a sua nele; nenhuma gera arquivo.
```bash
# 0. Banco: sobe o PostgreSQL e aplica as migrações do esquema
docker compose up -d db
python3 src/db/migrar.py

# 1. Ingestão automatizada via API CKAN e do Censo INEP -> bronze.* (Semana 1 - Dia 3)
python3 src/ingestion/ckan_client.py
python3 src/ingestion/inep_censo_superior.py
python3 src/ingestion/cnpq_valor_bolsa.py     # valor da bolsa IC (CNPq); sem ele, valem as vigências versionadas

# 2. Transformação Silver: bronze.* -> silver.* (Semana 2 - Dia 1)
python3 src/pipeline/transform_silver.py

# 3. Camada Gold: silver.* -> gold.*, agregada em SQL no banco (gold.atualizar_gold, ADR 0027)
python3 src/pipeline/build_gold.py

# 4. Auditoria de qualidade (12 achados) e análise de k-anonimato, lidas da bronze (Semana 1 - Dias 4 e 5)
python3 src/audit/quality_auditor.py
python3 src/privacy/lgpd_check.py

# 5. Povoamento dimensional (Silver 3NF e Star Schema da gold), view do painel, camadas dbt e lago Delta
python3 src/db/povoar_dimensional.py
python3 src/db/atualizar_view_painel.py        # REFRESH da gold.mv_dashboard_executivo, que o painel lê
pip install -r requirements-dbt.txt && bash scripts/dbt.sh build --full-refresh
python3 src/etl_reverso/fila_intervencao.py     # ETL reverso: fila de intervenção da coordenação (E4)
python3 src/governanca/linhagem.py --verificar  # linhagem confere com o código (E4; roda no CI, fora do rodar_pipeline.sh)
python3 src/db/exportar_lago.py --janelas-alteradas

# 6. Busca semântica e dicionário de dados do banco
python3 src/busca/vetorizar.py
python3 src/db/gerar_dicionario.py

# 7. (Opcional) Sincronização incremental da gold com o Supabase; pulada sem SUPABASE_DATABASE_URL
python3 src/db/sincronizar_supabase.py
```
Os passos 0 a 7 estão em sequência em `bash scripts/rodar_pipeline.sh` (com o banco no ar).

### C. Execução dos Testes Automatizados
```bash
python3 -m unittest discover -s tests -p "test_*.py"
```
Os `test_unit_*` rodam sem banco. Os demais são pulados sem o banco no ar, e os `test_dbt_*` também
sem o dbt instalado (`pip install -r requirements-dbt.txt`).

### D. Execução do Dashboard Interativo (Streamlit)
```bash
streamlit run src/dashboard/app.py
```
O painel lê a gold do banco. Sem banco, lê `export/gold.json`, se existir
(`python3 src/db/exportar_gold.py`), que é o que a versão do GitHub Pages usa. Com o
banco no ar, a aba **Busca Semântica** e o assistente de chat aparecem no painel.

**Roteiro: a resposta à pergunta da E1.** A pergunta do DEG (`docs/challenge_canvas.md`) é *em
quais cursos a retenção e o atraso na integralização são mais críticos, demandando intervenção
prioritária?*

1. Abra o painel. A página inicial, **📊 Visão Executiva (DEG)**, começa pela pergunta e pela resposta.
2. A frase de resposta diz quantos cursos estão em **retenção crítica** (o quartil mais alto do
   Índice de Retenção Crítica) e quais são os primeiros da fila de intervenção, que considera só os
   cursos com 30 ou mais ingressantes (ADR 0006). Na carga de 24/11/2026, são 23 cursos em retenção
   crítica, 22 deles na fila, e o primeiro é Computação.
3. A tabela logo abaixo é o ranking de todos os cursos, com a evasão, o atraso médio na formatura e o
   percentual de formados no prazo ideal, que mostram por que cada curso está ali. O seletor de
   coortes na barra lateral troca o período (o padrão é o oficial, de turmas com 8+ anos), e a aba
   **📋 Fila de Intervenção** mostra a fila em que a coordenação registra o andamento.
4. A legenda diz de onde vem o ranking, `dbt_marts.painel_cursos_criticos` (a camada transformada
   em dbt), e de quando são os dados. Se os dados passarem do SLA de frescor de 35 dias, aparece um aviso.
5. Para o detalhe de um curso da fila, use **🔍 Detalhe por Curso** no menu lateral. A matriz de
   atraso contra evasão, mais abaixo na Visão Executiva, mostra onde ele fica entre os demais.

O ranking é o mesmo no painel local, que lê o banco, e no GitHub Pages, que lê o `export/gold.json`
gerado pelo CI. Sem a camada dbt (banco ou export antigos), o painel calcula o mesmo ranking a
partir de `gold.retencao_cursos_unb` e indica isso na legenda.

---

## 🗄️ Banco de Dados (PostgreSQL + pgvector)

O banco guarda o medalhão inteiro, um esquema por camada:

| Esquema | Conteúdo | Dado pessoal? |
| :--- | :--- | :--- |
| `bronze` | Recursos do portal como vieram, tudo em texto, e a procedência de cada download (`bronze.ingestoes`) | Sim (nascimento, raça/cor, nome de bolsista) |
| `silver` | Dado limpo e tipado, com PK, FK e `CHECK` | Sim (registro individual) |
| `gold` | Agregados por curso, com `CHECK (total >= 5)` garantindo o k-anonimato | Não |
| `busca` | Documentos vetorizados (pgvector, 384 dimensões, índice HNSW) | Não |

- **Esquema versionado:** as migrações em `db/migrations/` rodam em ordem, uma vez cada
  (`python3 src/db/migrar.py`); editar uma migração já aplicada é erro, e a mudança
  entra numa migração nova.
- **Contrato:** `gravar(df, tabela)` (`src/db/tabelas.py`) recusa DataFrame com coluna
  que a tabela não tem, ou sem coluna obrigatória. Coluna nova no pipeline exige migração.
- **Gravação idempotente:** cada tabela (e a silver inteira) é esvaziada e regravada
  numa transação só, preservando a ordem das linhas (`_ordem`), da qual a gold depende.
- **Sem arquivo em disco:** a ingestão lê o recurso baixado na memória e grava a
  bronze; encoding, separador, tamanho e sha256 de cada download ficam em
  `bronze.ingestoes`, que é a evidência usada pela auditoria de qualidade.
- **Privilégio mínimo:** o papel `observatorio_leitura` lê `gold` e `busca` e não
  enxerga `bronze` nem `silver` (`GRANT observatorio_leitura TO <usuario>`).
- **Dicionário:** `docs/dicionario_dados_banco.md` é gerado do catálogo do banco
  (`COMMENT ON` das migrações), então não desatualiza em relação ao esquema.

Conexão: variável `DATABASE_URL` (ou arquivo `.env`, ver `.env.example`). Sem ela, os
scripts usam o banco do `docker-compose.yml` em `localhost:5435`.

**Pool de conexões:** as leituras do painel, da busca semântica e de `consultar`/`ler`
(`src/db/tabelas.py`) pegam conexão de um pool (`psycopg_pool`, `conexao_do_pool()` em
`src/db/conexao.py`), um por URL, compartilhado pelas sessões do Streamlit e fechado na saída do
processo. Padrão: 1 a 10 conexões, 10 s de espera por uma conexão livre, conexão ociosa fechada
depois de 5 min e renovada depois de 30 min; mude com `POOL_MINIMO`, `POOL_MAXIMO`,
`POOL_ESPERA_S`, `POOL_OCIOSA_S` e `POOL_VIDA_MAXIMA_S`. As conexões aparecem em
`pg_stat_activity` como `observatorio_pool` e não usam prepared statements, que o pooler
transacional do Supabase (porta 6543) não aceita. Sem banco no ar, a primeira leitura falha na
hora e o painel cai no export estático. `tests/test_banco_pool.py` dispara 20 requisições em
paralelo num pool de 5 e confere que o banco nunca vê mais de 5 conexões.

> ⚠️ **Banco remoto (ex.: Supabase):** o pipeline grava as três camadas em
> `DATABASE_URL`, e bronze e silver têm registro individual de discente. Rode o
> pipeline num banco local ou restrito; o que é público (painel no GitHub Pages) só
> recebe a gold, pelo export `export/gold.json` que o CI gera a partir do banco.

**Supabase:** a última etapa do pipeline, `src/db/sincronizar_supabase.py`, envia a gold, o
Star Schema e `busca.documentos` do banco local para `SUPABASE_DATABASE_URL`. A comparação é
pela chave natural: insere o que é novo, atualiza o que mudou (`--somente-inserir` desliga a
atualização) e não apaga nada; rodar de novo sem mudança não escreve nenhuma linha. No CI a
etapa usa o secret `SUPABASE_DATABASE_URL` e não roda em pull request. Depois da cópia, a etapa
(`--verificar`) audita o Supabase com `src/db/reconciliar_supabase.py`: bronze e silver vazias, k ≥ 5
na gold, nenhum papel público em bronze e silver, contagens iguais às do banco local e conexão por
SSL. Se o veredito não for `APROVADO`, a etapa falha. Para rodar só a auditoria:
`python3 src/db/reconciliar_supabase.py --markdown` (detalhes no [guia de disponibilização online](docs/disponibilizacao_online_supabase.md)
e na [ADR 0031](docs/adr/0031-escopo-disponibilizacao-online-supabase-lgpd.md)).

### Transformações em dbt (staging, intermediate e marts)
O projeto `transform/` reconstrói a camada de consumo a partir da Silver 3NF, com dbt, em três
camadas e três esquemas: `dbt_staging` (views que só renomeiam a silver, sem o `id_discente`),
`dbt_intermediate` (atributos do curso, coortes maduras, métricas com k ≥ 5 e IRC) e `dbt_marts`
(`dim_curso`, `dim_campus`, `fct_retencao_curso` e `painel_cursos_criticos`, o ranking que responde
à pergunta da E1). A `dim_curso` guarda histórico (SCD tipo 2) a partir do snapshot
`snap_atributos_curso`, no esquema `dbt_snapshots`. Só os marts são legíveis pelo papel `observatorio_leitura`.

```bash
pip install -r requirements-dbt.txt
bash scripts/dbt.sh build --full-refresh     # modelos, seed, snapshot e 79 testes de dados, na ordem do grafo
bash scripts/dbt.sh docs generate --static   # documentação e linhagem: transform/target/static_index.html
```

O teste `reconcilia_fato_retencao_com_a_gold` exige que o fato do dbt seja igual, curso a curso,
ao `gold.fato_retencao_curso` do pipeline Python. O CI roda o `dbt build` a cada push e publica a
documentação com a linhagem no GitHub Pages, em `/dbt/`. Escolha da ferramenta e opção nula
avaliada: [ADR 0029](docs/adr/0029-transformacoes-em-dbt.md).

Os testes cobrem esquema (contrato de tipos), volume, unicidade, integridade referencial,
distribuição (salto de série entre coortes, desfechos por coorte, curso que some, mediana da evasão)
e o que o domínio tem de sujo (permanência negativa, saída antes do ingresso).
`tests/test_dbt_dado_ruim.py` prova que cada um falha ao injetar um dado ruim numa cópia da silver, e
`tests/test_dbt_scd2.py` reclassifica um curso e confere que a `dim_curso` abre uma versão sem apagar a anterior.
As variáveis `esquema_silver` e `prefixo_esquema` do dbt existem só para essa prova; com os padrões, o
pipeline não muda.
Limites, origem de cada um e a tabela de injeções: [docs/testes_de_dados.md](docs/testes_de_dados.md).

### Orquestração (Dagster)
O pipeline também roda como um grafo do Dagster (`orquestracao/`, ADR 0030). Cada etapa chama o
mesmo script deste roteiro, com dependências explícitas e retry por etapa (3 novas tentativas, com
espera exponencial). Os 15 modelos, o seed do registro de métricas e o snapshot do dbt entram um a um, depois do star schema. O `atualiza-dados.yml`
dispara o job `pipeline_mensal` no dia 1 de cada mês, e o lago tem backfill por quinquênio de ingresso.

```bash
pip install -r requirements-orquestracao.txt
dagster dev -m orquestracao                     # UI em http://localhost:3000
dagster job execute -m orquestracao -j pipeline_mensal
dagster asset materialize -m orquestracao --select lago_vinculos_por_quinquenio --partition-range 2000...2025   # hoje; INTERVALO_BACKFILL dá o atual
```

Retry com o banco derrubado de propósito, falha definitiva, backfill de uma janela perdida e o job
completo, com os logs: [docs/orquestracao.md](docs/orquestracao.md).

### Lago em formato aberto (Delta Lake)
`src/db/exportar_lago.py` exporta a Silver 3NF (sem `silver.discentes`) e o Star Schema da
gold para tabelas Delta Lake em `data/lake/lote/` (não versionado). São arquivos Parquet com
ZSTD e o log de transações do Delta, que DuckDB, Spark, Polars ou pandas leem sem o banco.
Escolha do formato, da compressão e do particionamento: [ADR 0024](docs/adr/0024-lago-delta-parquet-zstd.md).

```bash
python3 src/db/exportar_lago.py                      # regrava todas as tabelas (idempotente)
python3 src/db/exportar_lago.py --quinquenio 2020    # reprocessa só essa janela dos vínculos
```

Cada execução é uma versão nova da tabela com o mesmo conteúdo, e não linhas a mais.
`silver.movimentacoes_vinculos` é particionada por quinquênio de ingresso, como no
PostgreSQL. `--quinquenio` regrava só as partições pedidas e deixa as outras intactas.
Leitura com DuckDB:

```sql
INSTALL delta; LOAD delta;
SELECT quinquenio_ingresso, tipo_saida_grupo, count(*)
FROM delta_scan('data/lake/lote/silver/movimentacoes_vinculos')
GROUP BY ALL ORDER BY ALL;
```

### Captura de mudanças (CDC com Debezium)
O segundo caminho até o lago, opcional (fora do pipeline e do CI). Por que a recarga
periódica é o mecanismo principal e o CDC é opcional, com latência e custo medidos:
[ADR 0025](docs/adr/0025-mecanismo-de-ingestao-recarga-e-cdc.md).
O OLTP aqui é a Silver 3NF, o modelo transacional da E1: as mudanças de `silver.cursos`,
`silver.estruturas_curriculares` e `silver.movimentacoes_vinculos` saem do WAL do PostgreSQL
por decodificação lógica (`pgoutput`, publicação `observatorio_cdc` da migração 0020), passam
pelo Debezium e pelo Kafka e chegam a tabelas Delta em `data/lake/cdc/`.

O serviço `db` sobe sempre com `wal_level=logical`, com ou sem o profile `cdc`. Todas as portas publicadas (PostgreSQL 5435, painel 8501, Kafka 9092 e Kafka Connect 8093) só
escutam em `127.0.0.1`: Kafka e Connect não têm autenticação.
`scripts/cdc.sh` usa `curl` e `jq`.

```bash
docker compose --profile cdc up -d db kafka connect   # banco, Kafka e Debezium
python3 src/db/migrar.py                               # cria a publicação
bash scripts/cdc.sh registrar                          # conector + slot de replicação (faz o snapshot inicial)
python3 src/cdc/consumidor.py                          # aplica as mudanças no lago (Ctrl+C para parar)
python3 src/cdc/demonstrar.py                          # INSERT, UPDATE e DELETE atravessando o fluxo
```

A demonstração insere, altera e exclui um curso sentinela no banco e mede quanto cada mudança
leva até aparecer no lago. No fim, o banco volta ao estado de antes. No lago, o sentinela
(`id_curso = 990001`) fica como linha marcada (`_deletado = true`). A demonstração usa um grupo
de consumidores próprio e pode rodar junto com o consumidor:

```
passo     latência   estado no lago
INSERT       0.87s   turno=DIURNO ativo=True _deletado=False _commit_lsn=2447817312
UPDATE       0.44s   turno=NOTURNO ativo=False _deletado=False _commit_lsn=2448437072
DELETE       0.64s   turno=NOTURNO ativo=False _deletado=True _commit_lsn=2448437288
```

- **Idempotente:** o consumidor aplica cada lote por `MERGE` na chave primária, e um evento
  só altera a linha se vier depois, no WAL, da última mudança aplicada nela. O offset só é
  confirmado no Kafka depois da gravação. Se o lote vier de novo, nada muda no lago, e
  reprocessar os tópicos inteiros (`--do-inicio`) também não.
- **Semântica de entrega:** o transporte é *no mínimo uma vez* e o efeito no lago é de
  *exatamente uma vez*. `python3 src/cdc/demonstrar_reprocessamento.py` força os
  reprocessamentos possíveis. Primeiro, o consumidor grava um lote de 100 mudanças e cai antes
  de confirmar o offset, e o Kafka entrega o lote de novo. Os 50 INSERTs são gravados antes de
  o UPDATE acontecer, e o UPDATE, numa transação própria, entra por outro `MERGE`: ele só vence
  a linha do lago pelo commit da transação (`_commit_lsn`). Depois, o grupo relê os tópicos
  do primeiro offset. Por fim, os sentinelas são excluídos, e o grupo relê tudo outra vez, com
  os INSERTs antigos, sem ressuscitar nenhum. A demonstração usa um grupo de consumidores
  próprio (`observatorio-reprocessamento`) e pode rodar junto com o consumidor.
  A impressão digital do lago (sha256 de todas as linhas, inclusive `_gravado_em`) não muda
  com o reprocessamento: nenhuma linha é sequer regravada. A demonstração também confere que
  o lote mudou o lago e chegou com o valor do UPDATE (turno `NOTURNO`), com commit posterior
  ao do INSERT:

  ```
  cenário                                    mensagens lidas  linhas no lago  sentinelas vivos   impressão digital
  estado inicial (tópicos esvaziados)                      0         153,001                 0   c44e70a2ae08
  lote gravado, queda antes de confirmar                 100         153,001                50   8ced07c73c2c
  retomada: o lote é entregue de novo                    100         153,001                50   8ced07c73c2c
  reprocessamento do primeiro offset                 766,353         153,001                50   8ced07c73c2c
  sentinelas excluídos do banco                           50         153,001                 0   0954a3c5f0fb
  reprocessamento depois da exclusão                 766,403         153,001                 0   0954a3c5f0fb
  ```

  Os números variam de uma execução para outra: a impressão digital inclui a hora da gravação,
  e as mensagens lidas crescem com o histórico dos tópicos. O que vale é a igualdade dentro de
  cada execução. Depois da primeira, os 50 sentinelas ficam no lago marcados com
  `_deletado = true`, e por isso a linha "estado inicial" já tem 153.001 linhas. Numa primeira
  execução, ela teria 50 a menos.

  Confirmar o offset antes de gravar daria *no máximo uma vez*: uma queda entre as duas
  operações perderia o lote em silêncio. Só um reprocessamento manual do tópico (`--do-inicio`)
  o recuperaria, e só enquanto o tópico ainda tiver o histórico: os tópicos não têm volume, e
  recriar o container do Kafka apaga tudo. Não há transação entre o Kafka e o Delta, e o
  exatamente-uma-vez de ponta a ponta sai da idempotência do MERGE.
- **Exclusão:** um DELETE vira marca (`_deletado = true`), para que um INSERT antigo
  reprocessado não ressuscite a linha. Quem lê filtra por `NOT _deletado`.
- **TRUNCATE:** a recarga da Silver 3NF começa com `TRUNCATE`, que marca as linhas anteriores
  a ele. Depois de rodar `src/db/povoar_silver_3nf.py` com o CDC no ar, o lago ficou idêntico
  ao banco, tupla a tupla (152.680 vínculos).
- **Arquivos pequenos:** cada `MERGE` grava arquivos novos. O consumidor os junta
  (`optimize.compact`) a cada 50 lotes e ao esvaziar os tópicos.
- **Slot de replicação:** o slot segura WAL enquanto o conector está parado. `bash scripts/cdc.sh remover`
  apaga o conector, os offsets dele e o slot. `max_slot_wal_keep_size=2GB` limita o estrago se
  ninguém remover.
- **Fluxo interrompido:** há três jeitos de o fluxo perder eventos: o slot é invalidado
  pelo `max_slot_wal_keep_size`, o container do Kafka é recriado (os tópicos não têm volume) ou
  os tópicos foram criados antes da retenção sem limite de tempo. Em qualquer um deles,
  `remover` e `registrar` refazem o snapshot. O snapshot só traz as linhas que ainda existem.
  Por isso, ao fim do snapshot de cada tabela, o consumidor marca como excluídas as linhas do
  lago anteriores a ele: assim, um DELETE perdido não deixa a linha viva. O conector cria os
  tópicos com `retention.ms=-1`: um consumidor parado não perde eventos por tempo.
- **Banco recriado ou restaurado:** o WAL recomeça numa posição menor que a do lago, e os
  eventos novos perderiam o `MERGE` para as linhas antigas. O consumidor compara o lago com
  `pg_current_wal_lsn()` quando chega um lote mais antigo que o lago. Se o lago estiver à
  frente, ele aborta e pede para apagar `data/lake/cdc/`.
- **Mudança de esquema:** as colunas e a chave são lidas do catálogo só quando o consumidor sobe.
  Uma coluna nova na Silver é ignorada sem aviso. Alterou a Silver? Apague `data/lake/cdc/` e
  reprocesse com `python3 src/cdc/consumidor.py --do-inicio --ate-esvaziar`.

### Frescor e SLA do painel
A view do painel (`gold.mv_dashboard_executivo`) tem SLA de 35 dias: ser atualizada a cada 35
dias e processar uma publicação nova do portal em até 35 dias. A idade do dado na origem não
entra, porque não depende do pipeline. `src/db/frescor.py` mede as duas coisas e sai com erro
quando o SLA é violado. Ele roda todo dia contra o Supabase (`.github/workflows/frescor.yml`) e a
cada execução do Medalhão. O painel mostra a data da última atualização na barra lateral e avisa
quando ela passa do SLA. Detalhes em [`docs/frescor_sla.md`](docs/frescor_sla.md).

```bash
python3 src/db/frescor.py --fonte                     # view local e publicações do portal
```

### Dado atrasado e reprocessamento de janela
Uma saída só entra no arquivo do portal quando é registrada (a formatura, com o registro do
diploma), então um semestre continua recebendo vínculos depois de terminar. No SIGAA publicado
em 15/07/2024, o 2023/1 tem 4.176 formaturas, e o 2024/1, só 651. Cada carga da Silver 3NF
grava a marca d'água (o último período dado como fechado: fim do semestre mais 4 meses de
tolerância, antes da publicação) e um retrato dos vínculos por ano de ingresso, desfecho e
período de saída. A view `silver.chegadas_por_carga` compara cada carga com a anterior:

| Chegada | Período de saída | Tratamento |
|---|---|---|
| `NO_PRAZO` | depois da marca d'água da carga anterior, ainda aberto | aceita |
| `ATRASADA` | até a marca d'água da carga anterior, já dado como fechado | aceita e registrada; aviso no log quando revisa coorte já publicada na gold |
| `SEM_PERIODO` | sem período (ativo, cancelado no SIGAA, formado sem diploma) | aceita |

Nada é descartado: a fonte é a referência, e a gold é recalculada a cada carga. No lago,
`--janelas-alteradas` regrava só os quinquênios que diferem do banco, e as outras partições
ficam com os mesmos arquivos. Decisão e medições: [ADR 0026](docs/adr/0026-dado-atrasado-marca-dagua.md).

```bash
python3 src/db/dado_atrasado.py                       # o que chegou na última carga, por quinquênio
python3 src/db/dado_atrasado.py --medir               # atraso do registro do diploma no SIGRA
python3 src/db/exportar_lago.py --janelas-alteradas   # regrava só as janelas que mudaram
python3 src/db/demonstrar_dado_atrasado.py            # uma publicação no prazo e uma atrasada, desfeitas no fim
```

### Busca semântica
Cada curso da gold, cada plano de iniciação científica (título, ano, curso e linha,
sem nome nem matrícula) e cada seção da documentação em `docs/` (subpastas incluídas) e do
`README.md` vira um documento vetorizado com o modelo multilíngue
`paraphrase-multilingual-MiniLM-L12-v2`. A busca é híbrida (ADR 0011): combina a distância de
cosseno no pgvector com a busca em texto completo e por trigramas no título, que acham sigla e
nome exato (`"ADR 0028"`). Consulta sem relação com nada volta vazia:

```bash
python3 src/busca/buscar.py "inteligência artificial na saúde" --tipo projeto_pibic -k 10
python3 src/busca/buscar.py "risco de reidentificação dos alunos" --tipo documentacao
python3 src/busca/buscar.py "engenharias com formatura muito atrasada" --tipo curso
```

**Limite medido:** o embedding capta tema, não número. Nos planos de IC e na
documentação a busca acerta bem (ex.: 0,83 de similaridade no primeiro resultado de
"inteligência artificial na saúde"). Já "cursos noturnos com muita evasão" acerta o
turno mas mistura faixas de evasão, mesmo com o texto de cada curso descrevendo a
faixa ("evasão alta", "formatura com muito atraso"). Para filtrar por atributo, use
SQL em `gold.retencao_cursos_unb` ou o painel.

**Qualidade medida:** `tests/test_banco_busca.py` tem 20 consultas com o documento esperado e exige
recall@5 de ao menos 0,8 por tipo. O relatório caso a caso sai com
`python3 tests/test_banco_busca.py --relatorio`.

---

## 💬 Chat com os dados (LLM local)

**Assistente** do painel (botão no canto inferior direito): um modelo local (Ollama) responde perguntas consultando só a gold agregada, em modo somente leitura ([ADR 0034](docs/adr/0034-chat-llm-local.md)).

```bash
docker compose up -d db && python3 src/db/migrar.py        # cria o usuário observatorio_chat (migração 0033) e aplica a senha de CHAT_DATABASE_URL
scripts/chat.sh                                             # sobe o Ollama (GPU NVIDIA/AMD se houver, senão CPU) e baixa o modelo (1ª vez: ~4,7 GB)
streamlit run src/dashboard/app.py                               # botão do assistente no canto inferior direito
python3 src/chat/agente.py "quais os 5 cursos com maior IRC?"     # ou pelo terminal
```

Fora do Docker, aponte `OLLAMA_URL` e `CHAT_DATABASE_URL` no `.env` (veja `.env.example`). Nunca aponte para o Supabase.

**GPU e cluster:** `scripts/chat.sh` detecta GPU NVIDIA (`nvidia-smi`, exige nvidia-container-toolkit) ou AMD (`/dev/kfd`) e sobe o Ollama com ela (`docker-compose.gpu-*.yml`); sem GPU, usa CPU. Com o Ollama instalado fora do Docker, ele já usa a GPU sozinho. Ao aquecer, o painel registra no log se o modelo ficou em `gpu`, `cpu` ou `misto`. Para usar um servidor ou cluster de LLM com API do Ollama (ou um gateway na frente de vários), defina `OLLAMA_URL` (fora do Docker) ou `OLLAMA_URL_REMOTO` (painel no compose) e `OLLAMA_API_KEY` (enviada como `Bearer`); com `OLLAMA_URL_REMOTO` o `scripts/chat.sh` não sobe o Ollama local. Atenção: com servidor remoto, as linhas devolvidas pelas consultas (dados agregados) saem da máquina; use só um cluster da própria instituição.

**Guardrails:** [`src/chat/guardrails.py`](src/chat/guardrails.py) barra, antes do modelo, injeção de prompt, pedido de alterar/apagar dados, pedido de dado pessoal, assunto fora do Observatório e pergunta vazia ou longa; na resposta, refaz o que vier em outro idioma ou vazar SQL/tabelas e mascara CPF e e-mail.

**Operação:** a primeira pergunta depois de subir o Ollama, ou de mudar o prompt, leva vários minutos (o modelo processa o prompt em CPU); o painel aquece o modelo ao abrir e `OLLAMA_KEEP_ALIVE` (padrão `2h`) o mantém na memória. Para depurar, abra o painel com `?sql=1` e o SQL de cada resposta aparece.

## 🔄 CI/CD e Publicação

O workflow [`.github/workflows/medalhao.yml`](.github/workflows/medalhao.yml) roda
a cada `push` na `main`, em cada Pull Request e sob demanda (`workflow_dispatch`):

1. **Job `pipeline`** — executa o medalhão do zero numa máquina limpa, com um
   PostgreSQL com pgvector como serviço: migrações → ingestão CKAN e INEP (bronze) →
   Silver → Gold → auditoria → privacidade → Silver 3NF e Star Schema → `dbt build` e a
   documentação do dbt → verificação da linhagem → ETL reverso (fila de intervenção) → lago Delta →
   validação do grafo do Dagster e backfill das janelas
   do lago → vetorização de cursos e documentação → dicionário, cada etapa gravando direto
   no banco. Roda a suíte de testes como verificação determinística dos contratos da camada
   Gold e do banco, confere o SLA de frescor e, fora de pull request, sincroniza o Supabase. As camadas Bronze/Silver
   (que contêm dado pessoal) **nunca** saem do runner; só o export da Gold agregada
   (k ≥ 5, `export/gold.json`) e os relatórios em `docs/` são empacotados.
2. **Jobs `site` e `deploy`** — o `site` monta o site e envia o artefato do Pages, e o `deploy`,
   num job separado, publica o dashboard Streamlit completo no **GitHub Pages**
   via [`stlite`](https://github.com/whitphx/stlite) (Python roda no navegador do
   usuário, sem servidor): **https://observatorio-unb.github.io/observatorio-unb/**, e a
   documentação do dbt com a linhagem em `/dbt/`.

Na `main`, os runs ficam no grupo de concorrência `pages`, um de cada vez. Nos PRs, cada um tem o
próprio grupo, para um PR não cancelar o run de outro.

Os testes unitários (`test_unit_*`) e o limite de tamanho dos arquivos versionados rodam no
[`lint.yml`](.github/workflows/lint.yml). O [`frescor.yml`](.github/workflows/frescor.yml) confere o SLA no Supabase todo dia.

A atualização dos dados fica em [`.github/workflows/atualiza-dados.yml`](.github/workflows/atualiza-dados.yml),
que roda no dia 1 de cada mês (06:00 UTC) e sob demanda: coleta as fontes (portal
dados.unb.br, INEP e valor da bolsa IC do CNPq) e roda o job `pipeline_mensal` do Dagster
(`dagster job execute -m orquestracao -j pipeline_mensal`) e os testes. Se algo mudou, o `github-actions[bot]` commita direto
na `main` a série do valor da bolsa (`data/bronze/cnpq_valor_bolsa_ic.json`) e os relatórios gerados
(`docs/relatorio_qualidade.md`, `docs/registro_privacidade_lgpd.md` e `docs/dicionario_dados_banco.md`).
A gold não é versionada: em seguida, o workflow dispara o `medalhao.yml`, que refaz o export a partir
do banco e republica o painel.

**Configuração única necessária:** em *Settings → Pages*, definir *Source* =
**GitHub Actions**.

---

## 📄 Licença

Código licenciado sob **GNU General Public License v3.0** — ver [LICENSE](LICENSE).
Os dados brutos são do portal [dados.unb.br](https://dados.unb.br); as camadas
derivadas (Gold) seguem os termos de uso do portal de origem.

---

## 📊 3. Principais Resultados e Achados

Recorte: SIGRA + SIGAA, coortes de ingresso 2010-2016 (as com 8 anos ou mais de acompanhamento). Os números abaixo são da carga de 24/11/2026, a do painel publicado, e vêm da camada semântica (`dbt_marts.metricas_por_recorte`); a atualização mensal pode alterá-los.

1. **Taxa de Formatura no Tempo Ideal**: Apenas **50,43%** dos formados na UnB concluem o curso dentro do prazo regulamentar da matriz curricular.
2. **Tempo Médio Global de Conclusão**: **11,77 semestres** (~5,9 anos).
3. **Cursos com Maior Retenção Crítica (IRC)**: 23 cursos estão em retenção crítica, o quartil mais alto do IRC; 22 deles têm 30 ou mais ingressantes e formam a fila de intervenção (ADR 0006). Os primeiros da fila são *Computação*, *Ciência da Computação*, *Línguas Estrangeiras Aplicadas - MSI* e *Teoria, Crítica e História da Arte*.
4. **Cursos com Maior Pontualidade**: *Medicina* (83,72% no tempo ideal), *Direito* (82,75%) e *Língua de Sinais Brasileira - Português como Segunda Língua* (81,82%).
5. **Cursos Noturnos**: Apresentam evasão maior (**49,99%** vs. **40,62%** no diurno), pela razão das somas dos cursos de cada turno. Cursos com oferta diurna e noturna sob o mesmo nome formam um grupo à parte (44,55%).
6. **Taxa de Casamento dos Joins**: **100%** dos 152.680 vínculos de graduação integrados com estruturas curriculares.
