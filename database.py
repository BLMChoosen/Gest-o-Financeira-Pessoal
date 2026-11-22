"""Camada de acesso a dados (MySQL) e operações CRUD."""

import hashlib
import os
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

import mysql.connector
from mysql.connector import Error as MySQLError

from config import DatabaseConfig
from logger import AppLogger
from models import Categoria, MetaFinanceira, Transacao, Usuario


class DatabaseError(Exception):
    """Exceção de alto nível para falhas de banco de dados."""


DEFAULT_CATEGORIES: List[Tuple[str, str, str]] = [
    ("Salário", "Receita", "#16A34A"),
    ("Freelance", "Receita", "#0D9488"),
    ("Investimentos", "Receita", "#2563EB"),
    ("Alimentação", "Despesa", "#DC2626"),
    ("Moradia", "Despesa", "#EA580C"),
    ("Transporte", "Despesa", "#D97706"),
    ("Lazer", "Despesa", "#7C3AED"),
    ("Saúde", "Despesa", "#DB2777"),
    ("Educação", "Despesa", "#0284C7"),
]


class DatabaseManager:
    """Gerencia a conexão com o MySQL e todas as operações CRUD."""

    def __init__(
        self,
        config: Optional[DatabaseConfig] = None,
        logger: Optional[AppLogger] = None,
    ) -> None:
        self.config = config or DatabaseConfig()
        self.logger = logger or AppLogger()
        self._conn: Optional[mysql.connector.MySQLConnection] = None

    @staticmethod
    def hash_password(password: str, salt: Optional[str] = None) -> str:
        """Gera hash PBKDF2-HMAC-SHA256 com salt no formato 'salt$hex'."""
        actual_salt = salt or os.urandom(16).hex()
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            actual_salt.encode("utf-8"),
            100_000,
        ).hex()
        return f"{actual_salt}${digest}"

    @classmethod
    def verify_password(cls, password: str, stored_hash: str) -> bool:
        """Valida uma senha em texto plano contra o hash armazenado."""
        if "$" not in stored_hash:
            return False
        salt, _ = stored_hash.split("$", 1)
        return cls.hash_password(password, salt) == stored_hash

    def connect(self, use_database: bool = True) -> mysql.connector.MySQLConnection:
        """Abre ou reutiliza uma conexão ativa com o servidor MySQL."""
        try:
            if self._conn is not None and self._conn.is_connected():
                return self._conn

            params: Dict[str, Any] = {
                "host": self.config.host,
                "port": self.config.port,
                "user": self.config.user,
                "password": self.config.password,
                "charset": "utf8mb4",
            }
            if use_database:
                params["database"] = self.config.database

            self._conn = mysql.connector.connect(**params)
            return self._conn
        except MySQLError as exc:
            self.logger.error("Falha ao conectar ao banco de dados MySQL.", exc)
            raise DatabaseError(f"Erro de conexão MySQL: {exc}") from exc

    def close(self) -> None:
        """Fecha a conexão com o MySQL, caso esteja aberta."""
        if self._conn is not None and self._conn.is_connected():
            self._conn.close()
            self._conn = None

    def initialize_database(self) -> None:
        """Cria o banco de dados e as tabelas necessárias caso ainda não existam."""
        try:
            conn = self.connect(use_database=False)
            cursor = conn.cursor()
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{self.config.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.execute(f"USE `{self.config.database}`")

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    nome VARCHAR(120) NOT NULL,
                    username VARCHAR(60) NOT NULL UNIQUE,
                    email VARCHAR(150) NOT NULL UNIQUE,
                    senha_hash VARCHAR(255) NOT NULL,
                    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ) ENGINE=InnoDB
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS categorias (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_id INT NOT NULL,
                    nome VARCHAR(80) NOT NULL,
                    tipo ENUM('Receita', 'Despesa') NOT NULL,
                    cor VARCHAR(20) NOT NULL DEFAULT '#2563EB',
                    CONSTRAINT fk_categoria_usuario
                        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                        ON DELETE CASCADE,
                    UNIQUE KEY uq_usuario_categoria (usuario_id, nome, tipo)
                ) ENGINE=InnoDB
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS transacoes (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_id INT NOT NULL,
                    categoria_id INT NOT NULL,
                    tipo ENUM('Receita', 'Despesa') NOT NULL,
                    descricao VARCHAR(200) NOT NULL,
                    valor DECIMAL(12, 2) NOT NULL,
                    data_transacao DATE NOT NULL,
                    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT fk_transacao_usuario
                        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                        ON DELETE CASCADE,
                    CONSTRAINT fk_transacao_categoria
                        FOREIGN KEY (categoria_id) REFERENCES categorias(id)
                        ON DELETE RESTRICT,
                    INDEX idx_transacao_usuario_data (usuario_id, data_transacao)
                ) ENGINE=InnoDB
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS metas (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    usuario_id INT NOT NULL,
                    titulo VARCHAR(120) NOT NULL,
                    valor_alvo DECIMAL(12, 2) NOT NULL,
                    valor_atual DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
                    prazo DATE NULL,
                    criado_em TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT fk_meta_usuario
                        FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                        ON DELETE CASCADE
                ) ENGINE=InnoDB
                """
            )

            conn.commit()
            cursor.close()
            self.logger.info("Schema MySQL verificado/inicializado com sucesso.")
        except MySQLError as exc:
            self.logger.error("Erro ao inicializar o schema do banco de dados.", exc)
            raise DatabaseError(f"Erro ao inicializar banco: {exc}") from exc

    # ------------------------------------------------------------------
    # CRUD de Usuários
    # ------------------------------------------------------------------

    def create_user(self, nome: str, username: str, email: str, password: str) -> Usuario:
        """Cadastra um novo usuário e cria suas categorias padrão."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            senha_hash = self.hash_password(password)
            cursor.execute(
                "INSERT INTO usuarios (nome, username, email, senha_hash) VALUES (%s, %s, %s, %s)",
                (nome.strip(), username.strip(), email.strip(), senha_hash),
            )
            user_id = cursor.lastrowid

            for cat_nome, cat_tipo, cat_cor in DEFAULT_CATEGORIES:
                cursor.execute(
                    "INSERT INTO categorias (usuario_id, nome, tipo, cor) VALUES (%s, %s, %s, %s)",
                    (user_id, cat_nome, cat_tipo, cat_cor),
                )

            conn.commit()
            cursor.close()
            self.logger.info(f"Usuário '{username}' cadastrado (ID={user_id}).")
            return Usuario(id=user_id, nome=nome.strip(), username=username.strip(), email=email.strip())
        except MySQLError as exc:
            self.logger.error(f"Erro ao cadastrar usuário '{username}'.", exc)
            raise DatabaseError(f"Não foi possível cadastrar o usuário: {exc}") from exc

    def authenticate_user(self, username: str, password: str) -> Optional[Usuario]:
        """Autentica um usuário pelo username e senha."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, nome, username, email, senha_hash FROM usuarios WHERE username = %s",
                (username.strip(),),
            )
            row = cursor.fetchone()
            cursor.close()

            if row and self.verify_password(password, row["senha_hash"]):
                self.logger.info(f"Login bem-sucedido para '{username}'.")
                return Usuario(
                    id=row["id"],
                    nome=row["nome"],
                    username=row["username"],
                    email=row["email"],
                )
            self.logger.warning(f"Tentativa de login inválida para '{username}'.")
            return None
        except MySQLError as exc:
            self.logger.error(f"Erro ao autenticar usuário '{username}'.", exc)
            raise DatabaseError(f"Erro durante autenticação: {exc}") from exc

    # ------------------------------------------------------------------
    # CRUD de Categorias
    # ------------------------------------------------------------------

    def create_category(self, categoria: Categoria) -> Categoria:
        """Cria uma nova categoria para o usuário."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO categorias (usuario_id, nome, tipo, cor) VALUES (%s, %s, %s, %s)",
                (categoria.usuario_id, categoria.nome.strip(), categoria.tipo, categoria.cor),
            )
            categoria.id = cursor.lastrowid
            conn.commit()
            cursor.close()
            return categoria
        except MySQLError as exc:
            self.logger.error(f"Erro ao criar categoria '{categoria.nome}'.", exc)
            raise DatabaseError(f"Erro ao criar categoria: {exc}") from exc

    def list_categories(self, usuario_id: int, tipo: Optional[str] = None) -> List[Categoria]:
        """Lista as categorias do usuário, opcionalmente filtradas por tipo."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            if tipo:
                cursor.execute(
                    "SELECT id, usuario_id, nome, tipo, cor FROM categorias "
                    "WHERE usuario_id = %s AND tipo = %s ORDER BY nome",
                    (usuario_id, tipo),
                )
            else:
                cursor.execute(
                    "SELECT id, usuario_id, nome, tipo, cor FROM categorias "
                    "WHERE usuario_id = %s ORDER BY tipo, nome",
                    (usuario_id,),
                )
            rows = cursor.fetchall()
            cursor.close()
            return [Categoria(**row) for row in rows]
        except MySQLError as exc:
            self.logger.error("Erro ao listar categorias.", exc)
            raise DatabaseError(f"Erro ao listar categorias: {exc}") from exc

    def update_category(self, categoria: Categoria) -> None:
        """Atualiza os dados de uma categoria existente."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE categorias SET nome = %s, tipo = %s, cor = %s "
                "WHERE id = %s AND usuario_id = %s",
                (categoria.nome.strip(), categoria.tipo, categoria.cor, categoria.id, categoria.usuario_id),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao atualizar categoria ID={categoria.id}.", exc)
            raise DatabaseError(f"Erro ao atualizar categoria: {exc}") from exc

    def delete_category(self, categoria_id: int, usuario_id: int) -> None:
        """Remove uma categoria caso não possua transações vinculadas."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM categorias WHERE id = %s AND usuario_id = %s",
                (categoria_id, usuario_id),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao excluir categoria ID={categoria_id}.", exc)
            raise DatabaseError(
                "Não é possível excluir a categoria (verifique se há transações vinculadas)."
            ) from exc

    # ------------------------------------------------------------------
    # CRUD de Transações
    # ------------------------------------------------------------------

    def create_transaction(self, transacao: Transacao) -> Transacao:
        """Insere uma nova transação financeira."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT INTO transacoes (usuario_id, categoria_id, tipo, descricao, valor, data_transacao)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    transacao.usuario_id,
                    transacao.categoria_id,
                    transacao.tipo,
                    transacao.descricao.strip(),
                    transacao.valor,
                    transacao.data_transacao,
                ),
            )
            transacao.id = cursor.lastrowid
            conn.commit()
            cursor.close()
            return transacao
        except MySQLError as exc:
            self.logger.error("Erro ao criar transação.", exc)
            raise DatabaseError(f"Erro ao registrar transação: {exc}") from exc

    def list_transactions(
        self,
        usuario_id: int,
        tipo: Optional[str] = None,
        categoria_id: Optional[int] = None,
        busca: Optional[str] = None,
    ) -> List[Transacao]:
        """Lista transações com filtros opcionais de tipo, categoria e texto."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            query = (
                "SELECT t.id, t.usuario_id, t.categoria_id, t.tipo, t.descricao, "
                "t.valor, t.data_transacao, c.nome AS categoria_nome "
                "FROM transacoes t "
                "INNER JOIN categorias c ON c.id = t.categoria_id "
                "WHERE t.usuario_id = %s"
            )
            params: List[Any] = [usuario_id]

            if tipo and tipo != "Todos":
                query += " AND t.tipo = %s"
                params.append(tipo)
            if categoria_id:
                query += " AND t.categoria_id = %s"
                params.append(categoria_id)
            if busca:
                query += " AND t.descricao LIKE %s"
                params.append(f"%{busca.strip()}%")

            query += " ORDER BY t.data_transacao DESC, t.id DESC"
            cursor.execute(query, tuple(params))
            rows = cursor.fetchall()
            cursor.close()

            result: List[Transacao] = []
            for row in rows:
                dt = row["data_transacao"]
                if isinstance(dt, str):
                    dt = date.fromisoformat(dt)
                result.append(
                    Transacao(
                        id=row["id"],
                        usuario_id=row["usuario_id"],
                        categoria_id=row["categoria_id"],
                        tipo=row["tipo"],
                        descricao=row["descricao"],
                        valor=float(row["valor"]),
                        data_transacao=dt,
                        categoria_nome=row["categoria_nome"],
                    )
                )
            return result
        except MySQLError as exc:
            self.logger.error("Erro ao listar transações.", exc)
            raise DatabaseError(f"Erro ao consultar transações: {exc}") from exc

    def update_transaction(self, transacao: Transacao) -> None:
        """Atualiza uma transação existente."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE transacoes
                SET categoria_id = %s, tipo = %s, descricao = %s, valor = %s, data_transacao = %s
                WHERE id = %s AND usuario_id = %s
                """,
                (
                    transacao.categoria_id,
                    transacao.tipo,
                    transacao.descricao.strip(),
                    transacao.valor,
                    transacao.data_transacao,
                    transacao.id,
                    transacao.usuario_id,
                ),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao atualizar transação ID={transacao.id}.", exc)
            raise DatabaseError(f"Erro ao atualizar transação: {exc}") from exc

    def delete_transaction(self, transacao_id: int, usuario_id: int) -> None:
        """Exclui uma transação pelo ID."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM transacoes WHERE id = %s AND usuario_id = %s",
                (transacao_id, usuario_id),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao excluir transação ID={transacao_id}.", exc)
            raise DatabaseError(f"Erro ao excluir transação: {exc}") from exc

    # ------------------------------------------------------------------
    # CRUD de Metas Financeiras
    # ------------------------------------------------------------------

    def create_goal(self, meta: MetaFinanceira) -> MetaFinanceira:
        """Cria uma nova meta financeira."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO metas (usuario_id, titulo, valor_alvo, valor_atual, prazo) "
                "VALUES (%s, %s, %s, %s, %s)",
                (meta.usuario_id, meta.titulo.strip(), meta.valor_alvo, meta.valor_atual, meta.prazo),
            )
            meta.id = cursor.lastrowid
            conn.commit()
            cursor.close()
            return meta
        except MySQLError as exc:
            self.logger.error("Erro ao criar meta financeira.", exc)
            raise DatabaseError(f"Erro ao criar meta: {exc}") from exc

    def list_goals(self, usuario_id: int) -> List[MetaFinanceira]:
        """Lista todas as metas financeiras do usuário."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                "SELECT id, usuario_id, titulo, valor_alvo, valor_atual, prazo "
                "FROM metas WHERE usuario_id = %s ORDER BY id DESC",
                (usuario_id,),
            )
            rows = cursor.fetchall()
            cursor.close()
            goals: List[MetaFinanceira] = []
            for row in rows:
                prazo = row["prazo"]
                if isinstance(prazo, str):
                    prazo = date.fromisoformat(prazo)
                goals.append(
                    MetaFinanceira(
                        id=row["id"],
                        usuario_id=row["usuario_id"],
                        titulo=row["titulo"],
                        valor_alvo=float(row["valor_alvo"]),
                        valor_atual=float(row["valor_atual"]),
                        prazo=prazo,
                    )
                )
            return goals
        except MySQLError as exc:
            self.logger.error("Erro ao listar metas financeiras.", exc)
            raise DatabaseError(f"Erro ao listar metas: {exc}") from exc

    def update_goal(self, meta: MetaFinanceira) -> None:
        """Atualiza uma meta financeira existente."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                """
                UPDATE metas
                SET titulo = %s, valor_alvo = %s, valor_atual = %s, prazo = %s
                WHERE id = %s AND usuario_id = %s
                """,
                (meta.titulo.strip(), meta.valor_alvo, meta.valor_atual, meta.prazo, meta.id, meta.usuario_id),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao atualizar meta ID={meta.id}.", exc)
            raise DatabaseError(f"Erro ao atualizar meta: {exc}") from exc

    def delete_goal(self, meta_id: int, usuario_id: int) -> None:
        """Remove uma meta financeira."""
        try:
            conn = self.connect()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM metas WHERE id = %s AND usuario_id = %s",
                (meta_id, usuario_id),
            )
            conn.commit()
            cursor.close()
        except MySQLError as exc:
            self.logger.error(f"Erro ao excluir meta ID={meta_id}.", exc)
            raise DatabaseError(f"Erro ao excluir meta: {exc}") from exc

    # ------------------------------------------------------------------
    # Consultas Agregadas para Dashboard e Gráficos
    # ------------------------------------------------------------------

    def get_financial_summary(self, usuario_id: int) -> Dict[str, float]:
        """Retorna total de receitas, despesas e saldo líquido do usuário."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    COALESCE(SUM(CASE WHEN tipo = 'Receita' THEN valor ELSE 0 END), 0) AS total_receitas,
                    COALESCE(SUM(CASE WHEN tipo = 'Despesa' THEN valor ELSE 0 END), 0) AS total_despesas
                FROM transacoes
                WHERE usuario_id = %s
                """,
                (usuario_id,),
            )
            row = cursor.fetchone() or {"total_receitas": 0, "total_despesas": 0}
            cursor.close()
            receitas = float(row["total_receitas"])
            despesas = float(row["total_despesas"])
            return {
                "receitas": receitas,
                "despesas": despesas,
                "saldo": receitas - despesas,
            }
        except MySQLError as exc:
            self.logger.error("Erro ao calcular resumo financeiro.", exc)
            raise DatabaseError(f"Erro ao calcular resumo: {exc}") from exc

    def get_expenses_by_category(self, usuario_id: int) -> List[Tuple[str, float, str]]:
        """Retorna lista de (categoria, total_gasto, cor) para despesas."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT c.nome, c.cor, SUM(t.valor) AS total
                FROM transacoes t
                INNER JOIN categorias c ON c.id = t.categoria_id
                WHERE t.usuario_id = %s AND t.tipo = 'Despesa'
                GROUP BY c.id, c.nome, c.cor
                ORDER BY total DESC
                """,
                (usuario_id,),
            )
            rows = cursor.fetchall()
            cursor.close()
            return [(row["nome"], float(row["total"]), row["cor"]) for row in rows]
        except MySQLError as exc:
            self.logger.error("Erro ao consultar despesas por categoria.", exc)
            raise DatabaseError(f"Erro ao consultar despesas por categoria: {exc}") from exc

    def get_monthly_cashflow(self, usuario_id: int) -> List[Tuple[str, float, float]]:
        """Retorna lista de (YYYY-MM, receitas, despesas) ordenada cronologicamente."""
        try:
            conn = self.connect()
            cursor = conn.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT
                    DATE_FORMAT(data_transacao, '%Y-%m') AS mes,
                    COALESCE(SUM(CASE WHEN tipo = 'Receita' THEN valor ELSE 0 END), 0) AS receitas,
                    COALESCE(SUM(CASE WHEN tipo = 'Despesa' THEN valor ELSE 0 END), 0) AS despesas
                FROM transacoes
                WHERE usuario_id = %s
                GROUP BY DATE_FORMAT(data_transacao, '%Y-%m')
                ORDER BY mes ASC
                """,
                (usuario_id,),
            )
            rows = cursor.fetchall()
            cursor.close()
            return [(row["mes"], float(row["receitas"]), float(row["despesas"])) for row in rows]
        except MySQLError as exc:
            self.logger.error("Erro ao consultar fluxo de caixa mensal.", exc)
            raise DatabaseError(f"Erro ao consultar fluxo mensal: {exc}") from exc
