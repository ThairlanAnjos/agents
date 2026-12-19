from fastapi import FastAPI, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import json
import os
import subprocess
import sys
import asyncio
import threading
import random
import time
import requests
from pathlib import Path
from datetime import datetime

app = FastAPI(title="Hevy Agent API")

# Estado global para scripts em execução
running_scripts = set()
running_started_at = {}

# Fix para "Assertion failed: process_title" no Windows (libuv/Node.js)
os.environ["NODE_SKIP_PLATFORM_CHECK"] = "1"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    allow_private_network=True,
)

ROOT_DIR = Path(__file__).parent.parent
WHITELIST_PATH  = ROOT_DIR / "config" / "whitelist.json"
BLACKLIST_PATH  = ROOT_DIR / "config" / "blacklist.json"
FROZEN_PATH     = ROOT_DIR / "data" / "frozen_list.json"
HUNTERLIST_PATH = ROOT_DIR / "config" / "hunterlist.json"
AVATARS_PATH    = ROOT_DIR / "config" / "avatars.json"
SESSION_PATH    = ROOT_DIR / "config" / "session.json"
SETTINGS_PATH   = ROOT_DIR / "config" / "settings.json"
SHAPELIST_PATH  = ROOT_DIR / "config" / "shapelist.json"
SHAPELIST_DATA  = ROOT_DIR / "data" / "shapelist"
SAVED_EXERCISES_PATH = ROOT_DIR / "config" / "saved_exercises.json"

def load_json(path, default):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            pass
    return default

