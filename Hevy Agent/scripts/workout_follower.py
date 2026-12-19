"""
Hevy Agent - Seguidor de Treinos (API Only)

Mescla de likes_follower_api.py + workout_followers.py
Coleta: dono do treino · curtidores · comentadores  — tudo via API
Token : extraído via browser_bridge (Playwright, sem Selenium)
"""

import json
import os
from pathlib import Path
import random
import re
import sys
import time
from datetime import datetime

import requests
from scripts.log_writer import write_log
from scripts.logger import log_info, log_error, log_warning

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

API_BASE = "https://api.hevyapp.com"
API_KEY  = "shelobs_hevy_web"
LOGS_DIR = "logs"

WORKOUT_URL_RE = re.compile(
    r"hevy\.com/(?:workout|post)/([A-Za-z0-9_-]+)", re.IGNORECASE
)


# ─── HELPERS HTTP ────────────────────────────────────────────────────────────

API_KEY_WEB = "shelobs_hevy_web"
API_KEY_PRO = "80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5"

def get_headers(token, alternative_key=False):
    key = API_KEY_PRO if alternative_key else API_KEY_WEB
    return {
        "authorization": f"Bearer {token}",
        "x-api-key": key,
        "api-key": key, # Envia nos dois formatos pra garantir
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json",
        "content-type": "application/json",
    }

def api_get(url, headers, label="", silent=False):
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            return r.json()
        
        # Se deu erro, tenta com a outra chave de API (PRO)
        alt_headers = headers.copy()
        current_key = alt_headers.get("x-api-key")
        new_key = API_KEY_PRO if current_key == API_KEY_WEB else API_KEY_WEB
        alt_headers["x-api-key"] = new_key
        alt_headers["api-key"] = new_key
        
        r = requests.get(url, headers=alt_headers, timeout=15)
        if r.status_code == 200:
            return r.json()

        return None
    except Exception as e:
        if not silent:
            print(f"[!] Erro de conexão em {url}: {e}")
        return None


# ─── EXTRAÇÃO DE USERNAMES ───────────────────────────────────────────────────

def extract_user_info(data):
    """Extrai usernames e infos de atividade de diversos formatos de resposta da API."""
    users_info = {}
    if data is None:
        return users_info

    items = []
    # 1. Identifica a lista de itens baseada em chaves conhecidas
    if isinstance(data, dict):
        # Tenta chaves comuns de listas de usuários/interações
        items = (
            data.get("likes") or 
            data.get("likers") or
            data.get("comments") or 
            data.get("commenters") or
            data.get("data") or 
            data.get("users") or 
            data.get("following") or
            data.get("followers") or
            data.get("workouts") or
            []
        )
        # Se ainda for vazio mas o dict tiver campos de username, talvez seja o próprio objeto?
        if not items and any(k in data for k in ("username", "user_username", "creator_username")):
            items = [data]
    elif isinstance(data, list):
        items = data

    # 2. Processa cada item da lista
    for item in items:
        if not isinstance(item, dict):
            continue
        
        # O usuário pode estar direto no item ou dentro de um objeto 'user' ou 'creator'
        user_obj = item.get("user") or item.get("creator") or item
        username = (
            user_obj.get("username") or 
            user_obj.get("user_username") or 
            user_obj.get("creator_username") or
            item.get("username") or
            item.get("user_username")
        )
        
        if username:
            un = str(username).strip().lower()
            # Tenta capturar métricas de atividade
            workout_count = user_obj.get("workout_count") or user_obj.get("workouts_count") or 0
            follower_count = user_obj.get("follower_count") or user_obj.get("followers_count") or 0
            
            users_info[un] = {
                "username": un,
                "workout_count": int(workout_count) if str(workout_count).isdigit() else 0,
                "follower_count": int(follower_count) if str(follower_count).isdigit() else 0,
            }

    return users_info

# ─── COLETA VIA API ──────────────────────────────────────────────────────────

