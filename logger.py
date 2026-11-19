"""Módulo de registro de logs e erros da aplicação."""

import logging
from typing import Optional

from config import LOG_FILE


class AppLogger:
    """Gerencia o registro de eventos e exceções em arquivo de log."""

    def __init__(self, log_file: str = LOG_FILE, name: str = "GestaoFinanceira") -> None:
        self.log_file = log_file
        self._logger = logging.getLogger(name)
        self._logger.setLevel(logging.INFO)

        if not self._logger.handlers:
            file_handler = logging.FileHandler(self.log_file, encoding="utf-8")
            file_handler.setLevel(logging.INFO)
            formatter = logging.Formatter(
                fmt="%(asctime)s | %(levelname)-8s | %(module)s:%(funcName)s:%(lineno)d | %(message)s",
                datefmt="%Y-%m-%d %H:%M:%S",
            )
            file_handler.setFormatter(formatter)
            self._logger.addHandler(file_handler)

    def info(self, message: str) -> None:
        """Registra uma mensagem informativa."""
        self._logger.info(message)

    def warning(self, message: str) -> None:
        """Registra um aviso."""
        self._logger.warning(message)

    def error(self, message: str, exc: Optional[BaseException] = None) -> None:
        """Registra um erro e, opcionalmente, o rastreamento da exceção."""
        if exc is not None:
            self._logger.error("%s | Exceção: %s", message, exc, exc_info=True)
        else:
            self._logger.error(message)
