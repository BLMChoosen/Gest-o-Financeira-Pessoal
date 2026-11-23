"""Módulo de geração de gráficos financeiros com Matplotlib e NumPy."""

from typing import List, Tuple

import numpy as np
from matplotlib.figure import Figure

from models import MetaFinanceira


class FinanceChartBuilder:
    """Constrói gráficos Matplotlib para exibição na interface Tkinter."""

    def __init__(self, bg_color: str = "#FFFFFF") -> None:
        self.bg_color = bg_color

    def build_expenses_pie_figure(
        self,
        expenses: List[Tuple[str, float, str]],
        figsize: Tuple[float, float] = (5.4, 4.0),
    ) -> Figure:
        """Gera gráfico de rosca das despesas agrupadas por categoria."""
        fig = Figure(figsize=figsize, dpi=100, facecolor=self.bg_color)
        ax = fig.add_subplot(111)
        ax.set_facecolor(self.bg_color)

        if not expenses:
            ax.text(
                0.5,
                0.5,
                "Sem despesas registradas\npara exibir no gráfico.",
                ha="center",
                va="center",
                fontsize=11,
                color="#64748B",
            )
            ax.axis("off")
            return fig

        labels = [item[0] for item in expenses]
        values = np.array([item[1] for item in expenses], dtype=float)
        colors = [item[2] for item in expenses]

        wedges, texts, autotexts = ax.pie(
            values,
            labels=labels,
            colors=colors,
            autopct="%1.1f%%",
            startangle=140,
            pctdistance=0.78,
            wedgeprops={"width": 0.45, "edgecolor": "white", "linewidth": 2},
            textprops={"fontsize": 9, "color": "#0F172A"},
        )
        for autotext in autotexts:
            autotext.set_color("white")
            autotext.set_fontweight("bold")
            autotext.set_fontsize(8)

        total = float(np.sum(values))
        ax.text(
            0,
            0,
            f"Total\nR$ {total:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            ha="center",
            va="center",
            fontsize=10,
            fontweight="bold",
            color="#0F172A",
        )
        ax.set_title("Despesas por Categoria", fontsize=12, fontweight="bold", color="#0F172A", pad=12)
        fig.tight_layout()
        return fig

    def build_monthly_cashflow_figure(
        self,
        cashflow: List[Tuple[str, float, float]],
        figsize: Tuple[float, float] = (6.2, 4.0),
    ) -> Figure:
        """Gera gráfico de barras comparando Receitas e Despesas por mês."""
        fig = Figure(figsize=figsize, dpi=100, facecolor=self.bg_color)
        ax = fig.add_subplot(111)
        ax.set_facecolor(self.bg_color)

        if not cashflow:
            ax.text(
                0.5,
                0.5,
                "Sem movimentações mensais\npara exibir no gráfico.",
                ha="center",
                va="center",
                fontsize=11,
                color="#64748B",
            )
            ax.axis("off")
            return fig

        meses = [item[0] for item in cashflow]
        receitas = np.array([item[1] for item in cashflow], dtype=float)
        despesas = np.array([item[2] for item in cashflow], dtype=float)
        saldo = receitas - despesas

        x = np.arange(len(meses))
        width = 0.35

        bars_rec = ax.bar(x - width / 2, receitas, width, label="Receitas", color="#16A34A", alpha=0.9)
        bars_desp = ax.bar(x + width / 2, despesas, width, label="Despesas", color="#DC2626", alpha=0.9)
        ax.plot(x, saldo, color="#2563EB", marker="o", linewidth=2, label="Saldo Líquido")

        for bar in list(bars_rec) + list(bars_desp):
            height = bar.get_height()
            if height > 0:
                ax.annotate(
                    f"R$ {height:,.0f}".replace(",", "."),
                    xy=(bar.get_x() + bar.get_width() / 2, height),
                    xytext=(0, 3),
                    textcoords="offset points",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    color="#334155",
                )

        ax.set_xticks(x)
        ax.set_xticklabels(meses, fontsize=9)
        ax.set_ylabel("Valor (R$)", fontsize=9, color="#334155")
        ax.set_title("Fluxo de Caixa Mensal (Receitas x Despesas)", fontsize=12, fontweight="bold", color="#0F172A", pad=12)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.legend(frameon=False, fontsize=8.5, loc="upper left")
        fig.tight_layout()
        return fig

    def build_goals_progress_figure(
        self,
        goals: List[MetaFinanceira],
        figsize: Tuple[float, float] = (6.0, 3.2),
    ) -> Figure:
        """Gera gráfico de barras horizontais com o progresso das metas."""
        fig = Figure(figsize=figsize, dpi=100, facecolor=self.bg_color)
        ax = fig.add_subplot(111)
        ax.set_facecolor(self.bg_color)

        if not goals:
            ax.text(
                0.5,
                0.5,
                "Nenhuma meta financeira cadastrada.",
                ha="center",
                va="center",
                fontsize=11,
                color="#64748B",
            )
            ax.axis("off")
            return fig

        titles = [g.titulo for g in goals]
        pcts = [g.percentual_concluido for g in goals]
        y = np.arange(len(titles))

        ax.barh(y, [100] * len(titles), color="#E2E8F0", height=0.5, label="Meta (100%)")
        bars = ax.barh(y, pcts, color="#2563EB", height=0.5, label="Alcançado (%)")

        for bar, pct in zip(bars, pcts):
            ax.text(
                min(pct + 2, 96),
                bar.get_y() + bar.get_height() / 2,
                f"{pct:.1f}%",
                va="center",
                ha="left" if pct < 90 else "right",
                fontsize=8.5,
                fontweight="bold",
                color="#0F172A" if pct < 90 else "white",
            )

        ax.set_yticks(y)
        ax.set_yticklabels(titles, fontsize=9)
        ax.set_xlim(0, 105)
        ax.set_xlabel("Progresso (%)", fontsize=9)
        ax.set_title("Progresso das Metas Financeiras", fontsize=11, fontweight="bold", color="#0F172A", pad=10)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        fig.tight_layout()
        return fig
