"""Configurações globais da aplicação de Gestão Financeira Pessoal."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class DatabaseConfig:
    """Parâmetros de conexão com o banco de dados MySQL."""

    host: str = os.getenv("DB_HOST", "localhost")
    port: int = int(os.getenv("DB_PORT", "3306"))
    user: str = os.getenv("DB_USER", "root")
    password: str = os.getenv("DB_PASSWORD", "")
    database: str = os.getenv("DB_NAME", "gestao_financeira")


@dataclass(frozen=True)
class ThemeConfig:
    """Paleta de cores e tipografia da interface Tkinter."""

    bg_main: str = "#F4F6F9"
    bg_card: str = "#FFFFFF"
    bg_sidebar: str = "#1E293B"
    primary: str = "#2563EB"
    primary_hover: str = "#1D4ED8"
    success: str = "#16A34A"
    danger: str = "#DC2626"
    warning: str = "#D97706"
    text_dark: str = "#0F172A"
    text_muted: str = "#64748B"
    border: str = "#CBD5E1"
    font_family: str = "Segoe UI"


APP_TITLE = "Gestão Financeira Pessoal"
APP_VERSION = "1.0.0"
LOG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error.log")
