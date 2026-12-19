"""
avatar_sync.py — Sincroniza fotos de perfil de todos os usuários (Seguindo, Whitelist e Hunterlist).

Estrategia:
  1. Tenta buscar via API web interna do Hevy (Bearer token + x-api-key)
  2. Se falhar, faz scraping da pagina publica do perfil no hevy.com
"""
import sys
import json
import time
import re
import requests
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

AVATARS_PATH    = ROOT / "config" / "avatars.json"
SESSION_PATH    = ROOT / "config" / "session.json"
WL_PATH         = ROOT / "config" / "whitelist.json"
HL_PATH         = ROOT / "config" / "hunterlist.json"
FOLLOWING_PATH  = ROOT / "data" / "last_following.json"

API_BASE = "https://api.hevyapp.com"
HEVY_WEB = "https://hevy.com"


def load_json(path, default):
    from scripts.supabase_store import load_store
    kv_map = {
        "avatars.json": "avatars",
        "session.json": "session",
        "whitelist.json": "whitelist",
        "hunterlist.json": "hunterlist",
        "last_following.json": "last_following",
    }
    if path.name in kv_map:
        return load_store(kv_map[path.name], path, default)
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return default


def get_usernames(path, key=None):
    data = load_json(path, [])
    if isinstance(data, dict) and key:
        items = data.get(key, [])
    else:
        items = data
    
    return [i if isinstance(i, str) else i.get("username", "") for i in items if i]


def get_token():
    session = load_json(SESSION_PATH, {})
    return session.get("token")


def get_headers(token):
    return {
        "authorization": f"Bearer {token}",
        "x-api-key": "shelobs_hevy_web",
        "accept": "application/json",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    }


def fetch_pic_via_public_api(username):
    url = f"{API_BASE}/public_user_profile/{username}"
    try:
        r = requests.get(
            url,
            headers={
                "x-api-key": "shelobs_hevy_web",
                "accept": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            },
            timeout=8,
        )
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, dict):
                return (
                    data.get("profile_pic")
                    or data.get("profile_pic_url")
                    or data.get("profilePic")
                    or data.get("avatar_url")
                )
    except Exception:
        pass
    return None


def fetch_pic_via_api(username, headers):
    endpoints = [
        f"{API_BASE}/public_user_profile/{username}",
        f"{API_BASE}/user_profile/{username}",
        f"{API_BASE}/users/{username}",
    ]
    for url in endpoints:
        try:
            r = requests.get(url, headers=headers, timeout=8)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list) and data:
                    data = data[0]
                if isinstance(data, dict):
                    return (
                        data.get("profile_pic")
                        or data.get("profile_pic_url")
                        or data.get("profilePic")
                        or data.get("image")
                        or data.get("avatar")
                        or data.get("avatar_url")
                    )
            elif r.status_code == 401:
                return "TOKEN_EXPIRED"
        except Exception:
            continue
    return None


def is_valid_avatar_url(url):
    if not url:
        return False
    low = url.lower()
    return not any(bad in low for bad in ("default", "placeholder", "preview-image", "og-image"))


def fetch_pic_via_web(username):
    url = f"{HEVY_WEB}/user/{username}"
    try:
        r = requests.get(url, timeout=10, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        })
        if r.status_code != 200:
            return None
        html = r.text
        img_match = re.search(r'<img[^>]*src="(https://[^"]*(?:cloudfront|cloudinary|profile-images)[^"]*)"', html)
        if img_match and is_valid_avatar_url(img_match.group(1)):
            return img_match.group(1)
        og_match = re.search(r'<meta\s+property="og:image"\s+content="([^"]+)"', html)
        if og_match and is_valid_avatar_url(og_match.group(1)):
            return og_match.group(1)
    except Exception:
        pass
    return None


def main():
    print("=" * 50)
    print("  Hevy Agent - Sincronizador de Fotos v2.0")
    print("=" * 50)

    avatars = load_json(AVATARS_PATH, {})
    
    # Carrega todas as listas
    wl = get_usernames(WL_PATH, "whitelist")
    hl = get_usernames(HL_PATH, "hunterlist")
    fl = get_usernames(FOLLOWING_PATH)

    users_to_check = set(wl + hl + fl)
    # Filtra quem ainda não tem avatar, quem tem avatar vazio ou quem salvou preview-image (card OG)
    missing = [u for u in users_to_check if u and (u not in avatars or not is_valid_avatar_url(avatars[u]))]

    if not missing:
        print("[OK] Todos os perfis já possuem fotos sincronizadas!")
        return

    print(f"[*] Total de perfis na base: {len(users_to_check)}")
    print(f"[*] Perfis precisando de sincronização: {len(missing)}")

    # Aumentamos o limite para processar mais gente por vez, mas mantemos o delay
    limit = 50 
    batch = missing[:limit]
    print(f"[*] Iniciando lote de {len(batch)} perfis...\n")

    token = get_token()
    headers = get_headers(token) if token else None
    api_available = False

    if headers:
        print("[*] Validando token...", end=" ", flush=True)
        try:
            check = requests.get(f"{API_BASE}/users/current", headers=headers, timeout=5)
            if check.status_code == 200:
                print("OK!")
                api_available = True
            else:
                print(f"inválido (HTTP {check.status_code})")
        except: print("erro de conexão")

    success = 0
    for i, u in enumerate(batch):
        print(f"  > @{u} ({i+1}/{len(batch)})...", end=" ", flush=True)
        pic = fetch_pic_via_public_api(u)
        if not pic and api_available and headers:
            pic = fetch_pic_via_api(u, headers)
            if pic == "TOKEN_EXPIRED":
                api_available = False
                pic = None
        
        if not pic:
            pic = fetch_pic_via_web(u)

        if pic:
            avatars[u] = pic
            print("OK!")
            success += 1
        else:
            avatars[u] = "" 
            print("-- sem foto.")
        
        # Salva a cada 5 para não perder progresso se travar
        if (i + 1) % 5 == 0:
            from scripts.supabase_store import save_store
            save_store("avatars", AVATARS_PATH, avatars)

        time.sleep(0.5) # Delay reduzido mas seguro

    from scripts.supabase_store import save_store
    save_store("avatars", AVATARS_PATH, avatars)

    try:
        from scripts.log_writer import write_log
        write_log(
            script="avatar_sync",
            stats={"verificados": len(batch), "novas_fotos": success},
            actions=[]
        )
    except Exception:
        pass

    print(f"\n[OK] Lote finalizado: {success} fotos novas salvas.")
    if len(missing) > limit:
        print(f"[*] Restam {len(missing) - limit} perfis. Rode novamente para continuar.")
    print("=" * 50)

if __name__ == "__main__":
    main()
