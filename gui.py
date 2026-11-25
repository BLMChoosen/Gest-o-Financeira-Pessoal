"""Interface gráfica Tkinter (POO) para Gestão Financeira Pessoal."""

import csv
import tkinter as tk
from datetime import date
from tkinter import filedialog, messagebox, ttk
from typing import Callable, List, Optional

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from charts import FinanceChartBuilder
from config import APP_TITLE, ThemeConfig
from database import DatabaseError, DatabaseManager
from logger import AppLogger
from models import Categoria, MetaFinanceira, Transacao, Usuario


def format_brl(value: float) -> str:
    """Formata um número decimal no padrão monetário brasileiro (R$ 1.234,56)."""
    sinal = "-" if value < 0 else ""
    abs_val = abs(value)
    return f"{sinal}R$ {abs_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def configure_styles(theme: ThemeConfig) -> None:
    """Configura estilos globais do ttk para aparência moderna e consistente."""
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    style.configure("TFrame", background=theme.bg_main)
    style.configure("Card.TFrame", background=theme.bg_card, relief="flat")
    style.configure(
        "Header.TLabel",
        background=theme.bg_sidebar,
        foreground="white",
        font=(theme.font_family, 13, "bold"),
    )
    style.configure(
        "Title.TLabel",
        background=theme.bg_main,
        foreground=theme.text_dark,
        font=(theme.font_family, 14, "bold"),
    )
    style.configure(
        "Muted.TLabel",
        background=theme.bg_card,
        foreground=theme.text_muted,
        font=(theme.font_family, 9),
    )
    style.configure(
        "Treeview",
        background="white",
        fieldbackground="white",
        foreground=theme.text_dark,
        rowheight=28,
        font=(theme.font_family, 9),
    )
    style.configure(
        "Treeview.Heading",
        background="#E2E8F0",
        foreground=theme.text_dark,
        font=(theme.font_family, 9, "bold"),
        relief="flat",
    )
    style.configure("TNotebook", background=theme.bg_main, tabmargins=[2, 5, 2, 0])
    style.configure(
        "TNotebook.Tab",
        font=(theme.font_family, 10, "bold"),
        padding=[14, 6],
    )


class RegisterDialog(tk.Toplevel):
    """Janela modal para cadastro de novo usuário."""

    def __init__(
        self,
        parent: tk.Misc,
        db: DatabaseManager,
        theme: ThemeConfig,
        on_registered: Optional[Callable[[str], None]] = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self.theme = theme
        self.on_registered = on_registered

        self.title("Criar Nova Conta")
        self.geometry("400x360")
        self.resizable(False, False)
        self.configure(bg=theme.bg_card)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        container = tk.Frame(self, bg=self.theme.bg_card, padx=24, pady=20)
        container.pack(fill="both", expand=True)

        tk.Label(
            container,
            text="Cadastro de Usuário",
            bg=self.theme.bg_card,
            fg=self.theme.text_dark,
            font=(self.theme.font_family, 14, "bold"),
        ).pack(anchor="w", pady=(0, 12))

        self.entries = {}
        fields = [
            ("Nome Completo", "nome", False),
            ("Usuário (login)", "username", False),
            ("E-mail", "email", False),
            ("Senha", "password", True),
        ]
        for label_text, key, is_secret in fields:
            tk.Label(
                container,
                text=label_text,
                bg=self.theme.bg_card,
                fg=self.theme.text_muted,
                font=(self.theme.font_family, 9, "bold"),
            ).pack(anchor="w", pady=(4, 2))
            entry = ttk.Entry(container, show="*" if is_secret else "")
            entry.pack(fill="x", ipady=3)
            self.entries[key] = entry

        btn_frame = tk.Frame(container, bg=self.theme.bg_card)
        btn_frame.pack(fill="x", pady=(18, 0))

        tk.Button(
            btn_frame,
            text="Cancelar",
            command=self.destroy,
            bg="#E2E8F0",
            fg=self.theme.text_dark,
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
        ).pack(side="right", padx=(8, 0))

        tk.Button(
            btn_frame,
            text="Cadastrar",
            command=self._submit,
            bg=self.theme.primary,
            fg="white",
            font=(self.theme.font_family, 9, "bold"),
            relief="flat",
            padx=16,
            pady=6,
            cursor="hand2",
        ).pack(side="right")

    def _submit(self) -> None:
        nome = self.entries["nome"].get().strip()
        username = self.entries["username"].get().strip()
        email = self.entries["email"].get().strip()
        password = self.entries["password"].get()

        if not all([nome, username, email, password]):
            messagebox.showwarning("Validação", "Preencha todos os campos.", parent=self)
            return
        if len(password) < 4:
            messagebox.showwarning("Validação", "A senha deve ter pelo menos 4 caracteres.", parent=self)
            return

        try:
            self.db.create_user(nome, username, email, password)
            messagebox.showinfo("Sucesso", "Usuário cadastrado com sucesso!", parent=self)
            if self.on_registered:
                self.on_registered(username)
            self.destroy()
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)


