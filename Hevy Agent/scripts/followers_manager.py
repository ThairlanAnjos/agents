import requests
import os
from datetime import datetime
import json
import sys
import random
import time
from scripts.rules_engine import RulesEngine
from scripts.browser_bridge import run_sync
from scripts.log_writer import write_log, write_crash_log
from scripts.api_client import safe_get, safe_post
from scripts.logger import log_error
from scripts.safety_guard import get_smart_clean_lock, is_circuit_breaker_active

# Força UTF-8 no output
sys.stdout.reconfigure(encoding='utf-8')

def get_headers(token, is_social=True):
    """Retorna os headers com o token atualizado. 
    Usa a chave do site para social e a oficial para treinos."""
    api_key = "shelobs_hevy_web" if is_social else "80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5"
    return {
        "authorization": f"Bearer {token}",
        "x-api-key": api_key,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json"
    }

def get_users(endpoint_type, username, headers):
    url = f"https://api.hevyapp.com/{endpoint_type}/{username}"
    print(f"[*] Buscando {endpoint_type}...")
    res = safe_get(url, headers, label=f"Buscar {endpoint_type}")
    return res if res else []

def unfollow_user(username, headers):
    """Faz unfollow de um usuário."""
    url = "https://api.hevyapp.com/unfollow"
    payload = {"username": username}
    res = safe_post(url, headers, payload, label=f"Unfollow @{username}")
    return res is not None

def detect_drift(current_following, engine):
    """
    Detecta se o usuário deu unfollow pelo celular/manual.
    Se alguém sumiu da lista de seguindo e não foi o script, congela.
    """
    last_following = set(load_json("data/last_following.json", []))
    current_set = set(current_following)
    
    if last_following:
        drift = last_following - current_set
        if drift:
            print(f"[*] Detectado unfollow manual em {len(drift)} usuários. Adicionando ao congelador...")
            for user in drift:
                engine.add_to_frozen(user)
    
    save_json("data/last_following.json", list(current_following))

def load_json(path, default):
    from scripts.supabase_store import load_store
    if path.endswith("last_following.json"):
        return load_store("last_following", path, default)
    if os.path.exists(path):
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError) as e:
            print(f"Aviso: Erro ao ler {path}: {e}")
    return default

def save_json(path, data):
    from scripts.supabase_store import save_store
    if path.endswith("last_following.json"):
        save_store("last_following", path, data)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)



