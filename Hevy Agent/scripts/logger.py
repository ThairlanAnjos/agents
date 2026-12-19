import logging
import os
import sys
from pathlib import Path
from datetime import datetime

# Configuração de caminhos
ROOT_DIR = Path(__file__).parent.parent
LOGS_DIR = ROOT_DIR / "logs"
LOG_FILE = LOGS_DIR / "agent.log"

def setup_logger():
    """Configura o sistema de log global."""
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    
    # Formato do log: Data Hora [NÍVEL] Mensagem
    log_format = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%Y-%m-%d %H:%M:%S')
    
    # Handler para arquivo (agent.log) - Modo append
    file_handler = logging.FileHandler(LOG_FILE, encoding='utf-8')
    file_handler.setFormatter(log_format)
    
    # Configura o logger raiz
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(file_handler)
    
    # Evita que logs de bibliotecas externas (como urllib3 ou playwright) poluam muito o arquivo
    logging.getLogger("urllib3").setLevel(logging.WARNING)
    logging.getLogger("playwright").setLevel(logging.WARNING)

    logging.info("=== HEVY AGENT INICIADO ===")

def log_error(msg, exc=None):
    """Grava um erro com detalhes da exceção se houver."""
    if exc:
        logging.error(f"{msg} | Erro: {str(exc)}", exc_info=True)
    else:
        logging.error(msg)

def log_info(msg):
    logging.info(msg)

def log_warning(msg):
    logging.warning(msg)

# Se rodar direto, apenas limpa o log
if __name__ == "__main__":
    setup_logger()
    log_info("Teste de log ok.")