def get_workout_owner(workout_id, headers):
    """Tenta obter o dono do treino em múltiplos endpoints."""
    urls = [
        f"{API_BASE}/workout/{workout_id}",
        f"{API_BASE}/workouts/{workout_id}",
        f"{API_BASE}/v1/workout/{workout_id}",
        f"{API_BASE}/v1/workouts/{workout_id}"
    ]
    
    for url in urls:
        data = api_get(url, headers, "Dono", silent=True)
        if data:
            if isinstance(data, list) and data:
                data = data[0]
            if isinstance(data, dict):
                info = extract_user_info(data)
                if info:
                    return list(info.keys())[0]
    return None

def get_likes(workout_id, headers):
    """Tenta obter curtidores com varredura total e debug."""
    urls = [
        f"{API_BASE}/workout_likes/{workout_id}",
        f"{API_BASE}/post_likes/{workout_id}",
        f"{API_BASE}/workouts/{workout_id}/likes",
        f"{API_BASE}/workout/{workout_id}/likes",
        f"{API_BASE}/v1/workout_likes/{workout_id}",
    ]
    
    for url in urls:
        data = api_get(url, headers, "Curtidores", silent=True)
        if data is not None:
            result = extract_user_info(data)
            if result:
                return result
            # Se data não é nulo mas result é vazio, temos um novo formato!
            if data:
                print(f"[DEBUG-LIKES] Dados recebidos de {url.split('/')[-2 if '/' not in url else -1]}: {list(data.keys()) if isinstance(data, dict) else 'Lista'}")
                
    return {}

def get_comments(workout_id, headers):
    """Tenta obter comentadores com varredura total."""
    urls = [
        f"{API_BASE}/workout_comments/{workout_id}",
        f"{API_BASE}/post_comments/{workout_id}",
        f"{API_BASE}/workouts/{workout_id}/comments",
        f"{API_BASE}/workout/{workout_id}/comments",
        f"{API_BASE}/v1/workout_comments/{workout_id}",
    ]
    
    for url in urls:
        data = api_get(url, headers, "Comentadores", silent=True)
        if data is not None:
            result = extract_user_info(data)
            if result:
                return result
                
    return {}

def get_my_username(headers):
    data = api_get(f"{API_BASE}/users/current", headers, "Username atual")
    if isinstance(data, list) and data:
        data = data[0]
    if isinstance(data, dict):
        return data.get("username")
    return None

def get_following(username, headers):
    """Pagina a lista de seguindo com proteção contra loops e expiração."""
    print("[*] Carregando lista de quem você já segue...")
    following = set()
    
    endpoints = [
        f"{API_BASE}/following/{username}",
        f"{API_BASE}/users/{username}/following"
    ]
    
    for endpoint_base in endpoints:
        page = 1
        last_count = -1
        while True:
            sep = "&" if "?" in endpoint_base else "?"
            url = f"{endpoint_base}{sep}page={page}"
            
            data = api_get(url, headers, f"Following p{page}", silent=(page > 1))
            if not data:
                break
                
            info = extract_user_info(data)
            if not info:
                break
                
            # Adiciona os novos usernames
            new_users = set(info.keys())
            
            # Se não trouxe nada novo que já não tínhamos, para (evita loop infinito em APIs zoadas)
            if new_users.issubset(following):
                break
                
            following.update(new_users)
            
            # Se trouxe menos do que o padrão de uma página cheia, provavelmente é a última
            if len(info) < 20: 
                break
                
            # Proteção de segurança: ninguém segue 15.000 pessoas no Hevy sem ser bot
            if page > 300: 
                break
                
            page += 1
        
        if following:
            break
            
    print(f"[OK] Seguindo {len(following)} usuários")
    return following

def follow_user(username, headers):
    try:
        r = requests.post(
            f"{API_BASE}/follow",
            json={"username": username},
            headers=headers,
            timeout=20,
        )
        text = (r.text or "").lower()
        if r.status_code in (200, 201, 204):
            try:
                if any(w in json.dumps(r.json()).lower() for w in ("pending", "requested")):
                    return "requested"
            except Exception:
                pass
            return "followed"
        if any(w in text for w in ("already", "following", "já segue")):
            return "already"
        if any(w in text for w in ("pending", "requested")):
            return "requested"
        return f"error_{r.status_code}"
    except Exception as e:
        return f"error_{e}"


