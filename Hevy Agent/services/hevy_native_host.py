#!/usr/bin/env python3
"""
🏋️ HEVY NATIVE HOST
Bridge entre extensão Chrome/Edge e sistema Windows.
Permite que a extensão inicie os serviços locais (api)
diretamente, sem precisar de .bat manual.
"""

import sys
import json
import struct
import subprocess
import os
from pathlib import Path

# ROOT = pasta raiz do projeto (pai de services/)
ROOT = Path(__file__).parent.parent
PYTHON_EXE = ROOT / ".venv" / "Scripts" / "python.exe"
API_SERVER = ROOT / "services" / "api.py"


def send_message(obj):
    """Enviar mensagem para extensão Chrome (Native Messaging protocol)"""
    json_data = json.dumps(obj)
    sys.stdout.buffer.write(struct.pack("I", len(json_data)))
    sys.stdout.buffer.write(json_data.encode("utf-8"))
    sys.stdout.buffer.flush()


def read_message():
    """Ler mensagem da extensão Chrome"""
    raw_length = sys.stdin.buffer.read(4)
    if not raw_length:
        return None

    message_length = struct.unpack("I", raw_length)[0]
    message = sys.stdin.buffer.read(message_length).decode("utf-8")
    return json.loads(message)


def is_port_in_use(port):
    """Verifica se a porta já está sendo usada (serviço já rodando)"""
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def start_api():
    """Iniciar api.py em background (porta 7432)"""
    if is_port_in_use(7432):
        return True, "API server já está rodando"

    if not PYTHON_EXE.exists():
        return False, f"Python não encontrado: {PYTHON_EXE}"

    if not API_SERVER.exists():
        return False, f"Script não encontrado: {API_SERVER}"

    try:
        subprocess.Popen(
            [str(PYTHON_EXE), "-m", "uvicorn", "services.api:app", "--port", "7432", "--host", "127.0.0.1"],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        )
        return True, "API server iniciado"
    except Exception as e:
        return False, f"Erro ao iniciar API server: {e}"


def main():
    """Main loop do Native Host"""
    while True:
        try:
            message = read_message()
            if not message:
                break

            action = message.get("action", "")

            if action == "startServer":
                # Inicia api (obrigatório)
                api_ok, api_msg = start_api()

                send_message({
                    "success": api_ok,
                    "message": api_msg,
                    "dashboard": "Next.js deve ser iniciado via .bat"
                })

            elif action == "status":
                send_message({
                    "success": True,
                    "server": is_port_in_use(7432),
                    "dashboard": is_port_in_use(3005)
                })

            else:
                send_message({
                    "success": False,
                    "error": f"Ação desconhecida: {action}"
                })

        except Exception as e:
            try:
                send_message({
                    "success": False,
                    "error": str(e)
                })
            except Exception:
                pass
            break


if __name__ == "__main__":
    main()