def save_json(path, data):
    os.makedirs(path.parent, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

@app.get("/api/settings")
def get_settings():
    settings = load_json(SETTINGS_PATH, {})
    return {
        "settings": {
            "removal": {
                "min": settings.get("min_unfollow", 50),
                "max": settings.get("max_unfollow", 60),
                "frozen_days": settings.get("frozen_days", 90),
                "grace_days": settings.get("grace_days", 30),
                "auto_unfollow": settings.get("auto_unfollow", True)
            },
            "hunter": {
                "target": settings.get("hunter_target", "hunterlist"),
                "action": settings.get("hunter_action", "like_comment"),
                "limit": settings.get("hunter_limit", 50)
            },
            "clonador": {
                "default_target": settings.get("clonador_target", "cbum"),
                "default_limit": settings.get("clonador_limit", 100)
            }
        }
    }

@app.post("/api/settings/update")
async def update_settings(request: Request):
    try:
        data = await request.json()
        settings = load_json(SETTINGS_PATH, {})
        
        if "removal" in data:
            settings["min_unfollow"] = data["removal"].get("min", settings.get("min_unfollow", 50))
            settings["max_unfollow"] = data["removal"].get("max", settings.get("max_unfollow", 60))
            if "frozen_days" in data["removal"]:
                settings["frozen_days"] = max(1, int(data["removal"]["frozen_days"]))
            if "grace_days" in data["removal"]:
                settings["grace_days"] = max(0, int(data["removal"]["grace_days"]))
            if "auto_unfollow" in data["removal"]:
                settings["auto_unfollow"] = bool(data["removal"]["auto_unfollow"])

        if "hunter" in data:
            settings["hunter_target"] = data["hunter"].get("target", settings.get("hunter_target", "hunterlist"))
            settings["hunter_action"] = data["hunter"].get("action", settings.get("hunter_action", "like_comment"))
            if "limit" in data["hunter"]:
                settings["hunter_limit"] = max(1, int(data["hunter"]["limit"]))

        if "clonador" in data:
            settings["clonador_target"] = data["clonador"].get("default_target", settings.get("clonador_target", "cbum"))
            settings["clonador_limit"] = max(1, int(data["clonador"].get("default_limit", settings.get("clonador_limit", 100))))
        
        save_json(SETTINGS_PATH, settings)
        return {"ok": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.get("/health")
def health():
    return {"status": "alive", "version": "3.0"}

@app.get("/api/lists")
@app.get("/lists") # Compatibility with extension
def get_lists():
    whitelist_raw = load_json(WHITELIST_PATH, {}).get("whitelist", [])
    blacklist_raw = load_json(BLACKLIST_PATH, {}).get("blacklist", [])
    frozen = load_json(FROZEN_PATH, {})
    hunterlist_raw = load_json(HUNTERLIST_PATH, {}).get("hunterlist", [])
    shapelist_raw  = load_json(SHAPELIST_PATH, {}).get("shapelist", [])
    saved_exercises_raw = load_json(SAVED_EXERCISES_PATH, {}).get("saved_exercises", [])
    session = load_json(SESSION_PATH, {})
    following = load_json(ROOT_DIR / "data" / "last_following.json", [])
    followers = load_json(ROOT_DIR / "data" / "last_followers.json", [])
    avatars = load_json(AVATARS_PATH, {})

    return {
        "whitelist": [u if isinstance(u, str) else u.get("username", "") for u in whitelist_raw if u],
        "blacklist": [u if isinstance(u, str) else u.get("username", "") for u in blacklist_raw if u],
        "frozen_list": frozen,
        "hunterlist": [u if isinstance(u, str) else u.get("username", "") for u in hunterlist_raw if u],
        "shapelist": [u if isinstance(u, str) else u.get("username", "") for u in shapelist_raw if u],
        "saved_exercises": saved_exercises_raw,
        "session": session,
        "following": following,
        "followers": followers,
        "avatars": avatars
    }

@app.post("/update")
@app.post("/api/update")
async def update_lists(request: Request, background_tasks: BackgroundTasks):
    data = await request.json()
    today = datetime.now().strftime("%Y-%m-%d")

    if "whitelist" in data:
        save_json(WHITELIST_PATH, {"whitelist": data["whitelist"], "updated_at": today})

    if "blacklist" in data:
        old_entries = {}
        if BLACKLIST_PATH.exists():
            old_data = load_json(BLACKLIST_PATH, {})
            for entry in old_data.get("blacklist", []):
                if isinstance(entry, dict):
                    old_entries[entry.get("username", "")] = entry

        new_blacklist = []
        for username in data["blacklist"]:
            if username in old_entries:
                new_blacklist.append(old_entries[username])
            else:
                new_blacklist.append({
                    "username": username,
                    "reason": "Adicionado via extensão",
                    "date_added": today,
                    "last_checked": today,
                    "url": f"https://hevy.com/user/{username}"
                })
        save_json(BLACKLIST_PATH, {"blacklist": new_blacklist, "updated_at": today})

    if "frozen_list" in data:
        save_json(FROZEN_PATH, data["frozen_list"])

    if "hunterlist" in data:
        save_json(HUNTERLIST_PATH, {"hunterlist": data["hunterlist"], "updated_at": today})

    if "shapelist" in data:
        old_shape_data = load_json(SHAPELIST_PATH, {"shapelist": []})
        old_list = old_shape_data.get("shapelist", [])
        old_users = set(u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in old_list)
        
        new_list = data["shapelist"]
        save_json(SHAPELIST_PATH, {"shapelist": new_list, "updated_at": today})
        
        # Detecta novos usuários adicionados e dispara auto-análise imediata
        new_users = set(u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in new_list)
        added_users = new_users - old_users
        for added_user in added_users:
            if added_user:
                print(f"[⚡ Shape List] Novo atleta detectado via extensão: @{added_user}. Iniciando análise automática...")
                background_tasks.add_task(_run_shapelist_analyzer, added_user)

    if "saved_exercises" in data:
        raw_exercises = data["saved_exercises"] or []
        normalized_exercises = []
        seen_ids = set()
        for item in raw_exercises:
            if isinstance(item, str):
                ex_id = item.strip()
                if not ex_id or ex_id in seen_ids:
                    continue
                seen_ids.add(ex_id)
                normalized_exercises.append({
                    "id": ex_id,
                    "title": ex_id,
                    "url": f"https://hevy.com/exercise/{ex_id}",
                    "added_at": today,
                })
            elif isinstance(item, dict):
                ex_id = str(item.get("id") or "").strip()
                if not ex_id or ex_id in seen_ids:
                    continue
                seen_ids.add(ex_id)
                normalized_exercises.append({
                    "id": ex_id,
                    "title": str(item.get("title") or ex_id).strip(),
                    "url": str(item.get("url") or f"https://hevy.com/exercise/{ex_id}").strip(),
                    "added_at": str(item.get("added_at") or today),
                })
        save_json(SAVED_EXERCISES_PATH, {"saved_exercises": normalized_exercises, "updated_at": today})

    return {"ok": True}

@app.get("/api/exercises/saved")
def get_saved_exercises():
    return load_json(SAVED_EXERCISES_PATH, {"saved_exercises": [], "updated_at": None})

@app.post("/session")
@app.post("/api/session")
async def save_session_data(request: Request):
    data = await request.json()
    if not data.get("token"):
        return {"ok": False, "error": "Token ausente"}
    existing = load_json(SESSION_PATH, {})
    merged = {**existing, **{k: v for k, v in data.items() if v is not None}}
    save_json(SESSION_PATH, merged)
    return {"ok": True}

@app.post("/avatar")
@app.post("/api/avatar")
async def save_avatar(request: Request):
    try:
        data = await request.json()
        username = data.get("username")
        avatar = data.get("avatar")
        print(f"[*] Recebendo avatar para @{username}: {avatar[:50]}...")
        if username and avatar:
            avatars = load_json(AVATARS_PATH, {})
            avatars[username] = avatar
            save_json(AVATARS_PATH, avatars)
            return {"ok": True}
        return {"ok": False, "error": "Username ou avatar ausente"}
    except Exception as e:
        print(f"[!] Erro ao salvar avatar: {e}")
        return {"ok": False, "error": str(e)}

def _fetch_single_avatar(username: str):
    from scripts.avatar_sync import (
        get_token,
        get_headers,
        fetch_pic_via_public_api,
        fetch_pic_via_api,
        fetch_pic_via_web,
        is_valid_avatar_url,
    )
    pic = fetch_pic_via_public_api(username)
    if not pic:
        token = get_token()
        if token:
            headers = get_headers(token)
            pic = fetch_pic_via_api(username, headers)
            if pic == "TOKEN_EXPIRED":
                pic = None
    if not pic:
        pic = fetch_pic_via_web(username)
    return pic if is_valid_avatar_url(pic) else ""

@app.post("/api/avatar/refresh")
async def refresh_single_avatar(request: Request):
    try:
        data = await request.json()
        raw_username = (data.get("username") or "").strip().lstrip("@")
        if not raw_username:
            return {"ok": False, "error": "Username ausente"}

        pic = await asyncio.to_thread(_fetch_single_avatar, raw_username)
        avatars = load_json(AVATARS_PATH, {})
        # Preserva a chave original caso exista com outra capitalização
        matched_key = next((k for k in avatars.keys() if k.lower() == raw_username.lower()), raw_username)
        avatars[matched_key] = pic
        if matched_key != raw_username:
            avatars[raw_username] = pic
        save_json(AVATARS_PATH, avatars)

        return {
            "ok": True,
            "username": raw_username,
            "avatar": pic,
            "found": bool(pic),
        }
    except Exception as e:
        print(f"[!] Erro ao atualizar avatar de usuário único: {e}")
        return {"ok": False, "error": str(e)}

@app.get("/api/logs")
def get_logs():
    history_path = ROOT_DIR / "logs" / "history.json"
    if history_path.exists():
        with open(history_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"executions": []}

@app.get("/api/status/running")
def get_running_scripts():
    from scripts.safety_guard import get_circuit_breaker_status, get_smart_clean_lock
    return {
        "running": list(running_scripts),
        "running_since": dict(running_started_at),
        "smart_clean_lock": get_smart_clean_lock(),
        "circuit_breaker": get_circuit_breaker_status(),
    }

@app.get("/api/sdv-report")
def get_sdv_report_api(days: int = 7):
    from scripts.follow_tracker import get_sdv_report
    settings = load_json(SETTINGS_PATH, {})
    grace_days = settings.get("grace_days", 30)
    return {"ok": True, "report": get_sdv_report(days=days, grace_days=grace_days)}

@app.get("/api/engagement")
def get_engagement():
    engagement_path = ROOT_DIR / "data" / "engagement.json"
    if not engagement_path.exists():
        return {"ok": True, "empty": True, "engagement": None}
    data = load_json(engagement_path, None)
    return {"ok": True, "empty": not bool(data), "engagement": data}

@app.post("/api/engagement/sync")
async def sync_engagement():
    from scripts.engagement_sync import sync_engagement_now
    return await asyncio.to_thread(sync_engagement_now)

def run_script(script_name: str):
    started_ts = time.time()
    running_scripts.add(script_name)
    running_started_at[script_name] = started_ts
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)
    env["HEVY_RUN_START_TS"] = str(started_ts)
    try:
        subprocess.run([sys.executable, "-m", f"scripts.{script_name}"], cwd=str(ROOT_DIR), env=env, check=True)
    except Exception as e:
        print(f"Erro ao executar script {script_name}: {e}")
    finally:
        running_scripts.discard(script_name)
        running_started_at.pop(script_name, None)

def run_script_with_args(script_name: str, args: list):
    started_ts = time.time()
    running_scripts.add(script_name)
    running_started_at[script_name] = started_ts
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT_DIR)
    env["HEVY_RUN_START_TS"] = str(started_ts)
    try:
        subprocess.run([sys.executable, "-m", f"scripts.{script_name}"] + args, cwd=str(ROOT_DIR), env=env, check=True)
    except Exception as e:
        print(f"Erro ao executar script {script_name} com args {args}: {e}")
    finally:
        running_scripts.discard(script_name)
        running_started_at.pop(script_name, None)