class TransactionDialog(tk.Toplevel):
    """Janela modal para criação e edição de transações financeiras."""

    def __init__(
        self,
        parent: tk.Misc,
        db: DatabaseManager,
        usuario: Usuario,
        theme: ThemeConfig,
        on_saved: Callable[[], None],
        transacao: Optional[Transacao] = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self.usuario = usuario
        self.theme = theme
        self.on_saved = on_saved
        self.transacao = transacao
        self._categories: List[Categoria] = []

        self.title("Editar Transação" if transacao else "Nova Transação")
        self.geometry("420x390")
        self.resizable(False, False)
        self.configure(bg=theme.bg_card)
        self.transient(parent)
        self.grab_set()

        self._build_ui()
        self._load_categories()

    def _build_ui(self) -> None:
        frame = tk.Frame(self, bg=self.theme.bg_card, padx=24, pady=18)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="Editar Transação" if self.transacao else "Registrar Transação",
            bg=self.theme.bg_card,
            fg=self.theme.text_dark,
            font=(self.theme.font_family, 13, "bold"),
        ).pack(anchor="w", pady=(0, 12))

        tk.Label(frame, text="Tipo", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.tipo_var = tk.StringVar(value=self.transacao.tipo if self.transacao else "Despesa")
        self.tipo_combo = ttk.Combobox(frame, textvariable=self.tipo_var, values=["Receita", "Despesa"], state="readonly")
        self.tipo_combo.pack(fill="x", pady=(2, 8))
        self.tipo_combo.bind("<<ComboboxSelected>>", lambda _e: self._load_categories())

        tk.Label(frame, text="Categoria", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.cat_var = tk.StringVar()
        self.cat_combo = ttk.Combobox(frame, textvariable=self.cat_var, state="readonly")
        self.cat_combo.pack(fill="x", pady=(2, 8))

        tk.Label(frame, text="Descrição", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.desc_entry = ttk.Entry(frame)
        self.desc_entry.pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(frame, text="Valor (R$)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.valor_entry = ttk.Entry(frame)
        self.valor_entry.pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(frame, text="Data (AAAA-MM-DD)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.data_entry = ttk.Entry(frame)
        self.data_entry.pack(fill="x", pady=(2, 8), ipady=2)

        if self.transacao:
            self.desc_entry.insert(0, self.transacao.descricao)
            self.valor_entry.insert(0, f"{self.transacao.valor:.2f}")
            self.data_entry.insert(0, self.transacao.data_transacao.isoformat())
        else:
            self.data_entry.insert(0, date.today().isoformat())

        btns = tk.Frame(frame, bg=self.theme.bg_card)
        btns.pack(fill="x", pady=(14, 0))
        tk.Button(btns, text="Cancelar", command=self.destroy, bg="#E2E8F0", fg=self.theme.text_dark, relief="flat", padx=14, pady=6).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="Salvar", command=self._save, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=16, pady=6).pack(side="right")

    def _load_categories(self) -> None:
        try:
            self._categories = self.db.list_categories(self.usuario.id or 0, tipo=self.tipo_var.get())
            names = [c.nome for c in self._categories]
            self.cat_combo["values"] = names
            if self.transacao and self.transacao.categoria_nome in names:
                self.cat_var.set(self.transacao.categoria_nome)
            elif names:
                self.cat_var.set(names[0])
            else:
                self.cat_var.set("")
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)

    def _save(self) -> None:
        cat_name = self.cat_var.get()
        cat = next((c for c in self._categories if c.nome == cat_name), None)
        descricao = self.desc_entry.get().strip()
        valor_raw = self.valor_entry.get().strip().replace(",", ".")
        data_raw = self.data_entry.get().strip()

        if not cat or not descricao or not valor_raw or not data_raw:
            messagebox.showwarning("Validação", "Preencha todos os campos.", parent=self)
            return

        try:
            valor = float(valor_raw)
            if valor <= 0:
                raise ValueError("Valor deve ser positivo.")
            dt = date.fromisoformat(data_raw)
        except ValueError:
            messagebox.showwarning("Validação", "Informe um valor numérico positivo e data válida (AAAA-MM-DD).", parent=self)
            return

        try:
            if self.transacao:
                self.transacao.categoria_id = cat.id or 0
                self.transacao.tipo = self.tipo_var.get()
                self.transacao.descricao = descricao
                self.transacao.valor = valor
                self.transacao.data_transacao = dt
                self.db.update_transaction(self.transacao)
            else:
                nova = Transacao(
                    id=None,
                    usuario_id=self.usuario.id or 0,
                    categoria_id=cat.id or 0,
                    tipo=self.tipo_var.get(),
                    descricao=descricao,
                    valor=valor,
                    data_transacao=dt,
                )
                self.db.create_transaction(nova)
            self.on_saved()
            self.destroy()
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)


class CategoryDialog(tk.Toplevel):
    """Janela modal para criação e edição de categorias."""

    def __init__(
        self,
        parent: tk.Misc,
        db: DatabaseManager,
        usuario: Usuario,
        theme: ThemeConfig,
        on_saved: Callable[[], None],
        categoria: Optional[Categoria] = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self.usuario = usuario
        self.theme = theme
        self.on_saved = on_saved
        self.categoria = categoria

        self.title("Editar Categoria" if categoria else "Nova Categoria")
        self.geometry("360x280")
        self.resizable(False, False)
        self.configure(bg=theme.bg_card)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        frame = tk.Frame(self, bg=self.theme.bg_card, padx=24, pady=18)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="Nome da Categoria", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.nome_entry = ttk.Entry(frame)
        self.nome_entry.pack(fill="x", pady=(2, 10), ipady=2)

        tk.Label(frame, text="Tipo", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.tipo_var = tk.StringVar(value=self.categoria.tipo if self.categoria else "Despesa")
        ttk.Combobox(frame, textvariable=self.tipo_var, values=["Receita", "Despesa"], state="readonly").pack(fill="x", pady=(2, 10))

        tk.Label(frame, text="Cor (Hex)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.cor_var = tk.StringVar(value=self.categoria.cor if self.categoria else "#2563EB")
        ttk.Combobox(
            frame,
            textvariable=self.cor_var,
            values=["#2563EB", "#16A34A", "#DC2626", "#EA580C", "#D97706", "#7C3AED", "#DB2777", "#0D9488"],
        ).pack(fill="x", pady=(2, 14))

        if self.categoria:
            self.nome_entry.insert(0, self.categoria.nome)

        btns = tk.Frame(frame, bg=self.theme.bg_card)
        btns.pack(fill="x")
        tk.Button(btns, text="Cancelar", command=self.destroy, bg="#E2E8F0", fg=self.theme.text_dark, relief="flat", padx=14, pady=6).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="Salvar", command=self._save, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=16, pady=6).pack(side="right")

    def _save(self) -> None:
        nome = self.nome_entry.get().strip()
        tipo = self.tipo_var.get()
        cor = self.cor_var.get().strip() or "#2563EB"

        if not nome:
            messagebox.showwarning("Validação", "Informe o nome da categoria.", parent=self)
            return

        try:
            if self.categoria:
                self.categoria.nome = nome
                self.categoria.tipo = tipo
                self.categoria.cor = cor
                self.db.update_category(self.categoria)
            else:
                self.db.create_category(
                    Categoria(id=None, usuario_id=self.usuario.id or 0, nome=nome, tipo=tipo, cor=cor)
                )
            self.on_saved()
            self.destroy()
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)


class GoalDialog(tk.Toplevel):
    """Janela modal para criação e edição de metas financeiras."""

    def __init__(
        self,
        parent: tk.Misc,
        db: DatabaseManager,
        usuario: Usuario,
        theme: ThemeConfig,
        on_saved: Callable[[], None],
        meta: Optional[MetaFinanceira] = None,
    ) -> None:
        super().__init__(parent)
        self.db = db
        self.usuario = usuario
        self.theme = theme
        self.on_saved = on_saved
        self.meta = meta

        self.title("Editar Meta" if meta else "Nova Meta Financeira")
        self.geometry("390x340")
        self.resizable(False, False)
        self.configure(bg=theme.bg_card)
        self.transient(parent)
        self.grab_set()

        self._build_ui()

    def _build_ui(self) -> None:
        frame = tk.Frame(self, bg=self.theme.bg_card, padx=24, pady=18)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="Título da Meta", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.titulo_entry = ttk.Entry(frame)
        self.titulo_entry.pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(frame, text="Valor Alvo (R$)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.alvo_entry = ttk.Entry(frame)
        self.alvo_entry.pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(frame, text="Valor Atual Acumulado (R$)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.atual_entry = ttk.Entry(frame)
        self.atual_entry.pack(fill="x", pady=(2, 8), ipady=2)

        tk.Label(frame, text="Prazo (AAAA-MM-DD, opcional)", bg=self.theme.bg_card, fg=self.theme.text_muted, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.prazo_entry = ttk.Entry(frame)
        self.prazo_entry.pack(fill="x", pady=(2, 14), ipady=2)

        if self.meta:
            self.titulo_entry.insert(0, self.meta.titulo)
            self.alvo_entry.insert(0, f"{self.meta.valor_alvo:.2f}")
            self.atual_entry.insert(0, f"{self.meta.valor_atual:.2f}")
            if self.meta.prazo:
                self.prazo_entry.insert(0, self.meta.prazo.isoformat())
        else:
            self.atual_entry.insert(0, "0.00")

        btns = tk.Frame(frame, bg=self.theme.bg_card)
        btns.pack(fill="x")
        tk.Button(btns, text="Cancelar", command=self.destroy, bg="#E2E8F0", fg=self.theme.text_dark, relief="flat", padx=14, pady=6).pack(side="right", padx=(8, 0))
        tk.Button(btns, text="Salvar", command=self._save, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=16, pady=6).pack(side="right")

    def _save(self) -> None:
        titulo = self.titulo_entry.get().strip()
        alvo_raw = self.alvo_entry.get().strip().replace(",", ".")
        atual_raw = self.atual_entry.get().strip().replace(",", ".")
        prazo_raw = self.prazo_entry.get().strip()

        if not titulo or not alvo_raw:
            messagebox.showwarning("Validação", "Informe o título e o valor alvo.", parent=self)
            return

        try:
            alvo = float(alvo_raw)
            atual = float(atual_raw or 0)
            if alvo <= 0 or atual < 0:
                raise ValueError("Valores inválidos")
            prazo = date.fromisoformat(prazo_raw) if prazo_raw else None
        except ValueError:
            messagebox.showwarning("Validação", "Verifique os valores numéricos e a data (AAAA-MM-DD).", parent=self)
            return

        try:
            if self.meta:
                self.meta.titulo = titulo
                self.meta.valor_alvo = alvo
                self.meta.valor_atual = atual
                self.meta.prazo = prazo
                self.db.update_goal(self.meta)
            else:
                self.db.create_goal(
                    MetaFinanceira(
                        id=None,
                        usuario_id=self.usuario.id or 0,
                        titulo=titulo,
                        valor_alvo=alvo,
                        valor_atual=atual,
                        prazo=prazo,
                    )
                )
            self.on_saved()
            self.destroy()
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)


class MainWindow(tk.Toplevel):
    """Janela principal do sistema com Dashboard, CRUDs e Gráficos Matplotlib."""

    def __init__(
        self,
        master: tk.Tk,
        db: DatabaseManager,
        usuario: Usuario,
        logger: AppLogger,
        theme: ThemeConfig,
        on_logout: Callable[[], None],
    ) -> None:
        super().__init__(master)
        self.db = db
        self.usuario = usuario
        self.logger = logger
        self.theme = theme
        self.on_logout = on_logout
        self.chart_builder = FinanceChartBuilder(bg_color=theme.bg_card)

        self._transactions_cache: List[Transacao] = []
        self._categories_cache: List[Categoria] = []
        self._goals_cache: List[MetaFinanceira] = []

        self.title(f"{APP_TITLE} — {usuario.nome}")
        self.geometry("1120x720")
        self.minsize(960, 620)
        self.configure(bg=theme.bg_main)
        self.protocol("WM_DELETE_WINDOW", self._on_close)

        self._build_header()
        self._build_summary_cards()
        self._build_notebook()
        self.refresh_all()

    def _on_close(self) -> None:
        self.db.close()
        self.master.destroy()

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=self.theme.bg_sidebar, height=58, padx=20)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text=f"  {APP_TITLE}",
            bg=self.theme.bg_sidebar,
            fg="white",
            font=(self.theme.font_family, 14, "bold"),
        ).pack(side="left", pady=12)

        right = tk.Frame(header, bg=self.theme.bg_sidebar)
        right.pack(side="right", pady=12)

        tk.Label(
            right,
            text=f"Usuário: {self.usuario.nome} (@{self.usuario.username})",
            bg=self.theme.bg_sidebar,
            fg="#CBD5E1",
            font=(self.theme.font_family, 9),
        ).pack(side="left", padx=(0, 14))

        tk.Button(
            right,
            text="Sair",
            command=self._handle_logout,
            bg="#334155",
            fg="white",
            relief="flat",
            padx=12,
            pady=4,
            cursor="hand2",
        ).pack(side="left")

    def _handle_logout(self) -> None:
        self.destroy()
        self.on_logout()

    def _build_summary_cards(self) -> None:
        cards_row = tk.Frame(self, bg=self.theme.bg_main, padx=20, pady=14)
        cards_row.pack(fill="x")

        self.lbl_saldo = self._create_kpi_card(cards_row, "Saldo Atual", "R$ 0,00", self.theme.primary)
        self.lbl_receitas = self._create_kpi_card(cards_row, "Total de Receitas", "R$ 0,00", self.theme.success)
        self.lbl_despesas = self._create_kpi_card(cards_row, "Total de Despesas", "R$ 0,00", self.theme.danger)

    def _create_kpi_card(self, parent: tk.Frame, title: str, initial: str, accent: str) -> tk.Label:
        card = tk.Frame(parent, bg=self.theme.bg_card, padx=18, pady=12, highlightbackground=self.theme.border, highlightthickness=1)
        card.pack(side="left", fill="x", expand=True, padx=6)

        tk.Label(
            card,
            text=title,
            bg=self.theme.bg_card,
            fg=self.theme.text_muted,
            font=(self.theme.font_family, 9, "bold"),
        ).pack(anchor="w")

        val_lbl = tk.Label(
            card,
            text=initial,
            bg=self.theme.bg_card,
            fg=accent,
            font=(self.theme.font_family, 18, "bold"),
        )
        val_lbl.pack(anchor="w", pady=(4, 0))
        return val_lbl

    def _build_notebook(self) -> None:
        wrapper = tk.Frame(self, bg=self.theme.bg_main, padx=20, pady=0)
        wrapper.pack(fill="both", expand=True, pady=(0, 16))

        self.notebook = ttk.Notebook(wrapper)
        self.notebook.pack(fill="both", expand=True)

        self.tab_transacoes = ttk.Frame(self.notebook)
        self.tab_graficos = ttk.Frame(self.notebook)
        self.tab_categorias = ttk.Frame(self.notebook)
        self.tab_metas = ttk.Frame(self.notebook)

        self.notebook.add(self.tab_transacoes, text="Transações")
        self.notebook.add(self.tab_graficos, text="Gráficos e Análises")
        self.notebook.add(self.tab_categorias, text="Categorias")
        self.notebook.add(self.tab_metas, text="Metas Financeiras")

        self._build_transactions_tab()
        self._build_charts_tab()
        self._build_categories_tab()
        self._build_goals_tab()

    # ------------------------------------------------------------------
    # Aba 1: Transações
    # ------------------------------------------------------------------

    def _build_transactions_tab(self) -> None:
        toolbar = tk.Frame(self.tab_transacoes, bg=self.theme.bg_main, pady=10)
        toolbar.pack(fill="x")

        tk.Label(toolbar, text="Tipo:", bg=self.theme.bg_main, fg=self.theme.text_dark).pack(side="left", padx=(0, 4))
        self.filter_tipo = ttk.Combobox(toolbar, values=["Todos", "Receita", "Despesa"], state="readonly", width=10)
        self.filter_tipo.set("Todos")
        self.filter_tipo.pack(side="left", padx=(0, 10))

        tk.Label(toolbar, text="Buscar:", bg=self.theme.bg_main, fg=self.theme.text_dark).pack(side="left", padx=(0, 4))
        self.filter_busca = ttk.Entry(toolbar, width=22)
        self.filter_busca.pack(side="left", padx=(0, 8))

        tk.Button(toolbar, text="Filtrar", command=self._refresh_transactions, bg="#E2E8F0", fg=self.theme.text_dark, relief="flat", padx=10, pady=4).pack(side="left", padx=(0, 6))
        tk.Button(toolbar, text="Limpar", command=self._clear_filters, bg="#E2E8F0", fg=self.theme.text_dark, relief="flat", padx=10, pady=4).pack(side="left")

        tk.Button(toolbar, text="Exportar CSV", command=self._export_csv, bg="#0F766E", fg="white", relief="flat", padx=10, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="Excluir", command=self._delete_transaction, bg=self.theme.danger, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="Editar", command=self._edit_transaction, bg=self.theme.warning, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="+ Nova Transação", command=self._new_transaction, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=12, pady=4).pack(side="right")

        cols = ("id", "data", "tipo", "categoria", "descricao", "valor")
        self.tree_trans = ttk.Treeview(self.tab_transacoes, columns=cols, show="headings")
        headers = [
            ("id", "ID", 55),
            ("data", "Data", 105),
            ("tipo", "Tipo", 90),
            ("categoria", "Categoria", 140),
            ("descricao", "Descrição", 360),
            ("valor", "Valor", 130),
        ]
        for col, text, width in headers:
            self.tree_trans.heading(col, text=text)
            self.tree_trans.column(col, width=width, anchor="center" if col in ("id", "data", "tipo") else "w")
        self.tree_trans.column("valor", anchor="e")

        self.tree_trans.tag_configure("Receita", foreground=self.theme.success)
        self.tree_trans.tag_configure("Despesa", foreground=self.theme.danger)

        scroll = ttk.Scrollbar(self.tab_transacoes, orient="vertical", command=self.tree_trans.yview)
        self.tree_trans.configure(yscrollcommand=scroll.set)
        self.tree_trans.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

    def _clear_filters(self) -> None:
        self.filter_tipo.set("Todos")
        self.filter_busca.delete(0, tk.END)
        self._refresh_transactions()

    def _new_transaction(self) -> None:
        TransactionDialog(self, self.db, self.usuario, self.theme, self.refresh_all)

    def _edit_transaction(self) -> None:
        selected = self.tree_trans.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma transação para editar.", parent=self)
            return
        tx_id = int(self.tree_trans.item(selected[0], "values")[0])
        tx = next((t for t in self._transactions_cache if t.id == tx_id), None)
        if tx:
            TransactionDialog(self, self.db, self.usuario, self.theme, self.refresh_all, transacao=tx)

    def _delete_transaction(self) -> None:
        selected = self.tree_trans.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma transação para excluir.", parent=self)
            return
        tx_id = int(self.tree_trans.item(selected[0], "values")[0])
        if messagebox.askyesno("Confirmar", "Deseja excluir a transação selecionada?", parent=self):
            try:
                self.db.delete_transaction(tx_id, self.usuario.id or 0)
                self.refresh_all()
            except DatabaseError as exc:
                messagebox.showerror("Erro", str(exc), parent=self)

    def _export_csv(self) -> None:
        if not self._transactions_cache:
            messagebox.showinfo("Exportar", "Não há transações para exportar.", parent=self)
            return
        path = filedialog.asksaveasfilename(
            parent=self,
            defaultextension=".csv",
            filetypes=[("Arquivo CSV", "*.csv")],
            title="Exportar Relatório de Transações",
        )
        if not path:
            return
        try:
            with open(path, "w", newline="", encoding="utf-8-sig") as fp:
                writer = csv.writer(fp, delimiter=";")
                writer.writerow(["ID", "Data", "Tipo", "Categoria", "Descrição", "Valor (R$)"])
                for tx in self._transactions_cache:
                    writer.writerow([tx.id, tx.data_transacao.isoformat(), tx.tipo, tx.categoria_nome, tx.descricao, f"{tx.valor:.2f}"])
            messagebox.showinfo("Exportado", f"Relatório salvo em:\n{path}", parent=self)
        except OSError as exc:
            self.logger.error("Falha ao exportar CSV.", exc)
            messagebox.showerror("Erro", f"Falha ao salvar CSV: {exc}", parent=self)

    # ------------------------------------------------------------------
    # Aba 2: Gráficos
    # ------------------------------------------------------------------

    def _build_charts_tab(self) -> None:
        top = tk.Frame(self.tab_graficos, bg=self.theme.bg_main, pady=8)
        top.pack(fill="x")
        tk.Label(
            top,
            text="Visualização Gráfica (Matplotlib)",
            bg=self.theme.bg_main,
            fg=self.theme.text_dark,
            font=(self.theme.font_family, 11, "bold"),
        ).pack(side="left")
        tk.Button(
            top,
            text="Atualizar Gráficos",
            command=self._refresh_charts,
            bg=self.theme.primary,
            fg="white",
            relief="flat",
            padx=12,
            pady=4,
        ).pack(side="right")

        self.charts_container = tk.Frame(self.tab_graficos, bg=self.theme.bg_main)
        self.charts_container.pack(fill="both", expand=True)

    def _refresh_charts(self) -> None:
        for widget in self.charts_container.winfo_children():
            widget.destroy()

        try:
            expenses = self.db.get_expenses_by_category(self.usuario.id or 0)
            cashflow = self.db.get_monthly_cashflow(self.usuario.id or 0)
        except DatabaseError as exc:
            self.logger.error("Erro ao carregar dados para gráficos.", exc)
            return

        left_card = tk.Frame(self.charts_container, bg=self.theme.bg_card, highlightbackground=self.theme.border, highlightthickness=1)
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 8), pady=4)

        right_card = tk.Frame(self.charts_container, bg=self.theme.bg_card, highlightbackground=self.theme.border, highlightthickness=1)
        right_card.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=4)

        fig_pie = self.chart_builder.build_expenses_pie_figure(expenses)
        canvas_pie = FigureCanvasTkAgg(fig_pie, master=left_card)
        canvas_pie.draw()
        canvas_pie.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

        fig_bar = self.chart_builder.build_monthly_cashflow_figure(cashflow)
        canvas_bar = FigureCanvasTkAgg(fig_bar, master=right_card)
        canvas_bar.draw()
        canvas_bar.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)

    # ------------------------------------------------------------------
    # Aba 3: Categorias
    # ------------------------------------------------------------------

    def _build_categories_tab(self) -> None:
        toolbar = tk.Frame(self.tab_categorias, bg=self.theme.bg_main, pady=10)
        toolbar.pack(fill="x")

        tk.Button(toolbar, text="Excluir", command=self._delete_category, bg=self.theme.danger, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="Editar", command=self._edit_category, bg=self.theme.warning, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="+ Nova Categoria", command=self._new_category, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=12, pady=4).pack(side="right")

        cols = ("id", "nome", "tipo", "cor")
        self.tree_cat = ttk.Treeview(self.tab_categorias, columns=cols, show="headings")
        for col, text, w in [("id", "ID", 60), ("nome", "Nome", 260), ("tipo", "Tipo", 140), ("cor", "Cor (Hex)", 140)]:
            self.tree_cat.heading(col, text=text)
            self.tree_cat.column(col, width=w, anchor="center" if col in ("id", "tipo", "cor") else "w")
        self.tree_cat.pack(fill="both", expand=True)

    def _new_category(self) -> None:
        CategoryDialog(self, self.db, self.usuario, self.theme, self.refresh_all)

    def _edit_category(self) -> None:
        selected = self.tree_cat.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma categoria para editar.", parent=self)
            return
        cat_id = int(self.tree_cat.item(selected[0], "values")[0])
        cat = next((c for c in self._categories_cache if c.id == cat_id), None)
        if cat:
            CategoryDialog(self, self.db, self.usuario, self.theme, self.refresh_all, categoria=cat)

    def _delete_category(self) -> None:
        selected = self.tree_cat.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma categoria para excluir.", parent=self)
            return
        cat_id = int(self.tree_cat.item(selected[0], "values")[0])
        if messagebox.askyesno("Confirmar", "Deseja excluir a categoria selecionada?", parent=self):
            try:
                self.db.delete_category(cat_id, self.usuario.id or 0)
                self.refresh_all()
            except DatabaseError as exc:
                messagebox.showerror("Erro", str(exc), parent=self)

    # ------------------------------------------------------------------
    # Aba 4: Metas Financeiras
    # ------------------------------------------------------------------

    def _build_goals_tab(self) -> None:
        toolbar = tk.Frame(self.tab_metas, bg=self.theme.bg_main, pady=10)
        toolbar.pack(fill="x")

        tk.Button(toolbar, text="Excluir", command=self._delete_goal, bg=self.theme.danger, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="Editar / Atualizar Progresso", command=self._edit_goal, bg=self.theme.warning, fg="white", relief="flat", padx=12, pady=4).pack(side="right", padx=(6, 0))
        tk.Button(toolbar, text="+ Nova Meta", command=self._new_goal, bg=self.theme.primary, fg="white", font=(self.theme.font_family, 9, "bold"), relief="flat", padx=12, pady=4).pack(side="right")

        cols = ("id", "titulo", "atual", "alvo", "progresso", "prazo")
        self.tree_goals = ttk.Treeview(self.tab_metas, columns=cols, show="headings", height=7)
        for col, text, w in [
            ("id", "ID", 50),
            ("titulo", "Meta", 260),
            ("atual", "Valor Atual", 130),
            ("alvo", "Valor Alvo", 130),
            ("progresso", "Progresso", 100),
            ("prazo", "Prazo", 110),
        ]:
            self.tree_goals.heading(col, text=text)
            self.tree_goals.column(col, width=w, anchor="center" if col in ("id", "progresso", "prazo") else "w")
        self.tree_goals.pack(fill="x", pady=(0, 8))

        self.goals_chart_frame = tk.Frame(self.tab_metas, bg=self.theme.bg_card, highlightbackground=self.theme.border, highlightthickness=1)
        self.goals_chart_frame.pack(fill="both", expand=True)

    def _new_goal(self) -> None:
        GoalDialog(self, self.db, self.usuario, self.theme, self.refresh_all)

    def _edit_goal(self) -> None:
        selected = self.tree_goals.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma meta para editar.", parent=self)
            return
        goal_id = int(self.tree_goals.item(selected[0], "values")[0])
        goal = next((g for g in self._goals_cache if g.id == goal_id), None)
        if goal:
            GoalDialog(self, self.db, self.usuario, self.theme, self.refresh_all, meta=goal)

    def _delete_goal(self) -> None:
        selected = self.tree_goals.selection()
        if not selected:
            messagebox.showinfo("Seleção", "Selecione uma meta para excluir.", parent=self)
            return
        goal_id = int(self.tree_goals.item(selected[0], "values")[0])
        if messagebox.askyesno("Confirmar", "Deseja excluir a meta selecionada?", parent=self):
            try:
                self.db.delete_goal(goal_id, self.usuario.id or 0)
                self.refresh_all()
            except DatabaseError as exc:
                messagebox.showerror("Erro", str(exc), parent=self)

    # ------------------------------------------------------------------
    # Atualização Geral de Dados
    # ------------------------------------------------------------------

    def refresh_all(self) -> None:
        """Recarrega resumo, tabelas e gráficos a partir do banco MySQL."""
        self._refresh_summary()
        self._refresh_transactions()
        self._refresh_categories()
        self._refresh_goals()
        self._refresh_charts()

    def _refresh_summary(self) -> None:
        try:
            summary = self.db.get_financial_summary(self.usuario.id or 0)
            self.lbl_saldo.config(text=format_brl(summary["saldo"]))
            self.lbl_receitas.config(text=format_brl(summary["receitas"]))
            self.lbl_despesas.config(text=format_brl(summary["despesas"]))
        except DatabaseError as exc:
            self.logger.error("Erro ao atualizar resumo.", exc)

    def _refresh_transactions(self) -> None:
        for item in self.tree_trans.get_children():
            self.tree_trans.delete(item)
        try:
            self._transactions_cache = self.db.list_transactions(
                self.usuario.id or 0,
                tipo=self.filter_tipo.get(),
                busca=self.filter_busca.get(),
            )
            for tx in self._transactions_cache:
                self.tree_trans.insert(
                    "",
                    "end",
                    values=(
                        tx.id,
                        tx.data_transacao.strftime("%d/%m/%Y"),
                        tx.tipo,
                        tx.categoria_nome,
                        tx.descricao,
                        tx.valor_formatado,
                    ),
                    tags=(tx.tipo,),
                )
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)

    def _refresh_categories(self) -> None:
        for item in self.tree_cat.get_children():
            self.tree_cat.delete(item)
        try:
            self._categories_cache = self.db.list_categories(self.usuario.id or 0)
            for cat in self._categories_cache:
                self.tree_cat.insert("", "end", values=(cat.id, cat.nome, cat.tipo, cat.cor))
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)

    def _refresh_goals(self) -> None:
        for item in self.tree_goals.get_children():
            self.tree_goals.delete(item)
        for widget in self.goals_chart_frame.winfo_children():
            widget.destroy()

        try:
            self._goals_cache = self.db.list_goals(self.usuario.id or 0)
            for g in self._goals_cache:
                self.tree_goals.insert(
                    "",
                    "end",
                    values=(
                        g.id,
                        g.titulo,
                        format_brl(g.valor_atual),
                        format_brl(g.valor_alvo),
                        f"{g.percentual_concluido:.1f}%",
                        g.prazo.strftime("%d/%m/%Y") if g.prazo else "Sem prazo",
                    ),
                )
            fig = self.chart_builder.build_goals_progress_figure(self._goals_cache)
            canvas = FigureCanvasTkAgg(fig, master=self.goals_chart_frame)
            canvas.draw()
            canvas.get_tk_widget().pack(fill="both", expand=True, padx=6, pady=6)
        except DatabaseError as exc:
            messagebox.showerror("Erro", str(exc), parent=self)


