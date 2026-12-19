import sys
import os
import time
import random
import json
from datetime import datetime
from scripts.browser_bridge import run_sync
from scripts.rules_engine import RulesEngine
from scripts.log_writer import write_log, write_crash_log
from scripts.self_healing import get_headers, get_users, unfollow_user

sys.stdout.reconfigure(encoding='utf-8')

def main():
    print("=" * 60)
    print("  HEVY AGENT - DELETE GERAL (UNFOLLOW ALL)")
    print("=" * 60)
    
    # 1. Limite de unfollows
    limit = 100  # Valor padrão
    if len(sys.argv) > 1:
        try:
            limit = int(sys.argv[1])
            print(f"[*] Limite de unfollows configurado para: {limit}")
        except ValueError:
            pass
            
    # 2. Obter token
    print("[*] Obtendo token via browser...")
    session = run_sync()
    if not session or not session.get("token"):
        print("[!] Token expirado ou ausente.")
        write_crash_log("unfollow_all", "Token ausente", "Abra o hevy.com no Chrome para renovar a sessão.")
        return
        
    token = session["token"]
    my_username = session.get("username")
    headers = get_headers(token)
    
    # Fallback para detectar o username atual se vier genérico ou desconhecido
    if my_username in (None, 'current', 'logado', 'unknown'):
        try:
            import requests
            r = requests.get("https://api.hevyapp.com/users/current", headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list) and data:
                    data = data[0]
                my_username = data.get("username")
        except Exception as e:
            print(f"[!] Erro ao buscar username atual: {e}")
            
    # 3. Carregar Whitelist
    engine = RulesEngine()
    
    # 4. Obter as pessoas seguidas
    print(f"[*] Buscando contas seguidas por @{my_username}...")
    following_data = get_users('following', my_username, headers)
    
    following_list = []
    following_set = set()
    for user in following_data:
        u = user.get("username", "") if isinstance(user, dict) else str(user)
        if u and u not in following_set:
            following_list.append(u)
            following_set.add(u)
            
    # 5. Filtrar os alvos (aqueles que NÃO estão na Whitelist)
    # A whitelist do engine armazena usernames normais. Fazemos a comparação case-insensitive
    whitelist_lower = {w.lower() for w in engine.whitelist}
    targets = [u for u in following_list if u.lower() not in whitelist_lower]
    
    print(f"[*] Total seguido  : {len(following_list)}")
    print(f"[*] Na Whitelist   : {len(engine.whitelist)}")
    print(f"[*] Alvos de nuke  : {len(targets)}")
    
    if not targets:
        print("[OK] Não há ninguém fora da Whitelist para remover.")
        # Grava log na dashboard
        write_log(
            script="unfollow_all",
            stats={
                "following": len(following_list),
                "unfollowed": 0,
                "errors": 0,
                "limit": limit
            },
            actions=[]
        )
        return
        
    # Aplica o limite
    to_remove = targets[:limit]
    print(f"[*] Preparado para deixar de seguir {len(to_remove)} perfis (Limite: {limit}).")
    
    actions_log = []
    success_count = 0
    
    # 6. Loop de unfollow
    for i, user in enumerate(to_remove, 1):
        print(f"[{i}/{len(to_remove)}] Removendo @{user}...", end=" ", flush=True)
        time_now = datetime.now().strftime("%H:%M:%S")
        
        if unfollow_user(user, headers):
            print("OK!")
            success_count += 1
            actions_log.append({
                "user": user,
                "action": "UNFOLLOW",
                "status": "success",
                "time": time_now,
                "detail": "Removido via Nuke / Delete Geral."
            })
            
            # Adiciona ao congelador para não caçar a pessoa novamente
            engine.add_to_frozen(user)
            
            # Remove da lista local temporária
            if user in following_set:
                following_list.remove(user)
                following_set.remove(user)
        else:
            print("FALHOU!")
            actions_log.append({
                "user": user,
                "action": "UNFOLLOW",
                "status": "error",
                "time": time_now,
                "detail": "Falha na requisição de unfollow."
            })
            
        time.sleep(random.uniform(1.0, 3.0))
        
    # 7. Grava a lista atualizada no cache local
    try:
        with open("data/last_following.json", "w", encoding="utf-8") as f:
            json.dump(following_list, f, indent=2, ensure_ascii=False)
    except Exception as e:
        print(f"[!] Erro ao atualizar cache local: {e}")
        
    # 8. Grava log consolidado no histórico
    write_log(
        script="unfollow_all",
        stats={
            "following": len(following_list) + success_count,
            "unfollowed": success_count,
            "errors": len(to_remove) - success_count,
            "limit": limit
        },
        actions=actions_log
    )
    
    print(f"\n[OK] Delete Geral concluído. {success_count} perfis removidos.")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n[CRASH] Delete Geral abortado por erro crítico: {e}")
        write_crash_log("unfollow_all", "Falha de Execução", str(e))
