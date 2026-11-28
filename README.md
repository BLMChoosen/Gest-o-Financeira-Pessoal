# Gestão Financeira Pessoal

Aplicação desktop em Python desenvolvida com **Tkinter**, **MySQL**, **Matplotlib** e **Programação Orientada a Objetos (POO)** para o controle de finanças pessoais (receitas, despesas, categorias e metas financeiras).

## Estrutura do Projeto

- `main.py` — Ponto de entrada da aplicação.
- `config.py` — Configurações de conexão MySQL e paleta visual (`DatabaseConfig`, `ThemeConfig`).
- `logger.py` — Classe `AppLogger` responsável pelo registro de erros e eventos em `error.log`.
- `models.py` — Classes de domínio (`Usuario`, `Categoria`, `Transacao`, `MetaFinanceira`).
- `database.py` — Classe `DatabaseManager` com conexão MySQL, hash de senhas (`PBKDF2-HMAC-SHA256`) e operações CRUD completas.
- `charts.py` — Classe `FinanceChartBuilder` para geração de gráficos com `matplotlib` e `numpy`.
- `gui.py` — Múltiplas janelas Tkinter (`LoginWindow`, `MainWindow`, `RegisterDialog`, `TransactionDialog`, `CategoryDialog`, `GoalDialog`).
- `schema.sql` — Script SQL para criação do banco `gestao_financeira`, tabelas e dados iniciais de demonstração.
- `requirements.txt` — Dependências do projeto.
- `relatorio.pdf` — Documentação técnica completa em PDF.
- `apresentacao.pdf` — Slides em PDF para apresentação.
- `tests/test_app.py` — Testes unitários com `pytest`.

## Instalação e Execução

1. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure o MySQL:**
   Importe o script SQL (opcional, pois o sistema também inicializa o schema automaticamente):
   ```bash
   mysql -u root -p < schema.sql
   ```
   Caso utilize usuário/senha customizados no MySQL, defina as variáveis de ambiente:
   `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`.

3. **Execute a aplicação:**
   ```bash
   python main.py
   ```
   Usuário de demonstração (via `schema.sql`): `admin` / Senha: `123456`.

4. **Execute os testes unitários:**
   ```bash
   python -m pytest -v
   ```
