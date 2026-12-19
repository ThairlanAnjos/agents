#!/usr/bin/env python3
"""
🏋️ HEVY SERVICE - Orquestrador de serviços
Roda 24/7 e inicia Dashboard + Scripts quando solicitado pela extensão Chrome
"""

import subprocess
import threading
import time
import os
from pathlib import Path
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import psutil

# ROOT aponta para pasta raiz (pai de services/)
ROOT = Path(__file__).parent.parent
DASHBOARD_PORT = 3005
SERVER_PORT = 7432

# Estado global
service_state = {
    "server_running": False,
    "processes": []
}

class ServiceHandler(BaseHTTPRequestHandler):
    """Handler HTTP para requisições da extensão Chrome"""
    
    def do_GET(self):
        """GET /health - Verificar status"""
        if self.path == "/health":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            
            status = {
                "alive": True,
                "dashboard": is_port_open(DASHBOARD_PORT),
                "server": is_port_open(SERVER_PORT),
            }
            
            self.wfile.write(json.dumps(status).encode())
            return
        
        self.send_response(404)
        self.end_headers()
    
    def do_POST(self):
        """POST /startup - Iniciar serviços"""
        if self.path == "/startup":
            log("📨 Requisição de startup recebida")
            
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            
            # Iniciar em thread pra não bloquear
            thread = threading.Thread(target=startup_all_services)
            thread.daemon = True
            thread.start()
            
            self.wfile.write(json.dumps({"status": "iniciando"}).encode())
            return
        
        if self.path == "/stop":
            log("🛑 Requisição de stop recebida")
            stop_all_services()
            
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "parado"}).encode())
            return
        
        self.send_response(404)
        self.end_headers()
    
    def log_message(self, format, *args):
        """Suprimir logs HTTP padrão"""
        pass

def is_port_open(port):
    """Verificar se porta está aberta (serviço rodando)"""
    try:
        for proc in psutil.process_iter(['pid', 'name', 'connections']):
            try:
                for conn in proc.connections():
                    if conn.laddr.port == port:
                        return True
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
    except Exception:
        pass
    return False

def startup_all_services():
    """Iniciar Server em background"""
    log("🚀 Iniciando todos os serviços...")
    
    # Verificar se já estão rodando
    if is_port_open(DASHBOARD_PORT):
        log("✅ Dashboard (Next.js) está rodando")
    else:
        log("⚠️ Dashboard Next.js não está rodando. Inicie via .bat")
    
    if is_port_open(SERVER_PORT):
        log("✅ Servidor já está rodando")
    else:
        log("🔧 Iniciando Servidor Python...")
        start_server()
    
    log("✅ Serviços iniciados!")

def start_server():
    """Iniciar servidor Python Unificado (services/api.py)"""
    try:
        python_exe = ROOT / ".venv" / "Scripts" / "python.exe"

        proc = subprocess.Popen(
            [str(python_exe), "-m", "uvicorn", "services.api:app", "--port", "7432", "--host", "127.0.0.1"],
            cwd=str(ROOT),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
        )

        service_state["server_running"] = True
        service_state["processes"].append(proc)
        log(f"⚙️ API Unificada iniciada (PID: {proc.pid})")

    except Exception as e:
        log(f"❌ Erro ao iniciar API: {e}")


def stop_all_services():
    """Parar todos os serviços"""
    log("🛑 Parando serviços...")
    
    for proc in service_state["processes"]:
        try:
            proc.terminate()
            proc.wait(timeout=5)
            log(f"✅ Processo {proc.pid} parado")
        except Exception as e:
            log(f"⚠️ Erro ao parar processo: {e}")
    
    service_state["processes"].clear()
    service_state["server_running"] = False
    log("✅ Todos os serviços parados")

def cleanup_processes():
    """Limpar processos órfãos ao sair"""
    log("🧹 Limpando processos...")
    stop_all_services()

def log(message):
    """Log com timestamp"""
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {message}")

def keep_alive():
    """Monitorar e manter serviços vivos"""
    while True:
        time.sleep(10)
        
        # Verificar se processos ainda estão rodando
        for proc in list(service_state["processes"]):
            if proc.poll() is not None:  # Processo finalizou
                log(f"⚠️ Processo {proc.pid} foi interrompido")
                service_state["processes"].remove(proc)

def main():
    """Iniciar serviço HTTP"""
    log("🏋️ HEVY SERVICE v1.0 iniciando...")
    
    # Thread de monitoramento
    monitor_thread = threading.Thread(target=keep_alive)
    monitor_thread.daemon = True
    monitor_thread.start()
    
    # Servidor HTTP
    server = HTTPServer(("127.0.0.1", 7433), ServiceHandler)
    log(f"🌐 Servidor HTTP rodando em http://127.0.0.1:7433")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        log("\n⏹️ Interrupção detectada")
        cleanup_processes()
        server.shutdown()
        log("✅ Serviço finalizado")

if __name__ == "__main__":
    main()