def run_manager():
    print("=" * 60)
    print("  HEVY AGENT - SMART CLEAN")
    print("=" * 60)

    cb_active, cb_reason = is_circuit_breaker_active()
    if cb_active:
        print(f"[⚡] Disjuntor de segurança ativo: {cb_reason}. Smart Clean adiado.")
        return

    if "--force" not in sys.argv:
        lock = get_smart_clean_lock()
        if lock["locked"]:
            print(f"[⏳] Smart Clean bloqueado: {lock['reason']}")
            return

    # 1. Busca dados do navegador (Token e Sincronização da Extensão)
    browser_data = run_sync()
    if not browser_data or not browser_data.get('token'):
        print("[!] Não foi possível obter o token do Hevy. Verifique o login.")
        return

    token = browser_data['token']
    headers = get_headers(token)

    # 2. Inicializa o motor de regras e sincroniza com a extensão
    engine = RulesEngine()
    if browser_data.get('sync'):
        print("[*] Sincronizando listas com o dashboard da extensão...")
        engine.sync_lists_from_browser(browser_data['sync'])

    # 3. Valida o token e detecta usuário logado
    my_username = browser_data.get('username')
    if my_username in (None, 'current', 'logado', 'unknown'):
        my_username = None
    
    # Valida via API
    print("[*] Validando token capturado...")
    try:
        user_resp = requests.get("https://api.hevyapp.com/users/current", headers=headers, timeout=10)
        if user_resp.status_code == 200:
            user_data = user_resp.json()
            if isinstance(user_data, list) and len(user_data) > 0:
                user_data = user_data[0]
            if not my_username:
                my_username = user_data.get("username")
        else:
            print(f"[!] Token inválido (HTTP {user_resp.status_code}). Não é possível continuar.")
            print(f"[*] Dica: Abra hevy.com no Chrome com a extensão Hevy Agent e tente novamente.")
            return
    except Exception as e:
        print(f"[!] Erro ao validar token: {e}")
        return

    if not my_username:
        print("[!] Não foi possível detectar o username.")
        return

    print(f"[OK] Usuário logado: @{my_username}")

    following_raw = get_users("following", my_username, headers)
    followers_raw = get_users("followers", my_username, headers)

    def extract_user_list(data):
        if isinstance(data, list):
            return data
        if isinstance(data, dict):
            return data.get("followers") or data.get("following") or data.get("data") or data.get("users") or []
        return []

    list_following = extract_user_list(following_raw)
    list_followers = extract_user_list(followers_raw)

    def get_name(u): return u.get('username') or u.get('handle')
    
    following_ordered = []
    following_set = set()
    for u in list_following:
        name = get_name(u)
        if name and name not in following_set:
            following_ordered.append(name)
            following_set.add(name)
            
    followers_set = {get_name(u) for u in list_followers if get_name(u)}

    print(f"[*] Seguindo: {len(following_set)} | Seguidores: {len(followers_set)}")

    # 5. Detecta drift (unfollows manuais no celular)
    # GUARD: Se ambas as listas estão vazias, é falha de API, não drift real
    if len(following_set) == 0 and len(followers_set) == 0:
        print("[!] API retornou 0 seguindo e 0 seguidores — provável erro de autenticação.")
        print("[!] Abortando para evitar congelar usuários indevidamente.")
        return
    detect_drift(following_ordered, engine)

    try:
        from scripts.follow_tracker import sync_follow_state, record_unfollow
        sync_follow_state(following_ordered, list(followers_set))
    except Exception:
        record_unfollow = None

    # 6. Identifica alvos do Smart Clean
    targets = engine.get_targets(following_set, followers_set)
    
    print(f"[*] Alvos totais encontrados para hoje: {len(targets)}")
    if not targets:
        print("[*] Ninguém para dar unfollow hoje. Descansando...")
        return

    # Prioriza os restritos (Apenas Blacklist)
    strict_targets = list(following_set & engine.blacklist)
    normal_targets = list(targets - set(strict_targets))
    
    # Embaralha apenas os normais
    random.shuffle(normal_targets)
    
    # Monta a fila
    targets_list = strict_targets + normal_targets

    settings = engine.settings
    limit = random.randint(settings.get("min_unfollow", 50), settings.get("max_unfollow", 60))
    to_unfollow = targets_list[:limit]

    print(f"--- INICIANDO SMART CLEAN ({len(to_unfollow)} remoções) ---")
    
    actions_taken = []
    unfollowed_successfully = []
    for i, user in enumerate(to_unfollow, 1):
        print(f"[{i}/{len(to_unfollow)}] Removendo @{user}...", end=" ", flush=True)
        time_now = datetime.now().strftime("%H:%M:%S")
        if unfollow_user(user, headers):
            print("[OK]")
            unfollowed_successfully.append(user)
            actions_taken.append({"type": "UNFOLLOW", "user": user, "status": "success", "time": time_now})
            engine.add_to_frozen(user) # Adiciona ao gelo por 90 dias
            if record_unfollow:
                record_unfollow(user)
        else:
            print("[FALHA]")
            actions_taken.append({"type": "UNFOLLOW", "user": user, "status": "error", "time": time_now})
        
        # Delay pequeno para evitar detecção de bot
        time.sleep(random.uniform(1, 3))

    # 8. Salva o estado atualizado do following para evitar drift fantasma
    final_following = following_set - set(unfollowed_successfully)
    save_json("data/last_following.json", list(final_following))

    # 9. Grava log padronizado (JSON único por execução)
    not_following_back = list(targets)
    success_count = sum(1 for a in actions_taken if a["status"] == "success")
    write_log(
        script="smart_clean",
        stats={
            "following":          len(following_set),
            "followers":          len(followers_set),
            "not_following_back": len(not_following_back),
            "unfollowed":         success_count,
            "errors":             len(actions_taken) - success_count,
        },
        actions=[
            {
                "user":   a["user"],
                "action": "UNFOLLOW",
                "status": a["status"],
                "time":   a["time"],
            }
            for a in actions_taken
        ],
    )

    print(f"\n[OK] Processo concluído! {len(unfollowed_successfully)} unfollows realizados.")
    return actions_taken

def main():
    try:
        run_manager()
    except Exception as e:
        log_error("Crash crítico no Smart Clean", exc=e)
        write_crash_log("smart_clean", "Falha de Execução", str(e))
        print(f"\\n[CRASH] Smart Clean abortado: {e}")

if __name__ == "__main__":
    main()