@app.post("/api/actions/follow_workout")
async def trigger_follow_workout(request: Request, background_tasks: BackgroundTasks):
    data = await request.json()
    url = data.get("url")
    if not url:
        return {"error": "Missing URL"}
    
    script_name = "workout_follower"
    if script_name in running_scripts:
        return {"status": "already_running", "script": script_name}

    from scripts.safety_guard import get_circuit_breaker_status, get_smart_clean_lock
    if script_name in ("followers_manager", "hunter_engine", "unfollow_all"):
        cb = get_circuit_breaker_status()
        if cb["active"]:
            return {"status": "locked", "script": script_name, "reason": f"Disjuntor ativo: {cb['reason']}"}

    if script_name == "followers_manager":
        lock = get_smart_clean_lock()
        if lock["locked"]:
            return {"status": "locked", "script": script_name, "reason": lock["reason"]}

    background_tasks.add_task(run_script_with_args, script_name, [url])
    return {"status": "started", "script": script_name}

@app.on_event("startup")
def startup_event():
    print("[*] Server starting... Triggering automatic background tasks (Workouts Sync & Self Healing)")
    
    def run_startup_tasks():
        import time
        time.sleep(3)
        print("[*] Running Startup Task: workouts_manager...")
        run_script_with_args("workouts_manager", ["--auto"])
        from scripts.browser_bridge import load_session, validate_token
        sess = load_session()
        if sess and validate_token(sess.get("token")):
            print("[*] Running Startup Task: self_healing...")
            run_script("self_healing")
        else:
            print("[*] Startup self_healing adiado: token expirado (aguardando captura da extensão).")
        
    threading.Thread(target=run_startup_tasks, daemon=True).start()

