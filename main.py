"""Ponto de entrada da aplicação Gestão Financeira Pessoal."""

from gui import LoginWindow
from logger import AppLogger


def main() -> None:
    """Inicializa o logger e executa a janela de login Tkinter."""
    logger = AppLogger()
    try:
        app = LoginWindow(logger=logger)
        app.mainloop()
    except Exception as exc:  # pragma: no cover
        logger.error("Erro fatal não tratado na execução da aplicação.", exc)
        raise


if __name__ == "__main__":
    main()
