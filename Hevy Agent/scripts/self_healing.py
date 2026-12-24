import requests
import os
import sys
import json
from datetime import datetime
from scripts.rules_engine import RulesEngine
from scripts.browser_bridge import run_sync
from scripts.log_writer import write_log, write_crash_log

# Força codificação UTF-8 na saída padrão
sys.stdout.reconfigure(encoding='utf-8')

def get_headers(token):
    return {
        "authorization": f"Bearer {token}",
        "x-api-key": "shelobs_hevy_web",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json"
    }

def get_users(endpoint_type, username, headers):
    url = f"https://api.hevyapp.com/{endpoint_type}/{username}"
    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            return response.json()
        print(f"[!] Erro ao buscar {endpoint_type} (HTTP {response.status_code})")
        return []
    except Exception as e:
        print(f"[!] Erro de conexão ao buscar {endpoint_type}: {e}")
        return []

def unfollow_user(username, headers):
    url = "https://api.hevyapp.com/unfollow"
    payload = {"username": username}
    try:
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        return response.status_code in [200, 201, 204]
    except Exception as e:
        print(f"[!] Erro ao tentar dar unfollow em @{username}: {e}")
        return False

def delete_from_hunterlist(username):
    """Remove permanentemente um usuário da hunterlist."""
    path = "config/hunterlist.json"
    from scripts.supabase_store import load_store, save_store
    data = load_store("hunterlist", path, {"hunterlist": []})
        
    hunterlist = data.get("hunterlist", [])
    updated_hunterlist = []
    removed_any = False
    
    for u in hunterlist:
        u_name = u if isinstance(u, str) else u.get("username", "")
        if u_name.lower() == username.lower():
            removed_any = True
        else:
            updated_hunterlist.append(u)
            
    data["hunterlist"] = updated_hunterlist
    
    # Também garante que não fique nos removidos temporários
    if "removed" in data:
        data["removed"] = [r for r in data["removed"] if (r if isinstance(r, str) else r.get("username", "")).lower() != username.lower()]
        
    try:
        save_store("hunterlist", path, data)
        return removed_any
    except Exception as e:
        print(f"[!] Erro ao salvar hunterlist: {e}")
        return False