# ─── LOG ─────────────────────────────────────────────────────────────────────

def save_log(workout_url, found, followed, already, requested, failed, script_name="workout_follower"):
    """Grava log padronizado via log_writer centralizado."""
    actions = []
    for u in followed:   actions.append({"user": u, "action": "FOLLOW", "status": "success", "time": ""})
    for u in already:    actions.append({"user": u, "action": "FOLLOW", "status": "already",  "time": ""})
    for u in requested:  actions.append({"user": u, "action": "FOLLOW", "status": "requested","time": ""})
    for u in failed:     actions.append({"user": u, "action": "FOLLOW", "status": "error",    "time": ""})

    write_log(
        script=script_name,
        stats={
            "workout_url": workout_url,
            "found":       len(found),
            "followed":    len(followed),
            "already":     len(already),
            "requested":   len(requested),
            "errors":      len(failed),
        },
        actions=actions,
    )


# ─── INPUT ───────────────────────────────────────────────────────────────────

def prompt_url(cli_url=None):
    if cli_url:
        match = WORKOUT_URL_RE.search(cli_url)
        if match:
            return cli_url, match.group(1)
        print("[!] Link inválido passado por argumento.")
        return None, None
        
    while True:
        url = input("Cole o link do workout/post: ").strip()
        match = WORKOUT_URL_RE.search(url)
        if match:
            return url, match.group(1)
        print("[!] Link inválido. Exemplo: https://hevy.com/workout/CmI3Zlr9dFv\n")


# ─── MAIN ─────────────────────────────────────────────────────────────────────

