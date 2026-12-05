# Diário de bordo — Squad Observatório UnB

Registro semanal de processo, medições e decisões de engenharia da Squad (Semanas 01 a 14).

---

## Semana 01 — Ingestão CKAN, LGPD e Auditoria de Qualidade

**O que foi medido**

- Volume da base bruta: 60.695 registros no SIGRA (24,56 MB), 113 estruturas curriculares (76,4 KB) e 157 cursos catalogados (45,4 KB).
- Análise de quase-identificadores: cruzar `(curso, data_nascimento, sexo, raca_cor)` na base bruta do SIGRA resultou em 88,93% de indivíduos com $k = 1$ (reidentificação unívoca).
- Auditoria de qualidade: 8 anomalias identificadas, incluindo encoding ISO-8859-1 com acentos corrompidos, delimitação mista (`;` no SIGRA e `,` em Cursos) e campos com até 30 espaços em branco de padding.

**O que surpreendeu**

- 88,9% da base bruta de discentes era reidentificável unicamente cruzando apenas 4 atributos demográficos públicos, tornando inviável publicar dados individuais sem agregação.
- O portal de Dados Abertos da UnB não padronizava UTF-8 em todos os datasets, quebrando a ingestão programática padrão.

**O que foi decidido**

- Adotar a Arquitetura Medalhão (Bronze imutável, Silver tratada e Gold analítica). Registrado no [ADR 0001](../adr/0001-arquitetura-medalhao.md).
- Automatizar a ingestão programática via API CKAN 2.11 sem downloads manuais. Registrado no [ADR 0002](../adr/0002-ingestao-api-ckan.md).
- Garantir $k$-anonimato $\ge 5$ na Gold, excluindo identificadores pessoais da camada pública. Registrado no [ADR 0005](../adr/0005-privacidade-k-anonimato.md).
- Criar o Índice de Retenção Crítica (IRC) com peso 50% atraso e 50% evasão (proposta inicial; a fórmula em uso é 70% evasão e 30% atraso, ver o ADR 0006) para neutralizar o viés de sobrevivência. Registrado no [ADR 0006](../adr/0006-indice-retencao-critica.md).

**Pendências para a Semana seguinte**

- [x] Construir o pipeline de transformação Silver e geração da Gold em CSV.
- [x] Desenvolver o dashboard interativo em Streamlit para o DEG.
- [x] Redigir minuta de issue técnica para o CPD sobre as inconsistências do portal.

---

## Semana 02 — Pipeline de Transformação, Harmonização e Dashboard

**O que foi medido**

- Taxa de casamento da junção heterogênea: subiu de 86,09% para 97,54% (59.202 vínculos casados) após normalização NFKD e tabela de 32 sinônimos de cursos.
- Tempo de execução do pipeline em Python/Pandas: ~18 segundos para gerar a camada Gold em CSV.
- Evasão por turno na primeira versão: 52,54% no noturno contra 29,43% no diurno.

**O que surpreendeu**

- O viés de sobrevivência em cursos de alta evasão: analisar apenas concluintes fazia cursos como Física Computacional parecerem mais rápidos porque apenas 25% dos alunos formavam e os outros 75% evadiam.
- Cursos com o mesmo nome exato possuíam habilitações duplas (Bacharelado e Licenciatura) com matrizes curriculares totalmente distintas.

**O que foi decidido**

- Categorizar cursos com oferta dupla e matrizes distintas como `MISTO`. Registrado no [ADR 0004](../adr/0004-cursos-oferta-dupla-misto.md).
- Implementar mapeamento canônico de sinônimos de cursos com tabela de de-para. Registrado no [ADR 0003](../adr/0003-harmonizacao-canonica-cursos.md).
- Publicar o painel analítico diretamente no GitHub Pages usando WebAssembly via `stlite`. Registrado no [ADR 0007](../adr/0007-painel-streamlit-stlite-pages.md).

**Pendências para a Semana seguinte**

- [x] Integrar dados de Iniciação Científica (PIBIC).
- [x] Implementar simulador What-If de decisão orçamentária do DEG.
- [x] Estruturar esteira de CI/CD para deploy estático no GitHub Pages.

---

## Semana 03 — Iniciação Científica (PIBIC), Modelo CBA e CI/CD

**O que foi medido**

- Volume PIBIC: 12.793 planos de trabalho de iniciação científica aprovados entre 2018 e 2023, mapeados por curso e ano ([`docs/analise_social_pibic.md`](../analise_social_pibic.md)).
- Modelo CBA (*Cost-Benefit Analysis*) no simulador: cálculo do retorno econômico da evasão evitada com base no custo médio do discente na UnB (R$ 38.500/ano, referência do TCU e do Relatório de Gestão da UnB, ajustável no painel).
- Tempo de build e deploy no GitHub Actions com `stlite`: 2 minutos e 40 segundos.

**O que surpreendeu**

