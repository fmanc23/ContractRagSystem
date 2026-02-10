import logging
import sys
from datetime import datetime

class Log:
    _logger = None

    @classmethod
    def initLogger(cls, log_path: str, ts_format: str):
        """Inizializza il logger con configurazione migliorata"""
        if cls._logger is None:
            cls._logger = logging.getLogger('ContractAnalysis')
            cls._logger.setLevel(logging.INFO)

            # Handler per file
            file_handler = logging.FileHandler(
                f"{log_path}/contract_analysis_{datetime.now().strftime(ts_format)}.log"
            )
            file_handler.setLevel(logging.INFO)

            # Handler per console
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.INFO)

            # Formatter
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)

            cls._logger.addHandler(file_handler)
            cls._logger.addHandler(console_handler)

    @classmethod
    def update_log(cls, message: str, level: str = "INFO"):
        """Log con diversi livelli"""
        #print(message)  # Stampa sempre il messaggio
        if cls._logger:
            if level == "ERROR":
                cls._logger.error(message)
            elif level == "WARNING":
                cls._logger.warning(message)
            else:
                cls._logger.info(message)