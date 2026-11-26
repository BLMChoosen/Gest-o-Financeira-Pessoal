"""Testes unitários para modelos, logger, gráficos e segurança de senha."""

from datetime import date
from pathlib import Path

import pytest

from charts import FinanceChartBuilder
from database import DatabaseError, DatabaseManager
from logger import AppLogger
from models import MetaFinanceira, Transacao


def test_password_hashing_and_verification() -> None:
    hashed = DatabaseManager.hash_password("minha_senha_123")
    assert "$" in hashed
    assert DatabaseManager.verify_password("minha_senha_123", hashed) is True
    assert DatabaseManager.verify_password("senha_errada", hashed) is False


def test_transacao_valor_formatado() -> None:
    receita = Transacao(
        id=1,
        usuario_id=1,
        categoria_id=1,
        tipo="Receita",
        descricao="Salário",
        valor=5500.5,
        data_transacao=date(2026, 11, 5),
    )
    despesa = Transacao(
        id=2,
        usuario_id=1,
        categoria_id=2,
        tipo="Despesa",
        descricao="Aluguel",
        valor=1800.0,
        data_transacao=date(2026, 11, 10),
    )
    assert receita.valor_formatado == "+ R$ 5.500,50"
    assert despesa.valor_formatado == "- R$ 1.800,00"


def test_meta_percentual_concluido() -> None:
    meta = MetaFinanceira(
        id=1,
        usuario_id=1,
        titulo="Reserva",
        valor_alvo=10000.0,
        valor_atual=2500.0,
    )
    assert meta.percentual_concluido == pytest.approx(25.0)


def test_logger_writes_error_to_file(tmp_path: Path) -> None:
    log_path = tmp_path / "test_error.log"
    logger = AppLogger(log_file=str(log_path), name="TestLogger")
    try:
        raise ValueError("Erro simulado de teste")
    except ValueError as exc:
        logger.error("Falha capturada", exc)

    content = log_path.read_text(encoding="utf-8")
    assert "ERROR" in content
    assert "Falha capturada" in content
    assert "Erro simulado de teste" in content


def test_charts_builder_generates_figures() -> None:
    builder = FinanceChartBuilder()
    fig_pie = builder.build_expenses_pie_figure([("Moradia", 1800.0, "#EA580C"), ("Alimentação", 900.0, "#DC2626")])
    fig_bar = builder.build_monthly_cashflow_figure([("2026-10", 6900.0, 2220.0), ("2026-11", 5500.0, 3310.0)])
    fig_goals = builder.build_goals_progress_figure(
        [MetaFinanceira(id=1, usuario_id=1, titulo="Reserva", valor_alvo=10000.0, valor_atual=6000.0)]
    )
    assert len(fig_pie.axes) == 1
    assert len(fig_bar.axes) == 1
    assert len(fig_goals.axes) == 1


def test_database_manager_logs_connection_error(tmp_path: Path) -> None:
    from config import DatabaseConfig

    log_path = tmp_path / "db_error.log"
    logger = AppLogger(log_file=str(log_path), name="TestDBLogger")
    bad_cfg = DatabaseConfig(host="127.0.0.1", port=33999, user="invalid", password="bad", database="none")
    db = DatabaseManager(config=bad_cfg, logger=logger)

    with pytest.raises(DatabaseError):
        db.connect()

    content = log_path.read_text(encoding="utf-8")
    assert "Falha ao conectar ao banco de dados MySQL" in content
