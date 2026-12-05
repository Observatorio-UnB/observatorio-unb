"""
ETL reverso para a fila de intervenção e definição única das métricas (precisam de PostgreSQL).

  - TestSincronizacao: o comportamento da sincronização sobre cursos montados no teste, numa
    transação desfeita no fim: idempotência, andamento da coordenação preservado, saída e volta à
    fila, ciclo antigo recusado, o privilégio por coluna do papel coordenacao_academica e o prazo de
    2 anos para o nome do responsável (LGPD, migração 0034).
  - TestMesmoNumero: a fila, o painel e a camada semântica dão o mesmo número para o mesmo curso.
    Pulado se as camadas do dbt não foram construídas.

Pulados se o banco não estiver no ar.

Uso:
    python3 -m unittest tests/test_banco_etl_reverso.py
"""

import sys
import unittest
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg import Rollback
from psycopg.rows import dict_row

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))
from src.db.conexao import conectar  # noqa: E402
from src.db.migrar import aplicar_migracoes  # noqa: E402
from src.etl_reverso.coordenacao import ler_fila, registrar_andamento  # noqa: E402
from src.etl_reverso.fila_intervencao import MIGRACOES_DESTINO, OrigemInvalida, ler_origem, sincronizar  # noqa: E402

CICLO = datetime(2026, 11, 1, 6, 0, tzinfo=timezone.utc)
VERSAO = "indice_retencao_critica@1.0.0;taxa_evasao_pct@1.0.0"


def curso(nome, irc, evasao=50.0, posicao=1):
    return {"nome_curso": nome, "campus": "DARCY RIBEIRO", "area_conhecimento": "X", "posicao": posicao,
            "classificacao_retencao": "RETENÇÃO CRÍTICA", "indice_retencao_critica": Decimal(str(irc)),
            "taxa_evasao_pct": Decimal(str(evasao)), "atraso_medio_semestres": Decimal("2.5"),
            "formados_tempo_ideal_pct": Decimal("20"), "total_ingressantes": 300}


def _conectar() -> psycopg.Connection:
    try:
        conn = conectar(autocommit=True, connect_timeout=3)
    except psycopg.OperationalError as erro:
        raise unittest.SkipTest(f"Banco indisponível ({erro}). Suba com: docker compose up -d db")
    aplicar_migracoes()
    return conn


