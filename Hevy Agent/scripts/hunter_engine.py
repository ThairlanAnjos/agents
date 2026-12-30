"""
Hevy Agent — Hunter Engine v2.0

Protocolo de Execução: Hunterlist

1. Lê a hunterlist (config/hunterlist.json).
2. Para cada perfil, busca o último treino postado.
3. Verifica se já houve interação (like/comentário) nesse treino.
4. Se NÃO interagiu, envia Like + Comentário contextual.
5. Comentários são gerados localmente com base no título do treino,
   alternando emojis (skin-tone escuro) e frases curtas.
6. Logs detalhados de cada ação em logs/history.json.
"""

import sys
import os
import json
import random
import time
import re
import argparse
import requests
from datetime import datetime, timedelta
from scripts.log_writer import write_log, write_crash_log
from scripts.logger import log_info, log_error, log_warning
from scripts.api_client import safe_get, safe_post
from scripts.safety_guard import is_circuit_breaker_active, human_delay, human_session_cap

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

API_BASE = "https://api.hevyapp.com"
API_KEY = "shelobs_hevy_web"

# ─── CONFIGURAÇÃO DE INTERAÇÕES ─────────────────────────────────────────────

# Registro local de interações para evitar duplicatas entre execuções
INTERACTIONS_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "hunter_interactions.json"
)

# ─── EMOJIS & COMENTÁRIOS MULTILÍNGUES ───────────────────────────────────────

# Foco: Linguagem universal com Emojis separados por tipo de treino
DEFAULT_EMOJI_CATEGORIES = {
    "upper": ["💪🏽", "🦾🔥", "🦍", "🔥", "👊🏽", "👏🏽", "💯"],
    "lower": ["🦵🏽🔥", "🏋️🔥", "🔥", "💯", "👏🏽", "⚡", "🦍"],
    "full_body": ["🏋️🔥", "🔥💯", "🦍", "⚡", "💪🏽", "🚀", "👏💪"],
    "cardio": ["⚡", "🚀", "👏🏽", "💯", "💦👏🏽", "🔥"],
    "calisthenics": ["🦾🔥", "🦍", "⚡", "👏💪", "💪🏽", "🔥"],
    "general": ["🔥", "💪🏽", "👏🏽", "👊🏽", "💯", "⚡", "🚀", "👏💪"],
}


def load_emoji_categories():
    comments_path = os.path.join(os.path.dirname(__file__), "..", "config", "hunter_comments.json")
    if os.path.exists(comments_path):
        try:
            with open(comments_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data.get("categories"), dict):
                    merged = dict(DEFAULT_EMOJI_CATEGORIES)
                    for k, v in data["categories"].items():
                        if isinstance(v, list) and v:
                            merged[k] = v
                    return merged
                if isinstance(data.get("emojis"), list) and data["emojis"]:
                    merged = dict(DEFAULT_EMOJI_CATEGORIES)
                    merged["general"] = data["emojis"]
                    return merged
        except Exception as e:
            log_error("Erro ao carregar hunter_comments.json, usando fallback", exc=e)
            print(f"[!] Erro ao ler comentários personalizados: {e}")

    return dict(DEFAULT_EMOJI_CATEGORIES)


EMOJI_CATEGORIES = load_emoji_categories()

# ─── HELPERS ─────────────────────────────────────────────────────────────────

def get_headers(token):
    return {
        "authorization": f"Bearer {token}",
        "x-api-key": API_KEY,
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json",
        "content-type": "application/json",
        "hevy-platform": "web",
    }


def api_get(url, headers, label="", silent=False):
    """GET com tratamento de erros, logs e anti-ban."""
    return safe_get(url, headers, label, silent)


def load_json(path, default):
    from scripts.supabase_store import load_store
    name = os.path.basename(str(path))
    kv_map = {
        "hunterlist.json": "hunterlist",
        "hunter_interactions.json": "hunter_interactions",
        "hunter_comments.json": "hunter_comments",
        "settings.json": "settings",
        "last_following.json": "last_following",
        "last_followers.json": "last_followers",
    }
    if name in kv_map:
        return load_store(kv_map[name], path, default)
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError):
            pass
    return default