- O Stlite (WebAssembly) falhava ao tentar acessar arquivos locais do sistema operacional, exigindo empacotamento em tarball estático no CI.
- A base do PIBIC não continha a matrícula do bolsista no arquivo público, inviabilizando junção direta com discentes e exigindo agregação por departamento.

**O que foi decidido**

- Integrar a tabela de vigências históricas do CNPq para estimar o valor monetário das bolsas de IC por ano. Registrado no [ADR 0023](../adr/0023-valor-bolsa-ic-pela-tabela-do-cnpq.md).
- Automatizar o build e publicação dos artefatos do painel no GitHub Pages via job `deploy-pages` no workflow `.github/workflows/medalhao.yml`, conforme definido no [ADR 0007](../adr/0007-painel-streamlit-stlite-pages.md).

**Pendências para a Semana seguinte**

- [x] Ingerir a base do Censo da Educação Superior (INEP 2019) para benchmark nacional.
- [x] Iniciar a transição do pipeline baseado em CSVs para o PostgreSQL.

---

## Semana 04 — Benchmark Nacional INEP e Migrações PostgreSQL

**O que foi medido**

- Volume do Censo da Educação Superior 2019 (INEP): microdados de cursos com ~40.000 linhas processadas para comparar taxas de evasão e conclusão da UnB com outras IFES.
- Catálogo de migrações SQL: migrações versionadas criadas e rastreadas na tabela `public.schema_migrations`.
- Tempo de carga inicial das camadas no PostgreSQL: 32 segundos via Docker Compose.

**O que surpreendeu**

- O endpoint de download do Censo no INEP sofria instabilidades frequentes e erros de cadeia de certificados TLS, quebrando o CI quando a dependência era síncrona.
- Agregações de federais precisavam somar matrículas antes de aplicar o corte de relevância estatística, caso contrário cursos pequenos distorciam a mediana nacional.

**O que foi decidido**

- Adicionar fallback com cache local do arquivo do INEP e tratar exceções de rede no CI para não interromper a esteira. Registrado no [ADR 0008](../adr/0008-benchmark-inep-censo-2019.md).
- Formalizar o versionamento do banco via migrações SQL com checksum SHA-256 e advisory lock `70402026`, orquestrando a infraestrutura local com `docker-compose up -d db`. Registrado no [ADR 0009](../adr/0009-postgres-migracoes-contrato.md).

**Pendências para a Semana seguinte**

- [x] Implementar busca semântica vetorial com `pgvector` dentro do PostgreSQL.
- [x] Criar dicionário de dados automatizado a partir do catálogo do banco.
- [x] Unir a base do SIGAA à base histórica do SIGRA.

---

## Semana 05 — Busca Semântica pgvector e Unificação SIGAA + SIGRA

**O que foi medido**

- Índice HNSW no `pgvector`: 438 documentos vetorizados (cursos, planos PIBIC e documentação) com modelo local multilíngue `paraphrase-multilingual-MiniLM-L12-v2` (384 dimensões).
- Latência de busca por similaridade de cosseno: $< 5$ ms para consultas em linguagem natural no PostgreSQL.
- Base unificada SIGRA + SIGAA: expansão para 152.680 vínculos discentes (100% casados com matriz curricular).
- Janela de maturação estatística: corte de 8 anos fixado em 2016 (coortes com tempo suficiente para consolidação do desfecho).

**O que surpreendeu**

- O SIGAA e o SIGRA utilizavam convenções divergentes para desfechos: o SIGAA não trazia o semestre formal de saída para formados, apenas a data de registro do diploma.
- Arquivos nominais do SIGAA continham nomes completos de discentes e professores, violando princípios da LGPD.

**O que foi decidido**

- Unificar SIGAA e SIGRA como fontes oficiais, adotando o SIGAA como fonte primária. Registrado no [ADR 0012](../adr/0012-sigaa-uniao-com-sigra.md).
- Estimar o semestre de conclusão no SIGAA a partir da data de registro do diploma. Registrado no [ADR 0015](../adr/0015-semestre-de-saida-estimado.md).
- Definir evasão estritamente como qualquer saída do curso sem diploma registrado. Registrado no [ADR 0013](../adr/0013-evasao-saida-sem-diploma.md).
- Estabelecer janela de maturação mínima de 8 anos para análise de coortes na Gold. Registrado no [ADR 0014](../adr/0014-janela-maturacao-8-anos.md).
- Excluir sumariamente arquivos com identificação nominal da esteira de ingestão. Registrado no [ADR 0017](../adr/0017-arquivos-nominais-fora.md).
- Implementar busca semântica com extensão `pgvector`. Registrado no [ADR 0011](../adr/0011-busca-semantica-pgvector.md).

**Pendências para a Semana seguinte**

- [x] Modelar a normalização formal em 3NF da Silver e Star Schema da Gold.
- [x] Eliminar completamente os CSVs intermediários do repositório e do pipeline.

---

## Semana 06 — Normalização 3NF, Star Schema e Eliminação dos CSVs

**O que foi medido**

