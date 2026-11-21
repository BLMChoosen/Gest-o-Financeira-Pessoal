"""Modelos de domínio (POO) para a aplicação de Gestão Financeira Pessoal."""

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class Usuario:
    """Representa um usuário autenticado no sistema."""

    id: Optional[int]
    nome: str
    username: str
    email: str


@dataclass
class Categoria:
    """Representa uma categoria de receita ou despesa."""

    id: Optional[int]
    usuario_id: int
    nome: str
    tipo: str  # "Receita" ou "Despesa"
    cor: str = "#2563EB"


@dataclass
class Transacao:
    """Representa uma movimentação financeira (receita ou despesa)."""

    id: Optional[int]
    usuario_id: int
    categoria_id: int
    tipo: str  # "Receita" ou "Despesa"
    descricao: str
    valor: float
    data_transacao: date
    categoria_nome: str = ""

    @property
    def valor_formatado(self) -> str:
        """Retorna o valor formatado em moeda brasileira."""
        sinal = "+" if self.tipo == "Receita" else "-"
        return f"{sinal} R$ {self.valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@dataclass
class MetaFinanceira:
    """Representa uma meta de economia/investimento do usuário."""

    id: Optional[int]
    usuario_id: int
    titulo: str
    valor_alvo: float
    valor_atual: float
    prazo: Optional[date] = None

    @property
    def percentual_concluido(self) -> float:
        """Calcula o percentual atingido da meta (limitado entre 0 e 100)."""
        if self.valor_alvo <= 0:
            return 0.0
        return min(100.0, max(0.0, (self.valor_atual / self.valor_alvo) * 100.0))