class LoginWindow(tk.Tk):
    """Janela inicial de autenticação do sistema."""

    def __init__(
        self,
        db: Optional[DatabaseManager] = None,
        logger: Optional[AppLogger] = None,
        theme: Optional[ThemeConfig] = None,
    ) -> None:
        super().__init__()
        self.logger = logger or AppLogger()
        self.db = db or DatabaseManager(logger=self.logger)
        self.theme = theme or ThemeConfig()

        configure_styles(self.theme)

        self.title(f"{APP_TITLE} — Login")
        self.geometry("430x410")
        self.resizable(False, False)
        self.configure(bg=self.theme.bg_main)

        self._build_ui()
        self._init_db_on_startup()

    def _init_db_on_startup(self) -> None:
        try:
            self.db.initialize_database()
            self.status_lbl.config(text="MySQL conectado e pronto.", fg=self.theme.success)
        except DatabaseError as exc:
            self.status_lbl.config(text="Aviso: MySQL indisponível (verifique error.log).", fg=self.theme.danger)
            self.logger.error("Falha na inicialização do banco ao abrir LoginWindow.", exc)

    def _build_ui(self) -> None:
        card = tk.Frame(
            self,
            bg=self.theme.bg_card,
            padx=30,
            pady=26,
            highlightbackground=self.theme.border,
            highlightthickness=1,
        )
        card.place(relx=0.5, rely=0.5, anchor="center", width=360, height=345)

        tk.Label(
            card,
            text=APP_TITLE,
            bg=self.theme.bg_card,
            fg=self.theme.primary,
            font=(self.theme.font_family, 15, "bold"),
        ).pack(anchor="w")

        tk.Label(
            card,
            text="Acesse sua conta para gerenciar suas finanças",
            bg=self.theme.bg_card,
            fg=self.theme.text_muted,
            font=(self.theme.font_family, 9),
        ).pack(anchor="w", pady=(2, 18))

        tk.Label(card, text="Usuário", bg=self.theme.bg_card, fg=self.theme.text_dark, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.user_entry = ttk.Entry(card)
        self.user_entry.pack(fill="x", pady=(3, 12), ipady=4)

        tk.Label(card, text="Senha", bg=self.theme.bg_card, fg=self.theme.text_dark, font=(self.theme.font_family, 9, "bold")).pack(anchor="w")
        self.pass_entry = ttk.Entry(card, show="*")
        self.pass_entry.pack(fill="x", pady=(3, 18), ipady=4)
        self.pass_entry.bind("<Return>", lambda _e: self._handle_login())

        tk.Button(
            card,
            text="Entrar",
            command=self._handle_login,
            bg=self.theme.primary,
            fg="white",
            font=(self.theme.font_family, 10, "bold"),
            relief="flat",
            pady=7,
            cursor="hand2",
        ).pack(fill="x")

        tk.Button(
            card,
            text="Criar Nova Conta",
            command=self._open_register,
            bg="#E2E8F0",
            fg=self.theme.text_dark,
            font=(self.theme.font_family, 9),
            relief="flat",
            pady=6,
            cursor="hand2",
        ).pack(fill="x", pady=(8, 0))

        self.status_lbl = tk.Label(
            card,
            text="",
            bg=self.theme.bg_card,
            fg=self.theme.text_muted,
            font=(self.theme.font_family, 8),
        )
        self.status_lbl.pack(anchor="w", pady=(14, 0))

    def _open_register(self) -> None:
        RegisterDialog(
            self,
            self.db,
            self.theme,
            on_registered=lambda username: self._prefill_username(username),
        )

    def _prefill_username(self, username: str) -> None:
        self.user_entry.delete(0, tk.END)
        self.user_entry.insert(0, username)
        self.pass_entry.delete(0, tk.END)
        self.pass_entry.focus_set()

    def _handle_login(self) -> None:
        username = self.user_entry.get().strip()
        password = self.pass_entry.get()

        if not username or not password:
            messagebox.showwarning("Validação", "Informe usuário e senha.", parent=self)
            return

        try:
            usuario = self.db.authenticate_user(username, password)
        except DatabaseError as exc:
            messagebox.showerror("Erro de Conexão", str(exc), parent=self)
            return

        if not usuario:
            messagebox.showerror("Acesso Negado", "Usuário ou senha inválidos.", parent=self)
            return

        self.withdraw()
        MainWindow(
            master=self,
            db=self.db,
            usuario=usuario,
            logger=self.logger,
            theme=self.theme,
            on_logout=self._on_logout,
        )

    def _on_logout(self) -> None:
        self.pass_entry.delete(0, tk.END)
        self.deiconify()