- Prova matemática de normalização: eliminação de anomalias de redundância e atualização na Silver, decomposta em 4 relações normalizadas (`discentes`, `cursos`, `estruturas_curriculares`, `movimentacoes_vinculos`).
- Modelo Star Schema na Gold: `dim_curso`, `dim_campus`, `dim_tempo` e `dim_perfil_social`, e as tabelas fato `fato_retencao_curso`, `fato_alunos_ativos` e `fato_pibic_perfil`.
- Particionamento por faixa de ano (`PARTITION BY RANGE (ano_ingresso)`) na tabela `silver.movimentacoes_vinculos`.
- Remoção de todos os arquivos `.csv` versionados no git, reduzindo o tamanho do repositório em mais de 30 MB.

**O que surpreendeu**

- Alunos ativos no SIGAA possuíam semestres de permanência que ultrapassavam o prazo máximo do curso sem evasão lançada (casos de retenção em processo de jubilamento ou com trancamentos justificados).
- Variações nas matrizes curriculares entre anos letivos exigiam versionamento completo do catálogo de cursos.

**O que foi decidido**

- Criar tabela de alunos ativos com contagem conservadora de atraso. Registrado no [ADR 0019](../adr/0019-ativos-hoje.md) e [ADR 0020](../adr/0020-lista-de-ativos-com-minimizacao.md).
- Inicialmente decidiu-se fixar o catálogo de cursos na versão de 2022 ([ADR 0016](../adr/0016-catalogo-cursos-fixo-2022.md)), mas a decisão foi revista para manter todas as versões publicadas, valendo a mais recente ([ADR 0021](../adr/0021-catalogo-todas-as-versoes.md)).
- Excluir cursos-tronco (ABI) das visões individuais por curso. Registrado no [ADR 0022](../adr/0022-cursos-tronco.md).
- Configurar pipeline mensal automatizado no GitHub Actions commitando diretamente na `main`. Registrado no [ADR 0018](../adr/0018-atualizacao-mensal-commit-na-main.md).

**Pendências para a Semana seguinte**

- [x] Criar pipeline ELT com SQL puro sem passar por Pandas.
- [x] Elaborar prova formal da normalização para o dossiê da disciplina.

---

## Semana 07 — Pipeline Direto no Banco, Silver 3NF e Star Schema

**O que foi medido**

- Volume do modelo relacional Silver em 3NF: 152.680 registros em `silver.movimentacoes_vinculos`, 158 cursos em `silver.cursos` e 112 matrizes curriculares ativas em `silver.estruturas_curriculares`.
- Tempo de execução da carga com SQL puro (`povoar_silver_3nf.py` + `povoar_dimensional.py`): 46 segundos para o pipeline completo, sem gravação de arquivos intermediários em disco.
- Eliminação de CSVs: remoção de 4 arquivos CSV intermediários que antes transitavam entre scripts.
- Cobertura de casamento de vínculos com matrizes curriculares: 100% dos 152.680 vínculos associados a uma estrutura canônica, com a harmonização do [ADR 0003](../adr/0003-harmonizacao-canonica-cursos.md). Sem ela, o join direto perderia cerca de 15% dos discentes (ACHADO-07 do [relatório de qualidade](../relatorio_qualidade.md)).

**O que surpreendeu**

- As restrições `CHECK` da Silver 3NF recusaram dado real da fonte na primeira carga:
  - semestre de ingresso 0 (verão), quando o `CHECK` só aceitava 1 e 2;
  - estruturas curriculares com carga horária e créditos mínimos iguais a zero, quando o `CHECK` exigia valor positivo;
  - turnos fora do domínio canônico (`MATUTINO E VESPERTINO`, por exemplo).
- O leitor de CSV pulava linhas malformadas (`on_bad_lines`) sem deixar registro de quantas foram puladas.

**O que foi decidido**

- Gravar todas as camadas direto no PostgreSQL, sem os CSVs intermediários (migração `0016_pipeline_grava_no_banco.sql`), seguindo o contrato de carga do [ADR 0009](../adr/0009-postgres-migracoes-contrato.md).
- Ajustar os `CHECK` da migração 0011 ao domínio real da fonte: semestre de verão aceito, mínimos maiores ou iguais a zero e turno normalizado na carga de `silver.cursos` para `DIURNO`, `NOTURNO`, `INTEGRAL` ou `DIURNO E NOTURNO`.
- Registrar em `bronze.ingestoes.linhas_descartadas` (migração `0017_ingestoes_linhas_descartadas.sql`) quantas linhas malformadas cada leitura descartou.

**Pendências para a Semana seguinte**

- [x] Implementar atualização concorrente da view materializada do painel analítico.
- [x] Otimizar ingestão da base externa do Censo da Educação Superior (INEP).
- [x] Desenhar a camada analítica em formato aberto (Parquet / Delta Lake).

---

## Semana 08 — Camada Analítica em Delta Lake e Ingestão em Chunks

**O que foi medido**