class TestSincronizacao(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.conn = _conectar()

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def setUp(self):
        # Cada teste numa transação desfeita no fim, sobre uma fila vazia.
        self.transacao = self.conn.transaction()
        self.transacao.__enter__()
        self.conn.execute("DELETE FROM operacional.fila_intervencao")
        self.conn.execute("DELETE FROM operacional.fila_intervencao_execucoes")
        self.conn.execute("DELETE FROM operacional.fila_intervencao_episodios")

    def tearDown(self):
        self.transacao.__exit__(Rollback, Rollback(), None)

    def fila(self):
        with self.conn.cursor(row_factory=dict_row) as cur:
            return {r["nome_curso"]: r for r in cur.execute(
                "SELECT * FROM operacional.fila_intervencao ORDER BY nome_curso").fetchall()}

    def test_01_primeira_carga_e_reexecucao_sem_efeito(self):
        r1 = sincronizar(self.conn, [curso("A", 90), curso("B", 80, posicao=2)], VERSAO, CICLO)
        antes = self.fila()
        r2 = sincronizar(self.conn, [curso("A", 90), curso("B", 80, posicao=2)], VERSAO, CICLO)
        self.assertEqual((r1.inseridos, r1.atualizados, r1.sairam_da_fila), (2, 0, 0))
        self.assertEqual((r2.inseridos, r2.atualizados, r2.sairam_da_fila), (0, 0, 0))
        self.assertEqual(self.fila(), antes, "reexecutar o mesmo ciclo não pode mudar nenhuma linha")

    def test_02_andamento_da_coordenacao_sobrevive_a_novo_ciclo(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        self.conn.execute("""UPDATE operacional.fila_intervencao
                             SET status = 'PLANO_EM_EXECUCAO', responsavel = 'coord.a', plano_de_acao = 'tutoria'
                             WHERE nome_curso = 'A'""")
        r = sincronizar(self.conn, [curso("A", 95, evasao=55.0)], VERSAO, CICLO + timedelta(days=30))
        linha = self.fila()["A"]
        self.assertEqual(r.atualizados, 1)
        self.assertEqual(linha["indice_retencao_critica"], Decimal("95"))
        self.assertEqual((linha["status"], linha["responsavel"], linha["plano_de_acao"]),
                         ("PLANO_EM_EXECUCAO", "coord.a", "tutoria"))

    def test_03_curso_que_sai_fica_com_a_data_e_volta_com_entrada_nova(self):
        sincronizar(self.conn, [curso("A", 90), curso("B", 80)], VERSAO, CICLO)
        r = sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=30))
        b = self.fila()["B"]
        self.assertEqual(r.sairam_da_fila, 1)
        self.assertFalse(b["na_fila"])
        self.assertIsNotNone(b["saiu_da_fila_em"])
        sincronizar(self.conn, [curso("A", 90), curso("B", 85)], VERSAO, CICLO + timedelta(days=60))
        b = self.fila()["B"]
        self.assertTrue(b["na_fila"])
        self.assertIsNone(b["saiu_da_fila_em"])

    def test_06_volta_a_fila_e_episodio_novo_e_o_anterior_fica_guardado(self):
        """Revisão do #82: o curso que volta não pode carregar o andamento do episódio anterior."""
        sincronizar(self.conn, [curso("B", 80)], VERSAO, CICLO)
        self.conn.execute("""UPDATE operacional.fila_intervencao
                             SET status = 'CONCLUIDO', responsavel = 'coord.b', plano_de_acao = 'tutoria',
                                 atualizado_pela_coordenacao_em = now()
                             WHERE nome_curso = 'B'""")
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=30))       # B sai
        sincronizar(self.conn, [curso("A", 90), curso("B", 88)], VERSAO, CICLO + timedelta(days=60))  # B volta

        b = self.fila()["B"]
        self.assertTrue(b["na_fila"])
        self.assertEqual((b["status"], b["responsavel"], b["plano_de_acao"], b["atualizado_pela_coordenacao_em"]),
                         ("NOVO", None, None, None))
        self.assertEqual(b["indice_retencao_critica"], Decimal("88"))
        with self.conn.cursor(row_factory=dict_row) as cur:
            episodios = cur.execute("""SELECT nome_curso, status_final, responsavel, plano_de_acao,
                                              indice_retencao_critica, saiu_da_fila_em
                                       FROM operacional.fila_intervencao_episodios""").fetchall()
        self.assertEqual(len(episodios), 1)
        self.assertEqual((episodios[0]["nome_curso"], episodios[0]["status_final"], episodios[0]["responsavel"],
                          episodios[0]["plano_de_acao"], episodios[0]["indice_retencao_critica"]),
                         ("B", "CONCLUIDO", "coord.b", "tutoria", Decimal("80")))
        self.assertIsNotNone(episodios[0]["saiu_da_fila_em"])

    def test_07_reexecutar_a_saida_nao_duplica_o_episodio(self):
        sincronizar(self.conn, [curso("A", 90), curso("B", 80)], VERSAO, CICLO)
        for dias in (30, 30, 60):
            sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=dias))
        n = self.conn.execute("SELECT count(*) FROM operacional.fila_intervencao_episodios").fetchone()[0]
        self.assertEqual(n, 1)

    def test_04_ciclo_mais_antigo_que_o_destino_e_recusado(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        with self.assertRaises(OrigemInvalida):
            sincronizar(self.conn, [curso("B", 80)], VERSAO, CICLO - timedelta(days=30))
        self.assertEqual(list(self.fila()), ["A"])

    def test_05_coordenacao_so_grava_o_andamento(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        self.conn.execute("SET LOCAL ROLE coordenacao_academica")
        self.conn.execute("UPDATE operacional.fila_intervencao SET status = 'EM_ANALISE' WHERE nome_curso = 'A'")
        with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.conn.transaction():
            self.conn.execute("UPDATE operacional.fila_intervencao SET taxa_evasao_pct = 0 WHERE nome_curso = 'A'")
        with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.conn.transaction():
            self.conn.execute("DELETE FROM operacional.fila_intervencao")
        self.conn.execute("RESET ROLE")
        self.assertEqual(self.fila()["A"]["status"], "EM_ANALISE")

    def test_08_nome_do_responsavel_vira_a_funcao_2_anos_depois_do_episodio(self):
        """Lacuna 2 de docs/analise_lgpd.md: o nome do servidor não fica guardado para sempre."""
        sincronizar(self.conn, [curso("A", 90), curso("B", 80), curso("C", 70)], VERSAO, CICLO)
        self.conn.execute("""UPDATE operacional.fila_intervencao
                             SET status = 'CONCLUIDO', responsavel = 'coord.' || lower(nome_curso),
                                 plano_de_acao = 'tutoria'""")
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=30))       # B e C saem
        # B saiu da fila há exatamente 2 anos; C, há 2 anos menos um dia.
        for nome, dias_a_menos in (("B", 0), ("C", 1)):
            for tabela in ("fila_intervencao", "fila_intervencao_episodios"):
                self.conn.execute(f"""UPDATE operacional.{tabela}
                                      SET saiu_da_fila_em = (current_date - interval '2 years')::date + %s
                                      WHERE nome_curso = %s""", (dias_a_menos, nome))

        r = sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=60))
        self.assertEqual(r.responsaveis_substituidos, 2, "a linha da fila e o episódio de B")
        fila = self.fila()
        self.assertEqual({nome: fila[nome]["responsavel"] for nome in "ABC"},
                         {"A": "coord.a", "B": "coordenação do curso", "C": "coord.c"})
        with self.conn.cursor(row_factory=dict_row) as cur:
            episodios = {e["nome_curso"]: e for e in cur.execute(
                "SELECT * FROM operacional.fila_intervencao_episodios").fetchall()}
        self.assertEqual((episodios["B"]["responsavel"], episodios["B"]["status_final"], episodios["B"]["plano_de_acao"]),
                         ("coordenação do curso", "CONCLUIDO", "tutoria"))
        self.assertEqual(episodios["C"]["responsavel"], "coord.c")
        self.assertEqual(self.conn.execute("""SELECT responsaveis_substituidos FROM operacional.fila_intervencao_execucoes
                                              ORDER BY id DESC LIMIT 1""").fetchone()[0], 2)

        r = sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO + timedelta(days=90))
        self.assertEqual(r.responsaveis_substituidos, 0, "o nome já trocado não conta de novo")

    def test_09_so_o_etl_reverso_troca_o_nome(self):
        self.conn.execute("SET LOCAL ROLE coordenacao_academica")
        with self.assertRaises(psycopg.errors.InsufficientPrivilege), self.conn.transaction():
            self.conn.execute("SELECT operacional.substituir_responsaveis_vencidos()")
        self.conn.execute("RESET ROLE")

    def test_10_destino_ja_preparado_recebe_a_migracao_nova(self):
        """--preparar-destino roda de novo as migrações da fila num destino separado: todas idempotentes."""
        self.assertIn("0034_fila_intervencao_prazo_do_responsavel.sql", [m.name for m in MIGRACOES_DESTINO])
        for migracao in MIGRACOES_DESTINO:
            self.conn.execute(migracao.read_text(encoding="utf-8"))
        self.assertEqual(sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO).responsaveis_substituidos, 0)