def main():
    print("=" * 60)
    print("  HEVY AGENT - AUTO CURA & SINCRONIZAÇÃO")
    print("=" * 60)

    # 1. Recupera sessão e token do navegador
    browser_data = run_sync()
    if not browser_data or not browser_data.get('token'):
        print("[!] Não foi possível obter o token do Hevy. Abra o Hevy no navegador.")
        write_crash_log("self_healing", "Token ausente", "Abra o hevy.com no Chrome para capturar a sessão.")
        return

    token = browser_data['token']
    my_username = browser_data.get('username')
    headers = get_headers(token)

    # Fallback para detectar o username atual se vier genérico ou desconhecido
    if my_username in (None, 'current', 'logado', 'unknown'):
        try:
            r = requests.get("https://api.hevyapp.com/account", headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list) and data:
                    data = data[0]
                my_username = data.get("username")
        except Exception as e:
            print(f"[!] Erro ao buscar username atual: {e}")

    if not my_username:
        print("[!] Usuário logado não identificado.")
        write_crash_log("self_healing", "Username não identificado", "Não foi possível obter o username atual via API.")
        return

    print(f"[*] Usuário identificado: @{my_username}")

    # 2. Inicializa o RulesEngine e sincroniza listas enviadas pela extensão
    engine = RulesEngine()
    if browser_data.get('sync'):
        print("[*] Sincronizando listas enviadas pelo browser...")
        engine.sync_lists_from_browser(browser_data['sync'])

    # 3. Busca seguidores e seguindo da API
    print(f"[*] Buscando listas atualizadas de seguidores e seguindo de @{my_username}...")
    following_data = get_users('following', my_username, headers)
    followers_data = get_users('followers', my_username, headers)

    def extract_user_list(data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("followers") or data.get("following") or data.get("data") or data.get("users") or []
        return []

    following_list = []
    following_set = set()
    for user in extract_user_list(following_data):
        u = (user.get("username") or user.get("handle", "")) if isinstance(user, dict) else str(user)
        if u and u not in following_set:
            following_list.append(u)
            following_set.add(u)

    followers_list = []
    followers_set = set()
    for user in extract_user_list(followers_data):
        u = (user.get("username") or user.get("handle", "")) if isinstance(user, dict) else str(user)
        if u and u not in followers_set:
            followers_list.append(u)
            followers_set.add(u)

    # 4. GUARD: Se ambas as listas vierem vazias, não sobrescreve cache nem follow_history
    if len(following_list) == 0 and len(followers_list) == 0:
        print(f"[!] API retornou 0 seguindo e 0 seguidores para @{my_username}. Abortando sem sobrescrever o cache.")
        write_crash_log("self_healing", "Listas vazias da API", f"@{my_username} retornou 0 seguindo e 0 seguidores.")
        return

    # 4.1 Atualiza os caches locais + Supabase (substitui a tarefa de sync_followers)
    try:
        from scripts.supabase_store import save_store
        save_store("last_following", "data/last_following.json", following_list)
        save_store("last_followers", "data/last_followers.json", followers_list)
        print(f"[OK] Cache atualizado (local + Supabase):")
        print(f"     -> Seguindo: {len(following_list)}")
        print(f"     -> Seguidores: {len(followers_list)}")
        try:
            from scripts.follow_tracker import sync_follow_state
            sync_stats = sync_follow_state(following_list, followers_list)
            if sync_stats["new_sdv"] > 0:
                print(f"     -> Novos SDV detectados: {sync_stats['new_sdv']}")
        except Exception as st_err:
            print(f"[!] Erro ao sincronizar follow_history: {st_err}")
    except Exception as e:
        print(f"[!] Erro ao salvar caches locais: {e}")

    # 5. Normaliza sets para comparações seguras em lowercase
    following_lower = {u.lower() for u in following_list}
    followers_lower = {u.lower() for u in followers_list}
    
    actions_log = []

    # 6. REGRA A: Auto-Perdão do Frozen List
    # Se estamos seguindo ativamente alguém congelado, removemos do congelador
    frozen_in_following = {u for u in following_lower if engine.is_frozen(u)}
    if frozen_in_following:
        for u in frozen_in_following:
            engine.remove_from_frozen(u)
        print(f"[*] AUTO-PERDÃO: {len(frozen_in_following)} perfis removidos do congelador por estarem na lista de Seguindo.")

    # 6.2. REGRA A.2: Descongelamento por Expiração (frozen_days, padrão 90 dias)
    expired_frozen = engine.purge_expired_frozen()
    if expired_frozen:
        print(f"[*] EXPIRAÇÃO FROZEN: {len(expired_frozen)} perfis descongelados após {engine.settings.get('frozen_days', 90)} dias.")

    # 7. REGRA B: Blacklist Unfollow (Segurança contra intrusos)
    blacklist_targets = following_lower & engine.blacklist
    blacklist_removidos_count = 0
    if blacklist_targets:
        print(f"[!] Encontrados {len(blacklist_targets)} perfis restritos (Blacklist) sendo seguidos!")
        for target in blacklist_targets:
            # Tenta encontrar a grafia original do username
            orig_name = next((u for u in following_list if u.lower() == target), target)
            print(f"    -> Dando unfollow em @{orig_name} (Blacklist)... ", end="")
            if unfollow_user(orig_name, headers):
                print("OK!")
                blacklist_removidos_count += 1
                actions_log.append({
                    "user": orig_name,
                    "action": "REMOVE",
                    "status": "ok",
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "detail": "Removido: constava na Blacklist do usuário."
                })
                # Caso estivesse congelado, removemos (já que não o seguimos mais)
                engine.remove_from_frozen(orig_name)
            else:
                print("FALHOU!")
                actions_log.append({
                    "user": orig_name,
                    "action": "REMOVE",
                    "status": "error",
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "detail": "Erro ao tentar dar unfollow no usuário da Blacklist."
                })

    # 8. REGRA C: Hunterlist Unfollow Back Rule (Remoção da Hunterlist de quem te segue de volta)
    # Se o perfil nos segue (followers), mas nós não o seguimos de volta (not following), e está na hunterlist:
    # Removemos permanentemente da hunterlist para evitar likes duplicados ou interações indesejadas
    hunterlist_lower = {h.lower() for h in engine.hunterlist}
    hunterlist_targets = (followers_lower - following_lower) & hunterlist_lower
    hunterlist_removidos_count = 0
    
    if hunterlist_targets:
        print(f"[!] Encontrados {len(hunterlist_targets)} perfis na Hunterlist que seguem você, mas você não os segue!")
        for target in hunterlist_targets:
            # Encontra a grafia original do username na hunterlist do motor
            orig_name = next((u for u in engine.hunterlist if u.lower() == target), target)
            print(f"    -> Removendo @{orig_name} da Hunterlist... ", end="")
            if delete_from_hunterlist(orig_name):
                print("OK!")
                hunterlist_removidos_count += 1
                actions_log.append({
                    "user": orig_name,
                    "action": "REMOVE",
                    "status": "unfollow_back_rule",
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "detail": "Removido: segue você, mas você não o segue de volta."
                })
            else:
                print("FALHOU!")

    # 9. Registra o histórico unificado na dashboard
    stats = {
        "seguindo_sincronizados": len(following_list),
        "seguidores_sincronizados": len(followers_list),
        "blacklist_removidos": blacklist_removidos_count,
        "hunterlist_removidos": hunterlist_removidos_count,
        "frozen_perdoados": len(frozen_in_following),
        "frozen_expirados": len(expired_frozen)
    }
    
    write_log(
        script="self_healing",
        stats=stats,
        actions=actions_log
    )
    
    print("\n[*] Processo de Auto Cura concluído com sucesso!")
    print(f"    -> Blacklist Removidos: {blacklist_removidos_count}")
    print(f"    -> Hunterlist Removidos: {hunterlist_removidos_count}")
    print(f"    -> Frozen Perdoados: {len(frozen_in_following)}")
    print(f"    -> Frozen Expirados: {len(expired_frozen)}")

if __name__ == "__main__":
    main()