def save_json(path, data):
    from scripts.supabase_store import save_store
    name = os.path.basename(str(path))
    kv_map = {
        "hunterlist.json": "hunterlist",
        "hunter_interactions.json": "hunter_interactions",
        "hunter_comments.json": "hunter_comments",
        "settings.json": "settings",
        "last_following.json": "last_following",
        "last_followers.json": "last_followers",
    }
    if name in kv_map:
        save_store(kv_map[name], path, data)
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def load_hunterlist():
    path = os.path.join(os.path.dirname(__file__), "..", "config", "hunterlist.json")
    return list(load_json(path, {"hunterlist": []}).get("hunterlist", []))


def remove_from_hunterlist(username):
    """Move um usuário da hunterlist para a área de removidos."""
    path = os.path.join(os.path.dirname(__file__), "..", "config", "hunterlist.json")
    data = load_json(path, {"hunterlist": []})
    
    if "removed" not in data:
        data["removed"] = []
        
    hunterlist = data.get("hunterlist", [])
    if username in hunterlist:
        hunterlist.remove(username)
        if username not in data["removed"]:
            data["removed"].append(username)
        data["hunterlist"] = hunterlist
        save_json(path, data)
        return True
    return False


def delete_from_hunterlist(username):
    """Remove permanentemente um usuário da hunterlist."""
    path = os.path.join(os.path.dirname(__file__), "..", "config", "hunterlist.json")
    data = load_json(path, {"hunterlist": []})
    
    hunterlist = data.get("hunterlist", [])
    if username in hunterlist:
        hunterlist.remove(username)
        data["hunterlist"] = hunterlist
        if "removed" in data and username in data["removed"]:
            data["removed"].remove(username)
        save_json(path, data)
        return True
    return False



def load_interactions():
    """Carrega o histórico local de interações para evitar duplicatas."""
    return load_json(INTERACTIONS_PATH, {})


def save_interactions(data):
    save_json(INTERACTIONS_PATH, data)


HUNTER_COOLDOWN_DAYS = 3


def is_in_cooldown(username, interactions, cooldown_days=HUNTER_COOLDOWN_DAYS):
    """Evita interagir repetidamente com o mesmo perfil em menos de 3 dias."""
    user_data = interactions.get(username, {})
    interacted_at = user_data.get("interacted_at")
    if not interacted_at:
        return False, 0
    try:
        last_dt = datetime.fromisoformat(interacted_at)
        elapsed = datetime.now() - last_dt
        if elapsed < timedelta(days=cooldown_days):
            remaining_days = max(1, (timedelta(days=cooldown_days) - elapsed).days + 1)
            return True, remaining_days
    except Exception:
        pass
    return False, 0


def was_already_interacted(username, workout_id, interactions):
    """Verifica se já interagimos neste treino específico."""
    user_data = interactions.get(username, {})
    return user_data.get("last_workout_id") == workout_id


def record_interaction(username, workout_id, workout_name, comment, interactions):
    """Registra a interação localmente."""
    interactions[username] = {
        "last_workout_id": workout_id,
        "last_workout_name": workout_name,
        "workout_url": f"https://hevy.com/workout/{workout_id}",
        "comment_sent": comment,
        "interacted_at": datetime.now().isoformat(),
    }




LOWER_KEYWORDS = (
    "squat", "leg press", "leg extension", "leg curl", "romanian deadlift", "rdl",
    "deadlift", "lunge", "bulgarian", "calf", "hip thrust", "glute", "hamstring",
    "quad", "adductor", "abductor", "stiff", "agachamento", "leg", "lower", "perna", "bacak"
)
UPPER_KEYWORDS = (
    "bench", "chest", "fly", "pec deck", "pushdown", "tricep", "bicep", "curl",
    "pulldown", "row", "shoulder", "lateral raise", "overhead press", "face pull",
    "shrug", "upper", "push", "pull", "arm", "back", "supino", "remada", "puxada",
    "ombro", "peito", "costas"
)
CARDIO_KEYWORDS = (
    "treadmill", "running", "run", "cycling", "bike", "elliptical", "swim",
    "walk", "cardio", "hiit", "stair", "jump rope", "esteira", "corrida", "caminhada"
)
CALISTHENICS_KEYWORDS = (
    "muscle up", "ring ", "handstand", "planche", "front lever", "calisthenics",
    "pull up", "chin up", "dip"
)