class TestCoordenacao(TestSincronizacao):
    """A aplicação da coordenação (src/etl_reverso/coordenacao.py, tela do painel) sobre a fila."""

    def test_01_registra_andamento_como_coordenacao(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        registrar_andamento(self.conn, "A", "PLANO_EM_EXECUCAO", "coord.a", "tutoria no 1º ano")
        linha = ler_fila(self.conn).set_index("nome_curso").loc["A"]
        self.assertEqual((linha["status"], linha["responsavel"], linha["plano_de_acao"]),
                         ("PLANO_EM_EXECUCAO", "coord.a", "tutoria no 1º ano"))
        self.assertIsNotNone(linha["atualizado_pela_coordenacao_em"])
        self.assertEqual(linha["indice_retencao_critica"], Decimal("90"))

    def test_02_recusa_status_invalido_e_curso_fora_da_fila(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        with self.assertRaises(ValueError):
            registrar_andamento(self.conn, "A", "RESOLVIDO", None, None)
        with self.assertRaises(LookupError):
            registrar_andamento(self.conn, "Z", "EM_ANALISE", None, None)

    def test_03_ciclo_seguinte_preserva_o_que_a_aplicacao_gravou(self):
        sincronizar(self.conn, [curso("A", 90)], VERSAO, CICLO)
        registrar_andamento(self.conn, "A", "EM_ANALISE", "coord.a", "")
        sincronizar(self.conn, [curso("A", 70)], VERSAO, CICLO + timedelta(days=30))
        linha = ler_fila(self.conn).set_index("nome_curso").loc["A"]
        self.assertEqual((linha["status"], linha["responsavel"]), ("EM_ANALISE", "coord.a"))
        self.assertEqual(linha["indice_retencao_critica"], Decimal("70"))


class TestMesmoBanco(unittest.TestCase):
    """Revisão do #82: quem grava a fila e quem a opera abrem o mesmo banco."""

    def test_01_etl_coordenacao_e_aba_usam_a_mesma_url(self):
        from unittest import mock

        from src.db import conexao
        from src.etl_reverso import coordenacao, fila_intervencao
        destino = "postgresql://u:s@destino-separado:5432/fila"
        with mock.patch.dict("os.environ", {"ETL_REVERSO_DATABASE_URL": destino}):
            self.assertEqual(conexao.url_fila_intervencao(), destino)
        for modulo in (coordenacao, fila_intervencao):
            with self.subTest(modulo=modulo.__name__):
                self.assertIn("url_fila_intervencao", vars(modulo))
        aba = (BASE_DIR / "src" / "dashboard" / "abas" / "fila_intervencao.py").read_text(encoding="utf-8")
        self.assertEqual(aba.count("conectar(url_fila_intervencao()"), 2)


class TestMesmoNumero(unittest.TestCase):
    """O teste da E4: duas telas não podem mostrar valores diferentes para a mesma métrica."""

    @classmethod
    def setUpClass(cls):
        cls.conn = _conectar()
        existe = cls.conn.execute("SELECT to_regclass('dbt_marts.metricas_por_recorte')").fetchone()[0]
        if existe is None:
            cls.conn.close()
            raise unittest.SkipTest("Camadas do dbt não construídas (bash scripts/dbt.sh build).")

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_01_fila_igual_ao_painel_curso_a_curso(self):
        with self.conn.transaction():
            cursos, versao, ciclo = ler_origem(self.conn)
            self.conn.execute("DELETE FROM operacional.fila_intervencao")
            self.conn.execute("DELETE FROM operacional.fila_intervencao_execucoes")
            sincronizar(self.conn, cursos, versao, ciclo)
            diferentes = self.conn.execute("""
                WITH p AS (SELECT * FROM dbt_marts.painel_cursos_criticos
                           WHERE classificacao_retencao = 'RETENÇÃO CRÍTICA' AND na_fila_de_intervencao),
                     f AS (SELECT * FROM operacional.fila_intervencao WHERE na_fila)
                SELECT coalesce(p.nome_curso, f.nome_curso)
                FROM p FULL JOIN f ON f.nome_curso = p.nome_curso
                WHERE p.nome_curso IS NULL OR f.nome_curso IS NULL
                   OR (p.indice_retencao_critica, p.taxa_evasao_pct, p.atraso_medio_semestres,
                       p.formados_tempo_ideal_pct, p.total_ingressantes, p.posicao)
                      IS DISTINCT FROM
                      (f.indice_retencao_critica, f.taxa_evasao_pct, f.atraso_medio_semestres,
                       f.formados_tempo_ideal_pct, f.total_ingressantes, f.posicao)
            """).fetchall()
            raise Rollback()
        self.assertEqual(diferentes, [])

    def test_03_abas_da_gold_e_ranking_dao_o_mesmo_numero(self):
        """Detalhe por Curso e Simulador leem gold.retencao_cursos_unb; o ranking e a fila, a camada
        semântica. Para o mesmo curso, as duas telas têm de mostrar os mesmos valores."""
        diferentes = self.conn.execute("""
            SELECT p.nome_curso
            FROM dbt_marts.painel_cursos_criticos p
            LEFT JOIN gold.retencao_cursos_unb g ON g.curso = p.nome_curso
            WHERE g.curso IS NULL
               OR (p.taxa_evasao_pct, p.taxa_formatura_pct, p.atraso_medio_semestres, p.formados_tempo_ideal_pct,
                   p.indice_retencao_critica, p.classificacao_retencao, p.total_ingressantes)
                  IS DISTINCT FROM
                  (g.taxa_evasao_pct, g.taxa_formatura_pct, g.desvio_medio_semestres, g.formados_tempo_ideal_pct,
                   g.indice_retencao_critica, g.classificacao_retencao, g.total_discentes_registrados)
        """).fetchall()
        self.assertEqual(diferentes, [])

    def test_02_painel_e_semantica_dao_a_mesma_evasao_da_unb(self):
        """A evasão da UnB pela camada semântica é a razão das somas do ranking do painel."""
        unb, painel = self.conn.execute("""
            SELECT (SELECT taxa_evasao_pct FROM dbt_marts.metricas_por_recorte WHERE recorte = 'UNB'),
                   round(sum(total_evadidos)::numeric / sum(total_ingressantes) * 100, 2)
            FROM dbt_marts.painel_cursos_criticos
        """).fetchone()
        self.assertEqual(round(float(unb), 2), float(painel))


if __name__ == "__main__":
    unittest.main()