@app.post("/api/actions/trigger/{script_name}")
async def trigger_action(script_name: str, request: Request, background_tasks: BackgroundTasks):
    valid_scripts = ["followers_manager", "hunter_engine", "self_healing", "avatar_sync", "workout_creator", "workout_template", "sync_followers", "workouts_manager", "unfollow_all"]
    if script_name not in valid_scripts:
        return {"error": "Invalid script"}
    
    if script_name in running_scripts:
        return {"status": "already_running", "script": script_name}

    from scripts.safety_guard import get_circuit_breaker_status, get_smart_clean_lock
    if script_name in ("followers_manager", "hunter_engine", "unfollow_all"):
        cb = get_circuit_breaker_status()
        if cb["active"]:
            return {"status": "locked", "script": script_name, "reason": f"Disjuntor ativo: {cb['reason']}"}

    if script_name == "followers_manager":
        lock = get_smart_clean_lock()
        if lock["locked"]:
            return {"status": "locked", "script": script_name, "reason": lock["reason"]}

    try:
        data = await request.json()
    except:
        data = {}

    if script_name == "workouts_manager":
        background_tasks.add_task(run_script_with_args, "workouts_manager", ["--auto"])
    elif script_name == "hunter_engine":
        mode = data.get("mode")
        if not mode:
            settings = load_json(SETTINGS_PATH, {})
            h_target = settings.get("hunter_target", "hunterlist")
            h_action = settings.get("hunter_action", "like_comment")
            if h_target == "hunterlist" and h_action == "like":
                mode = "likes_hunter"
            elif h_target == "feed" and h_action == "like":
                mode = "likes_feed"
            elif h_target == "feed" and h_action == "like_comment":
                mode = "feed_normal"
            else:
                mode = "normal"
        background_tasks.add_task(run_script_with_args, "hunter_engine", ["--mode", mode])
    elif script_name == "unfollow_all":
        limit = data.get("limit", 100)
        background_tasks.add_task(run_script_with_args, "unfollow_all", [str(limit)])
    else:
        background_tasks.add_task(run_script, script_name)
        
    return {"status": "started", "script": script_name, "mode": data.get("mode", "normal")}

class ClonadorPayload(BaseModel):
    target: str
    limit: int

@app.post("/api/actions/trigger_clonador")
def trigger_clonador(payload: ClonadorPayload, background_tasks: BackgroundTasks):
    script_name = "profile_follower"
    if script_name in running_scripts:
        return {"status": "already_running", "script": script_name}

    from scripts.safety_guard import get_circuit_breaker_status, get_smart_clean_lock
    if script_name in ("followers_manager", "hunter_engine", "unfollow_all"):
        cb = get_circuit_breaker_status()
        if cb["active"]:
            return {"status": "locked", "script": script_name, "reason": f"Disjuntor ativo: {cb['reason']}"}

    if script_name == "followers_manager":
        lock = get_smart_clean_lock()
        if lock["locked"]:
            return {"status": "locked", "script": script_name, "reason": lock["reason"]}

    background_tasks.add_task(run_script_with_args, script_name, [payload.target, str(payload.limit)])
    return {"status": "started", "script": script_name}