def classify_workout(workout):
    """Classifica o tipo do treino cruzando título e exercícios."""
    if not isinstance(workout, dict):
        return "general"

    title = (workout.get("name") or workout.get("title") or "").lower()
    exercises = workout.get("exercises") or []
    ex_names = [
        (ex.get("title") or ex.get("name") or "").lower()
        for ex in exercises
        if isinstance(ex, dict)
    ]

    if "full body" in title or "fullbody" in title or "corpo inteiro" in title:
        return "full_body"

    lower_hits = sum(1 for n in ex_names if any(k in n for k in LOWER_KEYWORDS))
    upper_hits = sum(1 for n in ex_names if any(k in n for k in UPPER_KEYWORDS))
    cardio_hits = sum(1 for n in ex_names if any(k in n for k in CARDIO_KEYWORDS))
    calis_hits = sum(1 for n in ex_names if any(k in n for k in CALISTHENICS_KEYWORDS))

    if any(k in title for k in ("cardio", "run", "corrida", "walk", "bike", "caminhada")) and (lower_hits + upper_hits) <= 1:
        return "cardio"
    if cardio_hits > 0 and cardio_hits >= len(ex_names) * 0.6 and (lower_hits + upper_hits) <= 1:
        return "cardio"

    if "calisthenics" in title or (calis_hits >= 2 and lower_hits == 0):
        return "calisthenics"

    if lower_hits >= 2 and upper_hits >= 2:
        return "full_body"

    if lower_hits > upper_hits or any(k in title for k in ("lower", "leg", "perna", "glute", "quad", "bacak")):
        if upper_hits < 2 or lower_hits >= upper_hits:
            return "lower"

    if upper_hits > lower_hits or any(k in title for k in ("upper", "push", "pull", "chest", "back", "arm", "shoulder", "peito", "costas")):
        return "upper"

    return "general"


def generate_comment(workout=None):
    """
    Sorteia um emoji compatível com o tipo de treino detectado.
    """
    category = classify_workout(workout)
    pool = EMOJI_CATEGORIES.get(category) or EMOJI_CATEGORIES.get("general") or ["🔥"]
    emoji = random.choice(pool)
    return emoji, category


# ─── BUSCA DE TREINOS ────────────────────────────────────────────────────────

