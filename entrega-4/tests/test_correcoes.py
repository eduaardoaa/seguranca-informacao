"""
Testes automatizados — Entrega 4: Auditoria e Correção de Vulnerabilidades
Execute: python3 -X utf8 entrega-4/tests/executar.py
"""

import os
import sqlite3
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
import vulnerabilidades as v


# ─── A03 — Injeção SQL ────────────────────────────────────────────────────────

class TestSQLInjection(unittest.TestCase):

    def setUp(self):
        self.con = sqlite3.connect(":memory:")
        v.criar_banco_demo(self.con)

    def tearDown(self):
        self.con.close()

    def test_consulta_legitima_vulneravel_retorna_usuario(self):
        """Busca legítima na versão vulnerável retorna o usuário correto."""
        res = v.buscar_usuario_vulneravel(self.con, "alice")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0][1], "alice")

    def test_injecao_vulneravel_extrai_todos_os_registros(self):
        """SQL Injection na versão vulnerável extrai todos os 3 registros."""
        res = v.buscar_usuario_vulneravel(self.con, "' OR '1'='1")
        self.assertEqual(len(res), 3, "A injeção deve retornar todos os registros")

    def test_injecao_segura_retorna_vazio(self):
        """SQL Injection na versão corrigida retorna lista vazia."""
        res = v.buscar_usuario_seguro(self.con, "' OR '1'='1")
        self.assertEqual(res, [], "Query parametrizada não deve ser vulnerável à injeção")

    def test_consulta_legitima_segura_retorna_usuario(self):
        """Busca legítima na versão corrigida ainda funciona corretamente."""
        res = v.buscar_usuario_seguro(self.con, "admin")
        self.assertEqual(len(res), 1)
        self.assertEqual(res[0][1], "admin")

    def test_injecao_drop_table_seguro(self):
        """DROP TABLE via injeção não afeta o banco na versão corrigida."""
        v.buscar_usuario_seguro(self.con, "'; DROP TABLE usuarios; --")
        res = v.buscar_usuario_seguro(self.con, "bob")
        self.assertEqual(len(res), 1, "Tabela deve continuar existindo")

    def test_banco_tem_exatamente_tres_registros(self):
        """O banco de demo tem exatamente 3 usuários fictícios."""
        total = self.con.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0]
        self.assertEqual(total, 3)


# ─── A02 — Segredo hardcoded ──────────────────────────────────────────────────

class TestSegredoHardcoded(unittest.TestCase):

    def setUp(self):
        os.environ.pop("APP_SECRET_KEY", None)

    def tearDown(self):
        os.environ.pop("APP_SECRET_KEY", None)

    def test_segredo_vulneravel_e_string_fixa(self):
        """O segredo vulnerável é uma constante previsível no código."""
        segredo = v.obter_segredo_vulneravel()
        self.assertEqual(segredo, v.SEGREDO_HARDCODED)

    def test_segredo_vulneravel_nao_muda_entre_chamadas(self):
        """O segredo vulnerável é sempre idêntico — sem aleatoriedade."""
        self.assertEqual(v.obter_segredo_vulneravel(), v.obter_segredo_vulneravel())

    def test_segredo_seguro_falha_sem_variavel(self):
        """Versão corrigida lança EnvironmentError se a variável não estiver definida."""
        with self.assertRaises(EnvironmentError):
            v.obter_segredo_seguro()

    def test_segredo_seguro_le_do_ambiente(self):
        """Versão corrigida lê o valor definido na variável de ambiente."""
        esperado = "V@l0r-S3gur0-do-Ambiente!"
        os.environ["APP_SECRET_KEY"] = esperado
        self.assertEqual(v.obter_segredo_seguro(), esperado)

    def test_segredo_seguro_ignora_string_vazia(self):
        """Variável definida mas vazia deve continuar gerando EnvironmentError."""
        os.environ["APP_SECRET_KEY"] = "   "
        with self.assertRaises(EnvironmentError):
            v.obter_segredo_seguro()


# ─── A01 — Path Traversal ─────────────────────────────────────────────────────

class TestPathTraversal(unittest.TestCase):

    def test_vulneravel_le_arquivo_publico(self):
        """Versão vulnerável consegue ler arquivo dentro da pasta pública."""
        conteudo = v.ler_arquivo_vulneravel("aviso.txt")
        self.assertIsInstance(conteudo, str)
        self.assertGreater(len(conteudo), 0)

    def test_vulneravel_permite_traversal(self):
        """Versão vulnerável lê arquivo privado via path traversal."""
        conteudo = v.ler_arquivo_vulneravel("../privado/credenciais.txt")
        self.assertIn("DB_HOST", conteudo, "Arquivo privado deve ser lido pela versão vulnerável")

    def test_seguro_le_arquivo_publico(self):
        """Versão corrigida consegue ler arquivo dentro da pasta pública."""
        conteudo = v.ler_arquivo_seguro("aviso.txt")
        self.assertIsInstance(conteudo, str)
        self.assertGreater(len(conteudo), 0)

    def test_seguro_bloqueia_traversal(self):
        """Versão corrigida lança PermissionError ao tentar path traversal."""
        with self.assertRaises(PermissionError):
            v.ler_arquivo_seguro("../privado/credenciais.txt")

    def test_seguro_bloqueia_path_absoluto(self):
        """Versão corrigida bloqueia path absoluto que sai da raiz."""
        with self.assertRaises(PermissionError):
            v.ler_arquivo_seguro("/etc/hosts")

    def test_seguro_bloqueia_duplo_ponto_codificado(self):
        """Versão corrigida bloqueia variações de path traversal."""
        with self.assertRaises(PermissionError):
            v.ler_arquivo_seguro("../../entrega-4/src/privado/credenciais.txt")

    def test_seguro_arquivo_inexistente_na_raiz_publica(self):
        """Versão corrigida lança FileNotFoundError para arquivo que não existe na raiz."""
        with self.assertRaises(FileNotFoundError):
            v.ler_arquivo_seguro("nao_existe.txt")


if __name__ == "__main__":
    unittest.main()
