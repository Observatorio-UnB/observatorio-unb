-- ============================================================================
-- Migração 0034: Prazo para o nome do responsável na fila de intervenção (LGPD, lacuna 2)
--
-- O responsável que a coordenação registra na fila é o nome de um servidor. Ele serve para o DEG
-- saber com quem falar enquanto o curso está na fila e, por um tempo, depois que o episódio termina.
-- Guardado para sempre, passa da finalidade (LGPD, art. 6º, III, e arts. 15 e 16). A regra de
-- docs/analise_lgpd.md: 2 anos depois do fim do episódio, o nome vira a função, "coordenação do
-- curso". O resto do episódio (datas, status, plano de ação e métricas) fica.
--
-- A troca vale para os episódios encerrados e para a linha da fila do curso que saiu e não voltou,
-- que guarda o mesmo nome. O ETL reverso chama a função a cada sincronização, na mesma transação, e
-- registra em fila_intervencao_execucoes quantos nomes trocou.
--
-- Idempotente: o ETL reverso também a aplica num destino separado (--preparar-destino).
-- ============================================================================

ALTER TABLE operacional.fila_intervencao_execucoes
    ADD COLUMN IF NOT EXISTS responsaveis_substituidos integer NOT NULL DEFAULT 0;

COMMENT ON COLUMN operacional.fila_intervencao_execucoes.responsaveis_substituidos IS
  'Nomes de responsável trocados pela função nesta execução, por terem passado do prazo (migração 0034).';

CREATE OR REPLACE FUNCTION operacional.substituir_responsaveis_vencidos(
    prazo  interval DEFAULT interval '2 years',
    funcao text     DEFAULT 'coordenação do curso'
) RETURNS integer
LANGUAGE plpgsql
AS $$
DECLARE
    -- Os nomes não podem coincidir com colunas (na_fila é uma): o PL/pgSQL acusaria ambiguidade.
    limite                 date := (current_date - prazo)::date;
    trocados_na_fila       integer;
    trocados_nos_episodios integer;
BEGIN
    -- A linha da fila só guarda o nome do episódio encerrado enquanto o curso não volta: na volta, o
    -- ETL reverso já zera o responsável.
    UPDATE operacional.fila_intervencao
       SET responsavel = funcao
     WHERE NOT na_fila AND saiu_da_fila_em <= limite
       AND responsavel IS NOT NULL AND responsavel <> funcao;
    GET DIAGNOSTICS trocados_na_fila = ROW_COUNT;

    UPDATE operacional.fila_intervencao_episodios
       SET responsavel = funcao
     WHERE saiu_da_fila_em <= limite
       AND responsavel IS NOT NULL AND responsavel <> funcao;
    GET DIAGNOSTICS trocados_nos_episodios = ROW_COUNT;

    RETURN trocados_na_fila + trocados_nos_episodios;
END
$$;

COMMENT ON FUNCTION operacional.substituir_responsaveis_vencidos(interval, text) IS
  'Troca pela função o nome do responsável dos episódios encerrados há mais do prazo (2 anos), na fila '
  'e nos episódios; devolve quantos nomes trocou. Chamada pelo ETL reverso a cada sincronização.';

-- Só o ETL reverso (dono das tabelas) a chama.
REVOKE EXECUTE ON FUNCTION operacional.substituir_responsaveis_vencidos(interval, text) FROM PUBLIC;