def is_workout_from_today(workout, max_hours=24):
    """Garante que o Hunter interaja apenas com o último treino recente (hoje / últimas 24h)."""
    if not isinstance(workout, dict):
        return False
    dt = None
    created = workout.get("created_at")
    if isinstance(created, str) and created:
        try:
            dt = datetime.fromisoformat(created.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
        except ValueError:
            dt = None
    if dt is None:
        ts = workout.get("end_time") or workout.get("start_time")
        if isinstance(ts, (int, float)) and ts > 0:
            dt = datetime.fromtimestamp(ts)
        elif isinstance(ts, str) and ts:
            try:
                dt = datetime.fromisoformat(ts.replace("Z", "+00:00")).astimezone().replace(tzinfo=None)
            except ValueError:
                dt = None
    if dt is None:
        return True
    now = datetime.now()
    return dt.date() == now.date() or (now - dt) <= timedelta(hours=max_hours)


def fetch_last_workout(username, headers):
    """Busca o último treino de um usuário. Tenta os endpoints conhecidos."""
    endpoints = [
        f"{API_BASE}/user_workouts_paged?username={username}&limit=1&offset=0",
        f"{API_BASE}/user_workouts?username={username}&limit=1",
        f"{API_BASE}/users/{username}/workouts?offset=0&limit=1",
    ]

    for ep in endpoints:
        data = api_get(ep, headers, f"Treinos de @{username}", silent=True)
        if data is None:
            continue

        items = data if isinstance(data, list) else data.get("workouts", data.get("data", []))
        if items is not None:
            if len(items) > 0:
                return items[0]
            else:
                return None

    return None

def fetch_feed_users(my_username, headers):
    """Busca os usuários que o perfil atual segue para servir de base no modo feed."""
    print(f"[*] Buscando lista de perfis seguidos por @{my_username}...")
    endpoints = [
        f"{API_BASE}/following/{my_username}",
        f"{API_BASE}/users/{my_username}/following"
    ]
    for ep in endpoints:
        data = api_get(ep, headers, "Following list")
        if data:
            if isinstance(data, list):
                users = data
            elif isinstance(data, dict):
                users = data.get("following", data.get("users", []))
            else:
                users = []
                
            if users:
                return [u.get("username") for u in users if isinstance(u, dict) and u.get("username")]
    
    # Fallback se a API falhar
    path = os.path.join(os.path.dirname(__file__), "..", "data", "last_following.json")
    following = load_json(path, [])
    return following[:100]  # Pega até 100 para interagir com 50



def check_already_liked(workout_id, my_username, headers, workout_obj=None):
    """Verifica via objeto do treino se já curtimos."""
    if workout_obj:
        return workout_obj.get("is_liked_by_user", False)
    return False


def check_already_commented(workout_id, my_username, headers, workout_obj=None):
    """Verifica via objeto do treino se já comentamos."""
    if workout_obj and "comments" in workout_obj:
        items = workout_obj.get("comments") or []
        for item in items:
            if not isinstance(item, dict):
                continue
            commenter = (
                item.get("username")
                or item.get("user_username")
                or (item.get("user") or {}).get("username")
                or ""
            ).lower()
            if commenter == my_username.lower():
                return True
    return False


# ─── LIKE & COMMENT ─────────────────────────────────────────────────────────

def like_workout(workout_id, headers):
    """Envia like num treino usando safe_post anti-ban."""
    url = f"{API_BASE}/workout/like/{workout_id}"
    res = safe_post(url, headers, {}, label=f"Like Treino {workout_id}")
    return res is not None


def comment_workout(workout_id, comment_text, headers):
    """Envia comentário num treino usando safe_post anti-ban."""
    comment_headers = headers.copy()
    comment_headers["x-client-time"] = str(time.time())
    url = f"{API_BASE}/workout_comment"
    
    res = safe_post(url, comment_headers, {"workoutId": workout_id, "comment": comment_text}, label=f"Comentário Treino {workout_id}")
    return res is not None


# ─── MAIN ────────────────────────────────────────────────────────────────────

def resolve_mode_from_settings():
    """Resolve o modo do Hunter Engine a partir das configurações salvas (Supabase / settings.json)."""
    settings_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.json")
    settings_data = load_json(settings_path, {})
    target = str(settings_data.get("hunter_target", "hunterlist")).strip().lower()
    action = str(settings_data.get("hunter_action", "like_comment")).strip().lower()
    if target == "feed":
        return "likes_feed" if action == "like" else "feed_normal"
    return "likes_hunter" if action == "like" else "normal"


def run_engine(mode=None):
    if not mode:
        mode = resolve_mode_from_settings()

    print("=" * 60)
    print(f"  HEVY AGENT — HUNTER ENGINE v2.0 [{mode.upper()}]")
    print("=" * 60)

    # 0. Verifica disjuntor de segurança
    cb_active, cb_reason = is_circuit_breaker_active()
    if cb_active:
        print(f"[⚡] Disjuntor de segurança ativo: {cb_reason}. Execução adiada.")
        write_crash_log("hunter_engine", f"Disjuntor ativo ({mode})", cb_reason)
        return

    # 1. Conecta ao Hevy
    print("\n[*] Conectando ao Hevy...")
    from scripts.browser_bridge import run_sync

    session = run_sync()
    if not session or not session.get("token"):
        msg = "Token inválido ou ausente. Abra hevy.com no Chrome com o Web Companion ativo."
        print(f"[!] {msg}")
        write_crash_log("hunter_engine", f"Sessão indisponível ({mode})", msg)
        return

    token = session["token"]
    headers = get_headers(token)

    # 2. Identifica o usuário logado
    my_username = session.get("username")
    if not my_username or my_username in ("logado", "unknown"):
        data = api_get(f"{API_BASE}/account", headers, "Meu perfil")
        if isinstance(data, list) and data:
            data = data[0]
        if isinstance(data, dict):
            my_username = data.get("username")

    if not my_username:
        print("[!] Não foi possível identificar seu username.")
        return

    print(f"[OK] Logado como @{my_username}")

    removed_actions = []
    # 2.5 Sincronização e limpeza preventiva da Hunterlist (remover seguidores que não sigo de volta)
    if mode not in ["likes_feed", "feed_normal"]:
        print("\n[*] Sincronizando seguidores e seguindo para filtrar Hunterlist...")
        following_data = api_get(f"{API_BASE}/following/{my_username}", headers, "Sincronizando seguindo", silent=True)
        followers_data = api_get(f"{API_BASE}/followers/{my_username}", headers, "Sincronizando seguidores", silent=True)

        following_set = set()
        if following_data and isinstance(following_data, list):
            for user in following_data:
                u = user.get("username", "") if isinstance(user, dict) else str(user)
                if u:
                    following_set.add(u.lower())

        followers_set = set()
        if followers_data and isinstance(followers_data, list):
            for user in followers_data:
                u = user.get("username", "") if isinstance(user, dict) else str(user)
                if u:
                    followers_set.add(u.lower())

        hunters_raw = load_hunterlist()
        to_remove = []
        for h in hunters_raw:
            hl = h.lower()
            if hl in followers_set and hl not in following_set:
                to_remove.append(h)

        if to_remove:
            print("    [!] Perfis identificados para remoção (seguem você, mas você não os segue de volta):")
            for h in to_remove:
                print(f"        - @{h}")
                delete_from_hunterlist(h)
                removed_actions.append({
                    "user": h,
                    "action": "REMOVE",
                    "status": "unfollow_back_rule",
                    "time": datetime.now().strftime("%H:%M:%S"),
                    "detail": "Removido: segue você, mas você não o segue de volta",
                })
            print(f"[OK] Limpeza concluída: {len(to_remove)} perfis removidos permanentemente da Hunterlist.")

    settings_path = os.path.join(os.path.dirname(__file__), "..", "config", "settings.json")
    settings_data = load_json(settings_path, {})
    configured_limit = max(1, int(settings_data.get("hunter_limit", 50)))
    organic_bonus = max(2, int(round(configured_limit * 0.15)))
    hunter_limit = random.randint(configured_limit, configured_limit + organic_bonus)
    comment_limit = max(5, int(round(hunter_limit * random.uniform(0.25, 0.40))))
    print(f"[*] Meta da sessão: {hunter_limit} curtidas (mínimo configurado: {configured_limit}) e até {comment_limit} comentários.")

    # 3. Define os alvos baseado no modo
    if mode in ["likes_feed", "feed_normal"]:
        print(f"[*] Modo {mode.upper()}: Gerando alvos com base em quem você segue (meta: {hunter_limit})...")
        targets = fetch_feed_users(my_username, headers)
        if not targets:
            print("[!] Não foi possível obter os usuários do feed.")
            return
        random.shuffle(targets)
        hunters = targets
        print(f"[*] {len(hunters)} perfis carregados do feed (parando ao atingir {hunter_limit} interações).")
    else:
        hunters = load_hunterlist()
        if not hunters:
            print("[!] Hunterlist vazia. Adicione perfis pelo dashboard.")
            return
        random.shuffle(hunters)

        if mode == "likes_hunter":
            print(f"[*] Modo LIKES_HUNTER: Likes em {len(hunters)} perfis (meta: {hunter_limit}).")
        else:
            print(f"[*] Modo NORMAL: Likes + Comentários em {len(hunters)} perfis (meta: {hunter_limit}).")

    # 4. Carrega histórico de interações
    interactions = load_interactions()

    # 5. Processa cada alvo
    print(f"\n{'─' * 60}")
    print(f"  Analisando treinos de {len(hunters)} perfis...")
    print(f"{'─' * 60}")

    stats = {
        "hunters_analyzed": len(hunters),
        "already_interacted": 0,
        "liked": 0,
        "commented": 0,
        "no_workout": 0,
        "errors": 0,
        "skipped_api_check": 0,
    }
    actions_log = []
    if removed_actions:
        actions_log.extend(removed_actions)

    for i, username in enumerate(hunters, 1):
        cb_active, cb_reason = is_circuit_breaker_active()
        if cb_active:
            print(f"\n[⚡] Disjuntor ativado durante o lote ({cb_reason}). Encerrando com segurança.")
            break

        print(f"\n[{i}/{len(hunters)}] @{username}")

        # 5a. Busca último treino
        workout = fetch_last_workout(username, headers)
        if not workout:
            # Verifica se o perfil é completamente inativo (0 treinos, 0 seguidores, 0 seguindo)
            profile = api_get(f"{API_BASE}/public_user_profile/{username}", headers, silent=True)
            if profile:
                w_count = profile.get("workout_count", 0)
                f_count = profile.get("follower_count", 0)
                fw_count = profile.get("following_count", 0)
                
                if w_count == 0 and f_count == 0 and fw_count == 0:
                    print("    [!] Perfil inativo (0 treinos, 0 seguidores, 0 seguindo).")
                    if mode not in ["likes_feed", "feed_normal"]:
                        print("    Removendo da hunterlist...")
                        remove_from_hunterlist(username)
                    stats["no_workout"] += 1
                    actions_log.append({
                        "user": username,
                        "action": "REMOVE",
                        "status": "inactive_profile",
                        "time": datetime.now().strftime("%H:%M:%S"),
                        "detail": "Movido para removidos (0 treinos/followers)",
                    })
                    continue

            print("    → Nenhum treino encontrado")
            stats["no_workout"] += 1
            actions_log.append({
                "user": username,
                "action": "SCAN",
                "status": "no_workout",
                "time": datetime.now().strftime("%H:%M:%S"),
                "detail": "Nenhum treino disponível",
            })
            time.sleep(random.uniform(1, 2))
            continue

        wid = workout.get("id") or workout.get("workout_id")
        wname = workout.get("name") or workout.get("title") or "Treino"
        print(f"    → Último treino: \"{wname}\" (ID: {wid})")

        if not is_workout_from_today(workout):
            print("    → Último treino é antigo (não é de hoje/últimas 24h). Pulando.")
            actions_log.append({
                "user": username,
                "action": "SKIP",
                "status": "old_workout",
                "time": datetime.now().strftime("%H:%M:%S"),
                "detail": f"Treino \"{wname}\" não é de hoje",
            })
            continue

        # 5b. Checagem local rápida e cooldown anti-stalking (7 dias)
        in_cooldown, remaining_days = is_in_cooldown(username, interactions)
        if in_cooldown:
            print(f"    → Em cooldown anti-stalking (aguardando ~{remaining_days}d). Pulando.")
            stats["already_interacted"] += 1
            actions_log.append({
                "user": username,
                "action": "SKIP",
                "status": "cooldown",
                "time": datetime.now().strftime("%H:%M:%S"),
                "detail": f"Cooldown de {HUNTER_COOLDOWN_DAYS}d ativo (~{remaining_days}d restantes)",
            })
            continue

        if was_already_interacted(username, wid, interactions):
            print("    → Já interagimos neste treino (cache local). Pulando.")
            stats["already_interacted"] += 1
            actions_log.append({
                "user": username,
                "action": "SKIP",
                "status": "already_local",
                "time": datetime.now().strftime("%H:%M:%S"),
                "detail": f"Treino \"{wname}\" já no cache",
            })
            continue

        # 5c. Checagem via objeto do treino (double-check)
        already_liked = check_already_liked(wid, my_username, headers, workout)
        already_commented = check_already_commented(wid, my_username, headers, workout)

        if already_liked or already_commented:
            print("    → Já existe interação (curtida ou comentário). Pulando.")
            stats["skipped_api_check"] += 1
            record_interaction(username, wid, wname, "(já existia)", interactions)
            actions_log.append({
                "user": username,
                "action": "SKIP",
                "status": "already_api",
                "time": datetime.now().strftime("%H:%M:%S"),
                "detail": f"Treino \"{wname}\" já interagido",
            })
            continue

        # 5d. Gera comentário em emoji adequado ao tipo de treino (~40% dos perfis, respeitando teto de comentários)
        should_comment = (
            mode in ["normal", "feed_normal"]
            and stats["commented"] < comment_limit
            and random.random() < 0.40
        )
        if should_comment:
            comment_text, approach = generate_comment(workout)
            print(f"    → Comentário [{approach}]: \"{comment_text}\"")
        else:
            comment_text, approach = "(apenas like)", "likes_only"

        # 5e. Executa interações
        time_now = datetime.now().strftime("%H:%M:%S")
        action_result = {"user": username, "action": "", "status": "", "time": time_now}

        like_ok = True
        comment_ok = True

        # Like (se ainda não curtiu)
        if not already_liked:
            like_ok = like_workout(wid, headers)
            if like_ok:
                print("    ✓ Like enviado")
                stats["liked"] += 1
            else:
                print("    ✗ Falha no like")
                stats["errors"] += 1

            if mode in ["normal", "feed_normal"] and not already_commented:
                time.sleep(random.uniform(1.5, 3))

        # Comentário (apenas quando sorteado e dentro do teto humano)
        if should_comment and not already_commented:
            comment_ok = comment_workout(wid, comment_text, headers)
            if comment_ok:
                print("    ✓ Comentário enviado")
                stats["commented"] += 1
            else:
                print("    ✗ Falha no comentário")
                stats["errors"] += 1
        else:
            # Modo likes only ou perfil sorteado só para like
            comment_ok = True 

        # Registra resultado
        if like_ok and comment_ok:
            if mode in ["normal", "feed_normal"]:
                action_result["action"] = "LIKE & COMMENT"
            else:
                action_result["action"] = "LIKE"
            action_result["status"] = "success"
            action_result["detail"] = f"[{approach}] {comment_text}"
        elif like_ok or comment_ok:
            action_result["action"] = "LIKE" if like_ok else "COMMENT"
            action_result["status"] = "partial"
            action_result["detail"] = f"[{approach}] {comment_text}"
        else:
            action_result["action"] = "FAILED"
            action_result["status"] = "error"
            action_result["detail"] = "Falha ao curtir/comentar"

        actions_log.append(action_result)

        # Registra no cache local
        record_interaction(username, wid, wname, comment_text, interactions)

        if stats["liked"] >= hunter_limit:
            print(f"\n[OK] Meta de {hunter_limit} interações atingida! Encerrando execução.")
            break

        # Delay humano entre perfis com respiros ocasionais
        if should_comment:
            human_delay(min_s=5.0, max_s=12.0, long_pause_chance=0.12)
        else:
            human_delay(min_s=2.0, max_s=5.5, long_pause_chance=0.12)

    # 6. Salva interações e log
    save_interactions(interactions)

    if actions_log:
        write_log(
            script="hunter_engine",
            stats=stats,
            actions=actions_log,
        )

    # 7. Relatório final
    print(f"\n{'=' * 60}")
    print(f"  HUNTER ENGINE — RELATÓRIO")
    print(f"{'=' * 60}")
    print(f"  Perfis analisados:  {stats['hunters_analyzed']}")
    print(f"  Likes enviados:     {stats['liked']}")
    print(f"  Comentários:        {stats['commented']}")
    print(f"  Já interagidos:     {stats['already_interacted']} (cache)")
    print(f"  Já interagidos:     {stats['skipped_api_check']} (API)")
    print(f"  Sem treino:         {stats['no_workout']}")
    print(f"  Erros:              {stats['errors']}")
    print(f"{'=' * 60}")


def main(mode=None, argv=None):
    if mode is None:
        parser = argparse.ArgumentParser(description="Hevy Agent - Hunter Engine")
        parser.add_argument(
            "--mode",
            type=str,
            default=None,
            choices=["normal", "likes_hunter", "likes_feed", "feed_normal"],
            help="Modo de execução do Hunter Engine (padrão: usa hunter_target e hunter_action de settings)",
        )
        args = parser.parse_args(argv)
        mode = args.mode or resolve_mode_from_settings()

    try:
        run_engine(mode=mode)
    except Exception as e:
        log_error("Crash crítico no Hunter Engine", exc=e)
        write_crash_log("hunter_engine", f"Falha de Execução ({mode})", str(e))
        print(f"\n[CRASH] Hunter Engine abortado: {e}")

if __name__ == "__main__":
    main()