def main(cli_url=None):
    print("=" * 60)
    print("  HEVY AGENT - SEGUIDOR DE TREINOS (API Only)")
    print("=" * 60)

    workout_url, doc_id = prompt_url(cli_url)
    if not doc_id: return

    # Token via Playwright (sem Selenium)
    print("\n[*] Obtendo token via browser...")
    from scripts.browser_bridge import run_sync
    session = run_sync()
    if not session or not session.get("token"):
        print("[!] Não foi possível obter o token. Verifique o login no Hevy.")
        return

    token   = session["token"]
    headers = get_headers(token)

    # ── Coleta ──────────────────────────────────────────────────────────────
    print(f"\n[*] Coletando usuários do treino {doc_id}...")

    def collect(h):
        owner = get_workout_owner(doc_id, h)
        likes_info = get_likes(doc_id, h)
        comments_info = get_comments(doc_id, h)
        
        # Merge dictionaries
        all_users_info = {**likes_info, **comments_info}
        if owner:
            all_users_info[owner.lower()] = {"username": owner.lower(), "workout_count": 0, "follower_count": 0}
            
        all_users = set(all_users_info.keys())
        return all_users, all_users_info, owner, likes_info, comments_info

    all_users, all_users_info, owner, likes_info, comments_info = collect(headers)

    # Se não pegou nada e o erro parece ser auth (zero users + 401 logado internamente)
    if not all_users:
        print("[!] Falha na coleta inicial. Tentando renovar token...")
        session = run_sync(force=True)
        if session and session.get("token"):
            token = session["token"]
            headers = get_headers(token)
            all_users, all_users_info, owner, likes_info, comments_info = collect(headers)

    if owner: print(f"    Dono       : @{owner}")
    print(f"    Curtidores : {len(likes_info)}")
    print(f"    Comentadores: {len(comments_info)}")
    print(f"\n[*] Total único encontrado: {len(all_users)}")

    if not all_users:
        print("[!] Nenhum usuário encontrado neste treino.")
        return

        # ── Filtra ──────────────────────────────────────────────────────────────
    ROOT_DIR = Path(__file__).parent.parent
    from scripts.rules_engine import RulesEngine
    engine = RulesEngine()

    # Remove invalid users (Blacklist e Frozen que ainda não expiraram)
    all_users = {u for u in all_users if u not in engine.blacklist and not engine.is_frozen(u)}
    # ── Filtra e Limita (Aleatoriedade) ─────────────────────────────────────
    my_username = (session.get("username") or get_my_username(headers) or "").lower()
    if my_username:
        all_users.discard(my_username)

    following = get_following(my_username, headers) if my_username else set()
    
    # Sincroniza a lista de seguindo para o dashboard
    if following:
        FOLLOWING_PATH = ROOT_DIR / "data" / "last_following.json"
        FOLLOWING_PATH.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(FOLLOWING_PATH, 'w', encoding='utf-8') as f:
                json.dump(list(following), f, indent=2, ensure_ascii=False)
            print(f"[*] Lista de seguindo sincronizada ({len(following)} usuários).")
        except: pass

    # Ordenação Inteligente:
    # 1. Comentadores
    # 2. Curtidores ordenados por workout_count (se disponível) ou aleatório
    commenters_set = set(comments_info.keys()) - following
    likers_set = set(likes_info.keys()) - following - commenters_set
    
    # Se o dono não está seguindo e não curtiu/comentou, adiciona na lista
    other_set = (all_users - following) - commenters_set - likers_set
    
    def sort_by_activity(users_set):
        user_list = list(users_set)
        # Sort by workout_count desc, then randomize ties (by appending random decimal)
        user_list.sort(key=lambda u: (all_users_info.get(u, {}).get("workout_count", 0), random.random()), reverse=True)
        return user_list
        
    sorted_candidates = sort_by_activity(commenters_set) + sort_by_activity(likers_set) + sort_by_activity(other_set)
    candidates = sorted_candidates

    # Usuários que já estavam na lista de seguindo
    already_following = list(all_users & following)

    print(f"[*] Já seguia   : {len(already_following)}")
    print(f"[*] Para seguir : {len(candidates)}")

    if not candidates:
        print("\n[OK] Você já segue todos os usuários encontrados.")
        save_log(workout_url, all_users, [], already_following, [], [])
        return
        
    if cli_url:
        max_follows = 80
        if len(candidates) > max_follows:
            print(f"[*] Modo automático (via API): limitando aos top {max_follows} usuários com maior engajamento.")
            candidates = candidates[:max_follows]
        else:
            print("[*] Modo automático (via API): seguindo todos os candidatos disponíveis.")
    else:
        print("\n" + "-"*40)
        limit_input = input("Deseja seguir quantas pessoas NO MÁXIMO?\n(Deixe em branco para seguir TODOS): ").strip()
        if limit_input.isdigit():
            max_follows = int(limit_input)
            if max_follows < len(candidates):
                print(f"[*] Sorteando {max_follows} usuários aleatórios entre os {len(candidates)} disponíveis...")
                random.shuffle(candidates)
                candidates = candidates[:max_follows]
        print("-" * 40)

    # ── Follow ──────────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("SEGUINDO USUÁRIOS")
    print(f"{'='*60}")

    followed, requested, failed = [], [], []

    for i, username in enumerate(candidates, 1):
        from scripts.safety_guard import is_circuit_breaker_active, human_delay
        cb_active, cb_reason = is_circuit_breaker_active()
        if cb_active:
            print(f"\n[⚡] Disjuntor ativo ({cb_reason}). Encerrando lote com segurança.")
            break

        print(f"[{i}/{len(candidates)}] @{username}...", end=" ", flush=True)
        status = follow_user(username, headers)

        if status == "followed":
            print("[OK]")
            followed.append(username)
            try:
                from scripts.follow_tracker import record_follow
                record_follow(username, source="workout")
            except Exception:
                pass
        elif status == "already":
            print("(já seguia)")
            already_following.append(username)
        elif status == "requested":
            print("(solicitação enviada)")
            requested.append(username)
        else:
            print(f"[!] {status}")
            failed.append(username)

        human_delay(min_s=0.8, max_s=2.2, long_pause_chance=0.10, long_min=20.0, long_max=45.0)

    print(f"\n{'='*60}")
    print(f"[OK] Seguidos: {len(followed)}  |  Solicitados: {len(requested)}  |  Falhas: {len(failed)}")

    if followed:
        from scripts.safety_guard import record_follow_batch
        record_follow_batch("Seguir via Workout", len(followed), lock_hours=48)

    save_log(workout_url, all_users, followed, already_following, requested, failed)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        main()