class UnfollowSelectedPayload(BaseModel):
    usernames: list[str]

def run_unfollow_selected(usernames: list[str]):
    # 1. Carregar Whitelist
    whitelist_raw = load_json(WHITELIST_PATH, {}).get("whitelist", [])
    whitelist_lower = {w.lower() for w in whitelist_raw if w}
    
    # Filtrar qualquer um que por acaso esteja na whitelist agora
    to_remove = [u for u in usernames if u.lower() not in whitelist_lower]
    if not to_remove:
        print("[*] Nenhum usuário para remover após filtragem da Whitelist.")
        return
    
    # 2. Obter token
    session = load_json(SESSION_PATH, {})
    token = session.get("token")
    if not token:
        print("[!] Token ausente para unfollow_selected.")
        return
    
    headers = {
        "authorization": f"Bearer {token}",
        "x-api-key": "shelobs_hevy_web",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json",
        "hevy-platform": "web"
    }
    
    # 3. Carregar lista de seguindo atual
    following_list = load_json(ROOT_DIR / "data" / "last_following.json", [])
    following_set = set(following_list)
    
    # 4. Inicializar motor de regras para o congelador
    from scripts.rules_engine import RulesEngine
    engine = RulesEngine()
    
    actions_log = []
    success_count = 0
    
    import requests
    import time
    import random
    
    for i, user in enumerate(to_remove, 1):
        print(f"[{i}/{len(to_remove)}] Removendo @{user} selecionado via Review...", end=" ", flush=True)
        time_now = datetime.now().strftime("%H:%M:%S")
        
        # Chamada de API Hevy para unfollow
        url = "https://api.hevyapp.com/unfollow"
        payload = {"username": user}
        success = False
        try:
            r = requests.post(url, json=payload, headers=headers, timeout=10)
            success = r.status_code in [200, 201, 204]
        except Exception as e:
            print(f"Erro ao tentar dar unfollow em @{user}: {e}")
            
        if success:
            print("OK!")
            success_count += 1
            actions_log.append({
                "user": user,
                "action": "UNFOLLOW",
                "status": "success",
                "time": time_now,
                "detail": "Removido via Review de Unfollow."
            })
            
            # Adiciona ao congelador
            engine.add_to_frozen(user)
            
            # Remove da lista local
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
        
    # Salvar a lista de seguindo atualizada no cache local
    try:
        save_json(ROOT_DIR / "data" / "last_following.json", following_list)
    except Exception as e:
        print(f"[!] Erro ao atualizar cache local: {e}")
        
    # Gravar log consolidado no histórico via log_writer
    from scripts.log_writer import write_log
    write_log(
        script="unfollow_review",
        stats={
            "following": len(following_list) + success_count,
            "unfollowed": success_count,
            "errors": len(to_remove) - success_count,
            "limit": len(to_remove)
        },
        actions=actions_log
    )

@app.post("/api/actions/unfollow_selected")
def trigger_unfollow_selected(payload: UnfollowSelectedPayload, background_tasks: BackgroundTasks):
    usernames = payload.usernames
    if not usernames:
        return {"error": "Nenhum usuário enviado"}
        
    script_name = "unfollow_review"
    if script_name in running_scripts:
        return {"status": "already_running", "script": script_name}

    from scripts.safety_guard import get_circuit_breaker_status, get_smart_clean_lock
    if script_name in ("followers_manager", "hunter_engine", "unfollow_all"):
        cb = get_circuit_breaker_status()
        if cb["active"]:
            return {"status": "locked", "script": script_name, "reason": f"Disjuntor ativo: {cb['reason']}"}

    if script_name == "followers_manager":
        lock = get_smart_clean_lock()
        if lock["locked"]:
            return {"status": "locked", "script": script_name, "reason": lock["reason"]}
        
    def run_task():
        running_scripts.add(script_name)
        try:
            run_unfollow_selected(usernames)
        except Exception as e:
            print(f"Erro no background task de unfollow_selected: {e}")
        finally:
            running_scripts.discard(script_name)
            
    background_tasks.add_task(run_task)
    return {"status": "started", "script": script_name}


@app.get("/api/workouts")
def get_workouts():
    output_dir = ROOT_DIR / "output"
    workouts_dict = {}
    if output_dir.exists():
        for file in output_dir.glob("*.json"):
            if "treinos" in file.name:
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            for workout in data:
                                w_id = workout.get("id")
                                if w_id:
                                    workouts_dict[w_id] = workout
                except:
                    pass
    
    # Converte para lista e ordena por data decrescente
    workouts = list(workouts_dict.values())
    workouts.sort(key=lambda x: x.get("start_time") or x.get("created_at") or "", reverse=True)
    
    return {"workouts": workouts}