- Benchmark de serialização e compressão para os 152.680 vínculos (`silver.movimentacoes_vinculos`), medindo mediana de 15 consultas de agregação colunar no DuckDB:
  - Sem compressão: 3.319 KB | Escrita: 62 ms | Leitura: 17 ms
  - Snappy (padrão PyArrow): 2.222 KB | Escrita: 66 ms | Leitura: 22 ms
  - GZIP: 1.462 KB | Escrita: 3.527 ms | Leitura: 19 ms
  - ZSTD nível 3: 1.434 KB | Escrita: 173 ms | Leitura: 25 ms
- Particionamento por quinquênio de ingresso (`quinquenio_ingresso`): arquivos de 370 KB a 560 KB por partição (2010, 2015, 2020), contra fragmentação de arquivos de ~100 KB se particionado por ano individual.
- Ingestão do Censo INEP: o arquivo bruto tem 143 MB e cerca de 253 mil cursos, e o recorte comparável com a UnB (4.826 cursos de 63 instituições) tem menos de 1 MB. A leitura passou a ser em blocos de 50.000 linhas, com tabela de staging e a bronze trocada numa transação única. Só um bloco fica em memória por vez. O pico de memória não foi medido.

**O que surpreendeu**

- GZIP e ZSTD nível 3 empataram no tamanho final comprimido (~1,4 MB), mas o GZIP levou 3.527 ms na escrita — 20 vezes mais lento que o ZSTD (173 ms) para o mesmo arquivo.
- O Apache Iceberg em Python (`pyiceberg`) exigiria subir um catálogo de metadados dedicado (REST, SQL ou Glue) no `docker-compose.yml`, adicionando dependências de infraestrutura. O Delta Lake via `deltalake` (delta-rs) opera nativamente em Rust/Python sobre o sistema de arquivos local sem catálogo externo.

**O que foi decidido**

- Adotar **Delta Lake sobre Parquet com compressão ZSTD nível 3**, particionado exclusivamente por quinquênio de ingresso nos vínculos. Registrado no [ADR 0024](../adr/0024-lago-delta-parquet-zstd.md).
- Implementar procedure para provisionamento dinâmico de partições futuras no PostgreSQL (`silver.provisionar_particoes_movimentacoes`), automatizando a partição de vínculos da [ADR 0024](../adr/0024-lago-delta-parquet-zstd.md).
- Configurar retenção de 7 dias para o `VACUUM` do Delta Lake para viabilizar auditoria temporal (*time travel*), conforme definido no [ADR 0024](../adr/0024-lago-delta-parquet-zstd.md).

**Pendências para a Semana seguinte**

- [x] Subir infraestrutura de captura de mudanças via WAL (CDC com Debezium e Kafka).
- [x] Implementar consumidor com escrita idempotente no Delta Lake.
- [x] Formalizar e testar a semântica de entrega do transporte e do efeito no lago.

---

## Semana 09 — Captura de Mudanças (CDC), Debezium e Semântica de Entrega

**O que foi medido**

