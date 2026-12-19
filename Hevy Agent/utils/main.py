#!/usr/bin/env python3
"""
╔═══════════════════════════════════════════════════════════╗
║           🏋️  HEVY AGENT - MENU PRINCIPAL  🏋️            ║
╚═══════════════════════════════════════════════════════════╝

Menu para gerenciar todos os scripts do Hevy Agent (Pure Python)
"""

import sys
import os
import shutil
import webbrowser
from pathlib import Path
from scripts.browser_bridge import run_sync
from scripts.report_generator import ReportGenerator
from scripts.logger import setup_logger, log_info, log_error

# Configura o log de execução
setup_logger()

# Adiciona a pasta raiz ao path para importações
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))
os.chdir(ROOT_DIR) # Garante que caminhos relativos funcionem a partir da raiz

def print_menu(session_data=None):
    """Exibe o menu principal"""
    # Garante que o username seja apenas o nome, limpando qualquer sujeira de outros scripts
    raw_user = session_data.get('username', 'Desconhecido') if session_data else 'Não logado'
    
    # Limpeza robusta: extrai apenas o username real
    import re
    username = str(raw_user)
    # Se for um caminho completo, pega só o final
    username = os.path.basename(username)
    # Remove qualquer extensão de arquivo
    username = os.path.splitext(username)[0]
    # Remove sufixos comuns de arquivos de treino
    username = re.sub(r'_treinos_.*$', '', username)
    
    # Se o resultado ainda parecer um arquivo ou for vazio, fallback
    if not username or username == 'session' or '/' in username or '\\' in username:
        username = 'Logado'
    
    print("\n" + "="*60)
    print(f"  HEVY AGENT - MENU PRINCIPAL | Ola, @{username}")
    print("="*60)
    print("\n  Escolha uma opcao:\n")
    print("  [1] - Auto Unfollow")
    print("  [2] - Follow por Treino")
    print("  [3] - Importar Treinos")
    print("  [4] - Dashboard")
    print("  [5] - Ver Logs de Diagnóstico")
    print("  [9] - Logout")
    print("  [0] - Sair")
    print("\n" + "="*60 + "\n")

def show_report(actions=None):
    """Gera e abre o relatório"""
    if not actions:
        report_path = os.path.join("output", "report.html")
        if os.path.exists(report_path):
            webbrowser.open('file://' + os.path.realpath(report_path))
            print("[OK] Abrindo relatorio existente...")
        else:
            print("[!] Nenhum relatorio encontrado.")
        return

    gen = ReportGenerator()
    path = gen.generate(actions)
    webbrowser.open('file://' + os.path.realpath(path))
    print(f"[OK] Relatorio gerado e aberto: {path}")

def run_logout():
    """Reseta a sessão do Playwright apagando a pasta de perfil e o session.json"""
    print("\n[*] Preparando logout...")
    
    profile_path = os.path.join(os.getcwd(), 'data', 'browser_profile')
    session_json = os.path.join(os.getcwd(), 'config', 'session.json')
    
    confirm = input(f"[?] Tem certeza que deseja resetar a sessao do agente? (s/n): ").strip().lower()
    if confirm == 's':
        try:
            if os.path.exists(profile_path):
                print(f"[*] Apagando perfil em: {profile_path}")
                shutil.rmtree(profile_path)
            if os.path.exists(session_json):
                os.remove(session_json)
            print("[OK] Sessao resetada!")
        except Exception as e:
            print(f"[!] Erro ao apagar sessao: {e}")
    else:
        print("[*] Cancelado.")
    
    input("\nPressione ENTER para voltar ao menu...")

def run_followers_manager():
    """Executa o gerenciador de followers e gera relatório"""
    print("\n[*] Iniciando Metralhadora de Followers...\n")
    try:
        from scripts import followers_manager
        actions = followers_manager.main()
        if actions:
            show_report(actions)
    except Exception as e:
        print(f"[!] Erro ao executar followers_manager: {e}")
    
    input("\nPressione ENTER para voltar ao menu...")

def manage_list(list_type):
    """Gerencia Whitelist ou Blacklist via terminal"""
    from scripts.rules_engine import RulesEngine, save_json
    engine = RulesEngine()
    
    current_list = list(engine.whitelist) if list_type == 'whitelist' else list(engine.blacklist)
    path = engine.whitelist_path if list_type == 'whitelist' else engine.blacklist_path
    
    print(f"\n--- Gerenciando {list_type.upper()} ---")
    print(f"Atuais: {', '.join(current_list) if current_list else 'Vazia'}")
    
    action = input("\n[A]dd, [R]emove ou [ENTER] para voltar: ").strip().upper()
    if action == 'A':
        user = input("Digite o username (sem @): ").strip().lower()
        if user:
            current_list.append(user)
            save_json(path, {list_type: list(set(current_list))})
            print(f"[OK] @{user} adicionado!")
    elif action == 'R':
        user = input("Digite o username para remover: ").strip().lower()
        if user in current_list:
            current_list.remove(user)
            save_json(path, {list_type: list(set(current_list))})
            print(f"[OK] @{user} removido!")
        else:
            print("[!] Usuario nao encontrado.")

def main():
    """Loop principal do menu"""
    # Servidor de listas agora é gerenciado pelo FastAPI via Hevy Agent.bat
    print(f"[*] Verificando sessao do Hevy...")
    session_data = run_sync()
    
    if not session_data or not session_data.get('token'):
        print("\n[!] Voce nao esta logado no Agente.")
        print("    DICA: Abra o Hevy.com no seu navegador com a extensao ativa para pescar a sessao automaticamente.")
        print("    Ou aguarde o modo visivel do Playwright abrir...\n")
    
    while True:
        # Atualiza session_data a cada volta do loop (pesca automática da extensão)
        session_data = run_sync()
        print_menu(session_data)
        
        try:
            choice = input("Digite sua escolha: ").strip().upper()
            
            if choice == "1":
                run_followers_manager()
            elif choice == "2":
                from scripts import workout_follower
                workout_follower.main()
                input("\nPressione ENTER para voltar ao menu...")
            elif choice == "3":
                from scripts import workout_creator
                workout_creator.main()
                input("\nPressione ENTER para voltar ao menu...")
            elif choice == "4":
                import webbrowser
                # Inicia o servidor Next.js se não estiver rodando (ou assume que o .bat iniciou)
                webbrowser.open("http://localhost:3005")
                print("[OK] Dashboard Next.js aberto no navegador.")
                input("\nPressione ENTER para voltar ao menu...")
            elif choice == "5":
                log_path = os.path.join("logs", "agent.log")
                if os.path.exists(log_path):
                    print("\n--- ÚLTIMAS 30 LINHAS DO LOG DE DIAGNÓSTICO ---")
                    with open(log_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                        for line in lines[-30:]:
                            print(line.strip())
                    print("----------------------------------------------")
                else:
                    print("[!] Arquivo de log ainda não criado.")
                input("\nPressione ENTER para voltar ao menu...")
            elif choice == "9":
                run_logout()
                session_data = run_sync()
            elif choice == "0":
                print("\n[*] Ate logo! Saindo...\n")
                break
            else:
                print("\n[!] Opcao invalida!\n")
                input("Pressione ENTER para continuar...")
        
        except KeyboardInterrupt:
            print("\n\n[!] Interrompido pelo usuario. Saindo...\n")
            break
        except Exception as e:
            print(f"\n[!] Erro inesperado: {e}\n")
            input("Pressione ENTER para continuar...")

if __name__ == "__main__":
    main()