# ─── FEED & DISCOVER ENDPOINTS ─────────────────────────────────────────────────

@app.get("/api/feed")
def get_feed(feed_type: str = "discover", limit: int = 30, offset: int = 0):
    """
    Retorna o feed de treinos EXCLUSIVO para usuários das LISTAS POSITIVAS
    (Whitelist, Hunterlist, Shapelist) e PRIORIZA posts que possuem foto/imagem.
    """
    session = load_json(SESSION_PATH, {})
    my_username = (session.get("username") or "").lower()
    avatars = load_json(AVATARS_PATH, {})
    
    # 1. Carrega estritamente as Listas Positivas e Negativas
    whitelist_raw  = load_json(WHITELIST_PATH, {}).get("whitelist", [])
    hunterlist_raw = load_json(HUNTERLIST_PATH, {}).get("hunterlist", [])
    shapelist_raw  = load_json(SHAPELIST_PATH, {}).get("shapelist", [])
    blacklist_raw  = load_json(BLACKLIST_PATH, {}).get("blacklist", [])

    whitelist_set  = {u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in whitelist_raw if u}
    hunterlist_set = {u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in hunterlist_raw if u}
    shapelist_set  = {u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in shapelist_raw if u}
    blacklist_set  = {u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in blacklist_raw if u}

    # Todas as listas positivas unificadas menos blacklist e NUNCA o próprio usuário (feed exclusivo de terceiros)
    positive_users = (whitelist_set | hunterlist_set | shapelist_set) - blacklist_set
    if my_username:
        positive_users.discard(my_username)

    # Filtro específico por aba/tipo dentro das positivas
    target_users = set(positive_users)
    if feed_type == "whitelist":
        target_users = (whitelist_set - blacklist_set)
    elif feed_type == "hunterlist":
        target_users = (hunterlist_set - blacklist_set)
    elif feed_type == "shapelist":
        target_users = (shapelist_set - blacklist_set)
    elif feed_type == "following":
        followings = {u.lower() if isinstance(u, str) else u.get("username", "").lower() for u in load_json(ROOT_DIR / "data" / "last_following.json", [])}
        target_users = (followings & positive_users)

    # Garante que o próprio usuário nunca apareça no feed social de atletas
    if my_username:
        target_users.discard(my_username)

    # 2. Carrega fontes de treinos locais do output e shapelist
    workouts_map = {}
    
    output_dir = ROOT_DIR / "output"
    if output_dir.exists():
        for file in output_dir.glob("*.json"):
            if "treinos" in file.name:
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        inferred_user = file.stem.split("_treinos")[0] if "_treinos" in file.stem else my_username
                        items = []
                        if isinstance(data, list):
                            items = data
                        elif isinstance(data, dict):
                            items = data.get("workouts_2026") or data.get("workouts") or []
                        for w in items:
                            wid = str(w.get("id") or w.get("workout_id") or "")
                            if wid:
                                if not w.get("username") and inferred_user:
                                    w["username"] = inferred_user
                                workouts_map[wid] = w
                except Exception:
                    pass

    shapelist_data_dir = ROOT_DIR / "data" / "shapelist"
    if shapelist_data_dir.exists():
        for file in shapelist_data_dir.glob("*.json"):
            try:
                with open(file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    inferred_user = file.stem.replace("_workouts", "").replace("_summary", "")
                    items = []
                    if isinstance(data, list):
                        items = data
                    elif isinstance(data, dict):
                        items = data.get("workouts") or []
                    for w in items:
                        wid = str(w.get("id") or w.get("workout_id") or "")
                        if wid:
                            if not w.get("username") and inferred_user:
                                w["username"] = inferred_user
                            workouts_map[wid] = w
            except Exception:
                pass

    # 3. Formata, normaliza e filtra ESTRITAMENTE para usuários das listas positivas
    formatted_workouts = []
    for wid, w in workouts_map.items():
        w_user = (w.get("username") or (w.get("user") or {}).get("username") or "").strip()
        if not w_user:
            continue
        
        w_user_lower = w_user.lower()

        # REQUISITO CRÍTICO: apenas perfis em listas positivas (e NUNCA o próprio usuário logado)
        if w_user_lower == my_username or w_user_lower not in target_users or w_user_lower in blacklist_set:
            continue

        # Normaliza exercícios
        raw_exercises = w.get("exercises") or []
        exercises_list = []
        total_sets = 0
        total_volume = 0
        
        for ex in raw_exercises:
            ex_title = ex.get("title") or ex.get("name") or ex.get("exercise_template_title") or "Exercício"
            sets_data = ex.get("sets") or []
            total_sets += len(sets_data)
            
            best_weight = 0
            best_reps = 0
            for s in sets_data:
                wt = s.get("weight_kg") or s.get("weight") or 0
                rp = s.get("reps") or 0
                if wt > best_weight:
                    best_weight = wt
                if rp > best_reps:
                    best_reps = rp
                total_volume += (wt * rp)
                
            exercises_list.append({
                "title": ex_title,
                "sets_count": len(sets_data),
                "best_weight_kg": best_weight,
                "best_reps": best_reps,
                "sets": sets_data[:5]
            })

        # Duração em minutos
        start_t = w.get("start_time") or w.get("created_at") or ""
        end_t   = w.get("end_time") or ""
        duration_min = 0
        if start_t and end_t:
            try:
                st = datetime.fromisoformat(start_t.replace("Z", "+00:00"))
                et = datetime.fromisoformat(end_t.replace("Z", "+00:00"))
                duration_min = max(0, int((et - st).total_seconds() / 60))
            except Exception:
                pass
        
        # Like status
        is_liked = w.get("is_liked_by_user", False)
        like_count = w.get("like_count") or w.get("likes_count") or len(w.get("likes") or [])

        # Detecção de Imagem/Foto do Post
        raw_media = w.get("media")
        media_url = None
        if isinstance(raw_media, list) and len(raw_media) > 0 and isinstance(raw_media[0], dict):
            media_url = raw_media[0].get("url")
        elif isinstance(raw_media, str) and raw_media.startswith("http"):
            media_url = raw_media

        raw_imgs = w.get("image_urls")
        img_from_urls = raw_imgs[0] if (isinstance(raw_imgs, list) and len(raw_imgs) > 0 and isinstance(raw_imgs[0], str)) else None

        preview_img = (
            w.get("preview_image")
            or w.get("image_url")
            or w.get("photo_url")
            or img_from_urls
            or media_url
            or None
        )
        has_image = bool(preview_img and isinstance(preview_img, str) and preview_img.strip().startswith("http"))

        # Badges das listas positivas em que o usuário se encontra
        in_lists = []
        if w_user_lower in whitelist_set: in_lists.append("whitelist")
        if w_user_lower in shapelist_set: in_lists.append("shapelist")
        if w_user_lower in hunterlist_set: in_lists.append("hunterlist")
        if w_user_lower == my_username: in_lists.append("self")

        formatted_workouts.append({
            "id": wid,
            "title": w.get("name") or w.get("title") or "Treino de Musculação",
            "description": w.get("description") or "",
            "username": w_user,
            "avatar": avatars.get(w_user) or (w.get("user") or {}).get("profile_pic") or "",
            "preview_image": preview_img if has_image else None,
            "has_image": has_image,
            "in_lists": in_lists,
            "start_time": start_t,
            "end_time": end_t,
            "duration_min": duration_min,
            "volume_kg": w.get("volume_kg") or w.get("total_volume_kg") or total_volume,
            "total_sets": total_sets,
            "exercises": exercises_list,
            "is_liked": is_liked,
            "like_count": like_count,
            "url": f"https://hevy.com/workout/{wid}"
        })

    # REQUISITO CRÍTICO: PRIORIZAR POSTS QUE POSSUEM IMAGEM/FOTO!
    # A ordenação coloca quem tem foto (1) no topo, desempatando pela data mais recente
    formatted_workouts.sort(
        key=lambda x: (1 if x.get("has_image") else 0, x.get("start_time") or ""),
        reverse=True
    )
    
    # Paginação
    paginated = formatted_workouts[offset : offset + limit]

    return {
        "feed_type": feed_type,
        "total": len(formatted_workouts),
        "total_with_images": sum(1 for w in formatted_workouts if w.get("has_image")),
        "offset": offset,
        "limit": limit,
        "workouts": paginated
    }

class LikePayload(BaseModel):
    workout_id: str
    action: str = "like" # "like" ou "unlike"

@app.post("/api/feed/like")
def like_feed_workout(payload: LikePayload):
    """Envia curtida para um treino no Hevy."""
    session = load_json(SESSION_PATH, {})
    token = session.get("token")
    if not token:
        return {"ok": False, "error": "Sessão não conectada"}

    headers = {
        "authorization": f"Bearer {token}",
        "x-api-key": "shelobs_hevy_web",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
        "accept": "application/json",
    }
    
    import requests
    url = f"https://api.hevyapp.com/workout/like/{payload.workout_id}"
    try:
        if payload.action == "unlike":
            r = requests.delete(url, headers=headers, timeout=8)
        else:
            r = requests.post(url, headers=headers, json={}, timeout=8)
            
        return {"ok": r.status_code in (200, 201, 204), "status_code": r.status_code}
    except Exception as e:
        return {"ok": False, "error": str(e)}



# ─── SHAPE LIST ENDPOINTS ──────────────────────────────────────────────────────

@app.get("/api/shapelist")
def get_shapelist():
    """Retorna a lista de usernames e os dossiês sumarizados de cada um."""
    data = load_json(SHAPELIST_PATH, {"shapelist": []})
    raw = data.get("shapelist", [])

    # Normaliza entradas (string ou dict)
    users = []
    for entry in raw:
        if isinstance(entry, str):
            users.append({"username": entry, "added_at": None})
        elif isinstance(entry, dict):
            users.append(entry)

    # Injeta dossiê sumarizado para cada usuário
    SHAPELIST_DATA.mkdir(parents=True, exist_ok=True)
    profiles = []
    for u in users:
        username = u.get("username", "")
        summary_path = SHAPELIST_DATA / f"{username}_summary.json"
        summary = load_json(summary_path, None)
        profiles.append({
            "username": username,
            "added_at": u.get("added_at"),
            "summary": summary,
        })

    return {"shapelist": profiles}


def _run_shapelist_analyzer(target_username=None):
    script_key = f"shapelist_analyzer_{target_username or 'all'}"
    if script_key in running_scripts:
        print(f"[*] {script_key} já está em execução.")
        return
    running_scripts.add(script_key)
    try:
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT_DIR)
        args = [sys.executable, "-m", "scripts.shapelist_analyzer"]
        if target_username:
            args += ["--username", target_username]
        subprocess.run(args, cwd=str(ROOT_DIR), env=env, check=True)
    except Exception as e:
        print(f"[!] Erro no shapelist_analyzer: {e}")
    finally:
        running_scripts.discard(script_key)