- Latência ponta a ponta do CDC (da transação no PostgreSQL até a visibilidade no Delta Lake): 0,25 s a 0,87 s (medido na branch de desenvolvimento do CDC `feat/cdc-debezium`, PR #24, via `src/cdc/demonstrar.py` para INSERT, UPDATE e DELETE de sentinela).
- Custo de infraestrutura da rota CDC: 1,9 GB de memória RAM alocada (Kafka KRaft 0,9 GB + Debezium Connect 1,0 GB), 378 MB em disco nos tópicos e slot de replicação retendo até 239 MB de WAL pós-recarga.
- Custo da rota em lote (opção nula): 0,9 s de exportação completa no final do pipeline, sem serviços adicionais no Compose.
- Teste de semântica de reprocessamento, na primeira versão da demonstração (10/10): releitura de 306.009 eventos dos tópicos desde o offset inicial; digest SHA-256 de todas as linhas do Delta Lake permaneceu inalterado (`8b379584a8f5`). A versão final da demonstração, que também exclui os sentinelas e relê tudo outra vez, está no README, com os números da última execução (766.403 eventos relidos). Os números mudam entre execuções porque o histórico dos tópicos cresce.

**O que surpreendeu**

- O Debezium ignora operações de `TRUNCATE` por padrão (`skipped.operations=default`). Quando a recarga mensal limpava a Silver 3NF com `TRUNCATE`, o evento não era emitido e o Delta Lake mantinha dados antigos como vivos. Foi obrigatório configurar `skipped.operations=none` e codificar o tratamento no consumidor.
- Confirmar o offset no Kafka antes da gravação no Delta Lake implementaria *at-most-once*: se o processo caísse entre a confirmação e a escrita, o lote seria perdido silenciosamente.

**O que foi decidido**

- Declarar a recarga periódica em lote como mecanismo principal de ingestão e o CDC como mecanismo opcional/sob demanda para atualizações transacionais fora do ciclo mensal. Registrado no [ADR 0025 (PR #26: docs/adr-mecanismo-ingestao)](https://github.com/Observatorio-UnB/observatorio-unb/pull/26).
- Semântica de entrega fixada como *at-least-once* no transporte (offset confirmado apenas após a gravação no Delta) e *exactly-once* no efeito via `MERGE` idempotente filtrado por LSN (`_commit_lsn`).
- Operações de exclusão convertidas em deleção lógica (`_deletado = true`) com carimbo de LSN para evitar que o reprocessamento de mensagens antigas ressuscite registros apagados.

**Pendências para a Semana seguinte**

- [x] Modelar empiricamente o atraso no registro de diplomas acadêmicos.
- [x] Implementar mecanismo de marca d'água e reprocessamento seletivo de partições alteradas.
- [x] Adicionar automação para evitar congelamento do banco Supabase por inatividade.

---

## Semana 10 — Dado Atrasado, Marca d'Água e Reprocessamento Granular

**O que foi medido**

- Atraso do registro do diploma em relação ao encerramento nominal do semestre de conclusão no SIGRA (25.485 registros de formados):
  - Mediana ($p50$): -13 dias (registro efetuado antes da virada do semestre letivo).
  - Percentil 90 ($p90$): 19 dias após o encerramento.
  - Percentil 95 ($p95$): 40 dias após o encerramento.
  - Percentil 99 ($p99$): 105 dias após o encerramento.
  - Acima de 4 meses: 0,8% do total de formados.
- Assimetria observada no SIGAA de 15/07/2024: 4.176 formaturas consolidadas no semestre 2023/1 e apenas 651 formaturas no semestre 2024/1 (semestre ainda aberto recebendo registros tardios).
- Reprocessamento granular no Delta Lake: `exportar_lago.py --janelas-alteradas` regrava unicamente o arquivo do quinquênio afetado em ~1,8 s, sem gerar novas versões de arquivo para as partições inalteradas.

**O que surpreendeu**

- Entre recargas idênticas da Silver 3NF precedidas de `ANALYZE`, o planejador de consultas do PostgreSQL alterava a ordem de execução da junção interna. Sem uma cláusula explícita de ordenação, os `id_vinculo` gerados por `IDENTITY` flutuavam, fazendo o Delta Lake interpretar todas as partições como alteradas. A adição de `ORDER BY dg.id` resolveu a não-determinação.
- No SIGAA, o semestre de saída é estimado pela própria data de registro (ADR 0015). Diplomas registrados com atraso caem num período recente e entram como `NO_PRAZO`; a condição de `ATRASADA` só ocorre em lançamentos retroativos ou correções do SIGRA.

**O que foi decidido**

- Fixar a marca d'água com tolerância de 4 meses a partir da data de publicação do arquivo de vínculos, cobrindo 99,2% das conclusões. Registrado no [ADR 0026](../adr/0026-dado-atrasado-marca-dagua.md).
- Criar a migração `0021_dado_atrasado.sql` com tabelas `silver.cargas_vinculos`, `silver.cargas_vinculos_retrato` (549 contagens agregadas por carga) e a view de classificação `silver.chegadas_por_carga` (`NO_PRAZO`, `ATRASADA`, `SEM_PERIODO`).
- Manter dados atrasados na base sem descarte, recalculando a camada Gold e sinalizando em log revisões em coortes já consolidadas.
- Adicionar o workflow `.github/workflows/supabase-keepalive.yml` executando `select 1` diário via `psql` às 12:00 UTC para contornar a pausa automática de 7 dias do plano gratuito.

**Pendências para a Semana seguinte**

- [x] Ajustar apontamentos de code review na esteira de CDC (PRs #24 e #25): portas do Compose restritas a `127.0.0.1` (db e painel, além de Kafka e Connect); o DELETE já espera com prazo (`TimeoutError` em `demonstrar.py`).
- [x] Consolidar a documentação final: tabela de aceite da E2 no README e testes unitários no CI (job `testes-unitarios`).
- [ ] Ensaiar a demonstração prática da E2 (`demonstrar.py` e `demonstrar_reprocessamento.py`) com Docker no ar, e criar a tag `e2` depois do merge.

---

## Semana 11 — Fechamento da E2

**O que foi medido**

- Semântica de entrega de ponta a ponta (`src/cdc/demonstrar_reprocessamento.py`): um lote de 100 mudanças gravado com queda antes de confirmar o offset, reentregue pelo Kafka, e duas releituras completas dos tópicos (766.353 e 766.403 mensagens). O lago ficou com 153.001 linhas e a mesma impressão digital (sha256 de todas as linhas) em cada fase.
- Exclusão sob reprocessamento: os 50 sentinelas excluídos do banco não ressuscitaram na releitura com os INSERTs antigos.

**O que surpreendeu**

- A impressão digital do lago inclui a hora da gravação (`_gravado_em`), então ela só é comparável dentro de uma execução da demonstração, e não entre execuções.

**O que foi decidido**

- Recarga periódica como mecanismo principal e CDC como opcional, com latência e custo medidos. Registrado no [ADR 0025](../adr/0025-mecanismo-de-ingestao-recarga-e-cdc.md).
- Testes unitários (`test_unit_*`) no CI, sem banco nem Kafka, e checagem do tamanho máximo dos arquivos versionados (`lint.yml`).
- Teste que confere o DER da gold contra o catálogo do banco (`tests/test_banco_der.py`).

**Pendências para a Semana seguinte**

- [x] Criar a tag `e2` (feita em 22/11/2026: ver a Semana 14).

---

## Semana 12 — Manutenção

**O que foi feito**

- Ajuste da tabela consultada pelo keep-alive do Supabase (`supabase-keepalive.yml`). Não houve outra mudança de código nesta semana.

**Pendências para a Semana seguinte**

- [x] Iniciar a E3: consulta otimizada, grão do fato, dimensão de variação lenta, transformação declarativa, testes de dados, orquestração e frescor.

---

## Semana 13 — Camada Analítica em dbt, Testada e Orquestrada (E3)

**O que foi medido**

- Consulta otimizada pelo plano (`EXPLAIN (ANALYZE, BUFFERS)`, em [`docs/explain/`](../explain/)): o detalhamento de um curso na Silver 3NF caiu de 1.566 para 14 buffers e de 35,6 ms para 0,42 ms com o índice `(id_estrutura, tipo_saida_grupo, ano_ingresso) INCLUDE (semestres_permanencia_valida)` (migração 0024).
- Grão do fato de retenção, sobre as coortes maduras (68.339 vínculos): o grão do curso tem 101 linhas e perde 0,0% dos vínculos para o k-anonimato; curso × coorte, 633 linhas e 0,1%; curso × coorte × desfecho × semestre de saída, 14.359 linhas e 28,1% ([ADR 0030](../adr/0030-modelagem-analitica-e-ferramentas.md)).
- Retry com o banco derrubado de propósito: a carga do star schema falhou duas vezes, esperou 10 s e 30 s, e passou na terceira tentativa quando o banco voltou. Com o banco fora de vez, falhou nas 4 tentativas e as etapas dependentes não rodaram ([evidências](../orquestracao/evidencias/)).
- Backfill: as 6 partições do lago (quinquênios de 2000 a 2025) regravadas numa execução, recuperando a janela de 2015 apagada (152.680 vínculos, sem duplicar).
- Frescor: a view do painel em 0,0 de 35 dias na carga de 11/2026.
- Busca híbrida: 20 consultas de referência, com recall@5 de ao menos 0,8 por tipo.

**O que surpreendeu**

- A chave do fato de retenção era `UNIQUE (sk_curso, sk_campus)`, mais larga que o grão. Ela aceitaria o mesmo curso em dois campi, e o painel mostraria o curso duas vezes (migração 0023).
- A reconciliação do fato do dbt com a gold acusou AUDIOVISUAL: 102/320 = 31,875% dava 31,88 com o `round(numeric)` do PostgreSQL e 31,87 na gold, que arredonda como o `numpy.round`. O dbt passou a usar a mesma macro de arredondamento.
- Na view do painel, com 94 linhas, o PostgreSQL prefere ler a view inteira a usar o índice único, que continua necessário para o `REFRESH CONCURRENTLY`.
- O `Heap Fetches: 0` do índice novo depende do mapa de visibilidade: logo depois de uma recarga, antes do autovacuum, o plano lê 202 buffers em vez de 14.

**O que foi decidido**

- Agregações da gold em SQL nativo no banco. Registrado no [ADR 0027](../adr/0027-agregacoes-gold-em-sql-nativo.md).
- `gold.dim_curso` como SCD tipo 2, com `vigente_de`, `vigente_ate` e `is_atual` (migração 0025). Registrado no [ADR 0028](../adr/0028-dim-curso-scd-tipo-2.md).
- Transformações em dbt, em staging, intermediate e marts, com testes de esquema, volume, unicidade, integridade, distribuição e domínio, e a prova por injeção de dado ruim. Registrado no [ADR 0029](../adr/0029-transformacoes-em-dbt.md).
- Estrela no grão do curso, dbt e Dagster, com a opção nula avaliada. Registrado no [ADR 0030](../adr/0030-modelagem-analitica-e-ferramentas.md).
- SLA de frescor de 35 dias para a view do painel ([`docs/frescor_sla.md`](../frescor_sla.md)).
- A Visão Executiva do painel abre com a pergunta da E1 e o ranking de `dbt_marts.painel_cursos_criticos`.

**Pendências para a Semana seguinte**

- [x] Levar o histórico da `dim_curso` também para o dbt.
- [x] Atualizar o ADR 0030, que ainda tratava a orquestração como trabalho futuro.

---

## Semana 14 — SCD no dbt e Revisão da Documentação

**O que foi medido**

- `dbt build`: 1 snapshot, 12 modelos e 65 testes de dados.
- `tests/test_dbt_scd2.py`: a reclassificação de MATEMATICA abre uma versão nova na `dim_curso` do dbt, a anterior fica fechada, o fato e o painel passam para a nova, e reexecutar sem mudança não abre versão.
- Painel publicado (export de 03/11/2026): o ranking da E1 vem de `dbt_marts.painel_cursos_criticos`, com 94 cursos.

**O que surpreendeu**

- A `dim_curso` do dbt sobrescrevia os atributos, enquanto a da gold já guardava histórico: o checklist da E3 só ficava atendido na camada SQL.
- O `--full-refresh` que o Dagster roda reconstrói os marts do zero. Um histórico guardado num modelo comum se perderia a cada execução.

**O que foi decidido**

- Histórico da `dim_curso` no dbt por snapshot (`snap_atributos_curso`, estratégia `check`), que o `--full-refresh` não apaga. A primeira versão vale desde 1962, como na gold. Registrado no [ADR 0028](../adr/0028-dim-curso-scd-tipo-2.md) e no [ADR 0029](../adr/0029-transformacoes-em-dbt.md).
- README, relatório geral e `docs/` revisados contra o código: tabela de aceite da E3, estrutura de pastas e números atuais.

**Pendências para a Semana seguinte**

- [x] Criar a tag `e3` (11/11/2026, no commit `020c993`).
- [x] Criar a tag `e2` (22/11/2026, no commit `1ac366c`, o mesmo da release `v1.0.0-r2`).
- [x] Regenerar `docs/dicionario_dados_banco.md` com a migração 0026 (coluna `texto_busca` da busca híbrida), a partir de uma carga do zero num banco limpo.

## Semana 15 — Painel modularizado e consistência de números

**O que foi medido**

- Três rodadas de auditoria do painel, sem contexto prévio, mais uma auditoria geral do projeto (#69, aberto em 18/11). O IRC indexado na busca divergia do painel (85,7 contra 85,2) até o índice ser reconstruído com a carga atual.
- Faixas de tempo dos formados exclusivas na gold (migração 0028) e retenção por coorte de ingresso (migração 0027, `gold.retencao_cursos_coorte`).

**O que surpreendeu**

- O mesmo número aparecia diferente em lugares diferentes: na busca e no painel, e nas faixas de tempo, que se sobrepunham. Foi o primeiro sinal do problema que a camada semântica da E4 resolveu.

**O que foi decidido**

- O painel foi dividido em módulos (`src/dashboard/abas/`), e o CI passou a rodar o `ruff`. Um teste confere que o IRC indexado de cada curso é igual ao da gold. Integrado em 24/11.

**Pendências para a Semana seguinte**

- [x] Fechar a E4 (semana 16).

## Semana 16 — Disponibilização, governança e fechamento da E4

**O que foi medido**

- **Camada semântica** (#82): 12 métricas no registro versionado, com as fórmulas num lugar só (`transform/macros/metricas.sql`). O `dbt build` deu PASS=96.
  - Três divergências de métrica encontradas e corrigidas, cada uma com um teste que impede a volta:
    - média das taxas no lugar da razão das somas, até 2,88 p.p. ("DIURNO E NOTURNO");
    - KPIs da UnB num universo com o curso-tronco (68.339 contra 67.063 ingressantes);
    - uma segunda implementação em Python, com 0,01 de diferença.
- **ETL reverso** (#82): a fila de intervenção recebe 22 cursos, com 2 a 4 ms de sincronização. Reexecutar dá 0 mudanças. Com o destino fora do ar, faz 4 tentativas e sai com código 2.
- **Linhagem** (#83): 102 arestas e 9 consumidores, com 6 trilhas de coluna do painel ao arquivo do portal, e o CI falha se a linhagem quebrar.
- **Controle de acesso** (#84): RLS por campus e `id_discente` fora do grant de colunas. A política custava 7,9 ms contra 0,8 ms do filtro à mão; com `= ANY(ARRAY(...))` passou a custar 0,4 a 0,6 ms.
- **LGPD** (`docs/analise_lgpd.md`): dos 12.497 planos de PIBIC ligáveis aos vínculos por curso e ano, 120 (1,0%) ficam com menos de 5 candidatos ao juntar a cota. Esse cruzamento só é possível na bronze e na silver, que só o dono do banco lê.
- **Disponibilização** (ADR 0033): ranking lido do banco em 0,23 ms; export do painel público com 1.034 KB, gerado em 50 ms e lido em 4 ms.
- **E1 completada** (#85): caracterização da carga, declaração de histórico e ADR 0032. Suíte inteira: 311 testes.

**O que surpreendeu**

- O painel calculava a mesma métrica de três jeitos sem ninguém perceber. Só o teste "duas telas, mesmo número" mostrou.
- **Os PRs cancelavam os runs uns dos outros.** O `concurrency: group: pages` era um só para o repositório, e o último commit do #84 nunca tinha rodado o pipeline (#89). Quando o pipeline passou a rodar, o deploy do Pages falhou três vezes, porque o upload e o deploy estavam no mesmo job (#91).
- **O painel local lia o export em vez do banco**, e o painel do Docker abria sem dados: o `streamlit run` não põe a raiz do projeto no path (#82 e #85).
- **Dois PRs abertos ao mesmo tempo criaram migrações com o mesmo número** (0029, resolvido no #90 renomeando para 0032).

**O que foi decidido**

- Camada semântica feita à mão no dbt, painel público por arquivo e ETL reverso por push, com o CSV agendado como opção nula medida ([ADR 0033](../adr/0033-disponibilizacao-camada-semantica-e-etl-reverso.md)).
- Portfólio dos 5 ADRs: 0032, 0024, 0025, 0030 e 0033, cada um com o estado dos gatilhos ([docs/adr/README.md](../adr/README.md)).
- A tag `e1` foi criada no commit da Release 1 (`0e0da90`, de 29/09), uma semana depois do prazo, porque a E1 só ficou completa nele.

**Pendências para a Semana seguinte**

- [ ] Criar a tag `e4` depois do merge deste fechamento (#81).
- [ ] Defesa de 20 minutos para a banca (#80).
- [ ] Lacuna 1 de LGPD: retenção dos tópicos do CDC (`docs/analise_lgpd.md`, seção 4).
- [x] Lacuna 2 de LGPD: prazo de 2 anos para o nome do responsável na fila e nos episódios (migração 0034, 29/11/2026).

## Retrospectiva do ciclo de vida (E1 a E4)

O semestre percorreu o ciclo inteiro: o dado foi **gerado** numa fonte pública, **armazenado** num OLTP modelado, **ingerido** por dois caminhos, **transformado** numa camada testada e **disponibilizado** de volta para quem decide.

| Estágio | O que construímos | O que funcionou | O que não funcionou, ou chegou tarde |
|---|---|---|---|
| **Geração** (E1) | Vínculos do SIGRA e do SIGAA pelo portal dados.unb.br, com download pela API do CKAN | Carga reprodutível com um comando e sem passo manual, desde o início | A pergunta de gestão estava clara na semana 1, mas a caracterização da carga e o ADR da modelagem da origem só foram escritos na E4 (ADR 0032) |
| **Armazenamento** (E1 e E2) | Silver 3NF particionada no PostgreSQL; lago Delta com Parquet e ZSTD | As restrições no esquema barraram dado ruim na carga, e não na E3. A partição por quinquênio evitou arquivos pequenos | A tag `e1` só existe sobre o commit de 29/09: no prazo (22/09), o repositório não tinha migrações |
| **Ingestão** (E2) | Recarga mensal como caminho principal; CDC com Debezium como opcional; marca d'água para dado atrasado | A opção nula (a recarga) foi medida e venceu: 0,9 s contra 1,9 GB de RAM do Kafka | A tag `e2` só foi criada em 22/11. Os tópicos do CDC ficaram sem retenção (lacuna de LGPD da E4) |
| **Transformação** (E3) | dbt em três camadas, 65 testes de dados, Dagster com retry e backfill, SCD 2 | A reconciliação dbt × gold pegou divergências de arredondamento antes de chegarem ao painel | A SCD 2 do dbt só veio depois de a gold já ter histórico (semana 14) |
| **Disponibilização** (E4) | Camada semântica, fila de intervenção, linhagem, RLS e análise de LGPD | A pergunta da E1 virou trabalho: a coordenação vê o curso na fila e registra o plano, e o DEG vê quem está sem plano | O painel tinha três definições da mesma métrica até a E4. O CI cancelava runs sem ninguém notar |

**Gatilhos de ADR que dispararam no semestre** (auditoria do portfólio, `docs/adr/README.md`):

- **ADR 0001:** dois dispararam e geraram revisão: a migração de CSV para PostgreSQL e a orquestração em Dagster.
- **ADR 0024:** o não determinismo dos `id_vinculo` entre recargas disparou e foi corrigido na carga (`ORDER BY`).
- **ADR 0030:** a precisão das métricas no dbt disparou e gerou a macro de arredondamento e o snapshot SCD 2.
- **Nenhum gatilho disparou sem revisão.** O que mais se aproximou foi a premissa de "uma definição de métrica só", que já estava quebrada antes de virar ADR: só a E4 a escreveu (ADR 0033) e a protegeu com testes.

**O que faríamos diferente**

- **Escrever o ADR e a caracterização junto com a entrega, e não no fim.** Os documentos da E1 só ficaram completos na E4.
- **Ter o teste "duas telas, mesmo número" desde a E3.** Ele teria pegado as três divergências de métrica antes de o painel ser publicado.
- **Não deixar PRs paralelos sem integração por muito tempo.** Os conflitos de migração e de painel da semana 16 vieram de branches abertas ao mesmo tempo sobre uma `main` antiga.
- **Criar a tag no dia do prazo.** A `e1` e a `e2` foram criadas depois do prazo, sobre commits de antes, e é preciso explicar a escolha.