@app.post("/api/shapelist/update")
async def update_shapelist(request: Request, background_tasks: BackgroundTasks):
    """Adiciona ou remove um usuário da shapelist."""
    try:
        body = await request.json()
        action   = body.get("action")   # "add" ou "remove"
        username = (body.get("username") or "").strip().lstrip("@")

        if not username:
            return {"ok": False, "error": "Username não informado"}

        data = load_json(SHAPELIST_PATH, {"shapelist": []})
        shapelist = data.get("shapelist", [])

        # Normaliza para lista de strings
        usernames = []
        for entry in shapelist:
            if isinstance(entry, str):
                usernames.append(entry)
            elif isinstance(entry, dict):
                u = entry.get("username", "")
                if u:
                    usernames.append(u)

        if action == "add":
            if username in usernames:
                return {"ok": False, "error": "Usuário já está na Shape List"}
            usernames.append(username)
            # Dispara auto-análise imediata em background
            print(f"[⚡ Shape List] Adicionando @{username}. Iniciando análise automática...")
            background_tasks.add_task(_run_shapelist_analyzer, username)
        elif action == "remove":
            if username not in usernames:
                return {"ok": False, "error": "Usuário não encontrado na Shape List"}
            usernames.remove(username)
            # Remove dossiê local se existir
            summary_path = SHAPELIST_DATA / f"{username}_summary.json"
            if summary_path.exists():
                summary_path.unlink()
        else:
            return {"ok": False, "error": "Ação inválida. Use 'add' ou 'remove'"}

        save_json(SHAPELIST_PATH, {
            "shapelist": usernames,
            "updated_at": datetime.now().strftime("%Y-%m-%d")
        })
        return {"ok": True, "action": action, "username": username, "total": len(usernames)}

    except Exception as e:
        return {"ok": False, "error": str(e)}


@app.post("/api/shapelist/sync")
async def sync_shapelist(request: Request, background_tasks: BackgroundTasks):
    """
    Dispara a análise histórica em background.
    Se body tiver 'username', sincroniza apenas aquele perfil.
    Caso contrário, sincroniza toda a shapelist.
    """
    try:
        body = await request.json()
    except Exception:
        body = {}

    username = (body.get("username") or "").strip().lstrip("@") or None
    script_key = f"shapelist_analyzer_{username or 'all'}"

    if script_key in running_scripts:
        return {"status": "already_running", "script": script_key}

    background_tasks.add_task(_run_shapelist_analyzer, username)
    return {
        "status": "started",
        "script": script_key,
        "target": username or "all",
    }



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=7432)
