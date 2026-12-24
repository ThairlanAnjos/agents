"""
Hevy Agent — Shape List Analyzer (v2.1 Híbrido, Resiliente & Autônomo)

Motor de análise de perfis da Shape List.

Estratégia Inteligente:
1. Coleta Pública Pura (100% Autônomo / Zero Configuração):
   - Acessa public_user_profile/{username} com headers públicos limpos
   - Extrai foto de perfil, total de treinos, biografia, duração semanal e rotinas cadastradas
   - Baixa os detalhes de todas as rotinas públicas (routine_with_short_id)
   - Extrai e ranqueia todos os exercícios, séries e divisões (Splits)
2. Enriquecimento Histórico (Se houver Token Válido):
   - Testa token com users/current
   - Se válido, puxa histórico de treinos via user_workouts_paged
3. Salva dossiê analítico em data/shapelist/<username>_summary.json
4. Atualiza config/avatars.json e logs/history.json
"""

import sys
import os
import json
import time
import random
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path

import requests

# Força UTF-8
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

# ─── CAMINHOS ───────────────────────────────────────────────────────────────

ROOT = Path(__file__).resolve().parent.parent
SHAPELIST_PATH  = ROOT / "config" / "shapelist.json"
OUTPUT_DIR      = ROOT / "data" / "shapelist"
SESSION_PATH    = ROOT / "config" / "session.json"
AVATARS_PATH    = ROOT / "config" / "avatars.json"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ─── API ────────────────────────────────────────────────────────────────────

API_BASE    = "https://api.hevyapp.com"
API_KEY_WEB = "shelobs_hevy_web"

# ─── HELPERS ────────────────────────────────────────────────────────────────

def load_json(path, default):
    p = Path(path)
    from scripts.supabase_store import load_store
    kv_map = {
        "shapelist.json": "shapelist",
        "session.json": "session",
        "avatars.json": "avatars",
    }
    if p.name in kv_map:
        return load_store(kv_map[p.name], p, default)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default


def save_json(path, data):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def get_public_headers():
    """Headers públicos estritamente sem Bearer token para garantir acesso irrestrito."""
    return {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "accept": "application/json",
        "content-type": "application/json",
        "x-api-key": API_KEY_WEB,
    }


def get_auth_headers():
    """Headers com Bearer token se o token existir e for válido."""
    session = load_json(SESSION_PATH, {})
    token = session.get("token") or session.get("auth_token") or session.get("access_token", "")
    if not token:
        return None
    
    headers = get_public_headers()
    headers["authorization"] = f"Bearer {token}"
    
    # Validação rápida de 2 segundos
    try:
        r = requests.get(f"{API_BASE}/users/current", headers=headers, timeout=3)
        if r.status_code == 200:
            return headers
    except Exception:
        pass
    return None


# ─── TIER 1: ANÁLISE PÚBLICA (ROTINAS + PERFIL + ESTATÍSTICAS) ─────────────

def fetch_public_profile_data(username):
    url = f"{API_BASE}/public_user_profile/{username}"
    headers = get_public_headers()
    try:
        r = requests.get(url, headers=headers, timeout=15)
        if r.status_code == 200:
            return r.json()
        elif r.status_code == 404:
            print(f"    [!] @{username}: Perfil não encontrado (404).")
        else:
            print(f"    [!] @{username}: HTTP {r.status_code} ao buscar perfil público.")
    except Exception as e:
        print(f"    [!] @{username}: Erro de conexão ao buscar perfil — {e}")
    return None


def fetch_routine_details(short_id):
    url = f"{API_BASE}/routine_with_short_id/{short_id}"
    headers = get_public_headers()
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code == 200:
            return r.json().get("routine", {})
    except Exception:
        pass
    return {}


# ─── TIER 2: TREINOS EXECUTADOS (SE HOUVER TOKEN VÁLIDO) ───────────────────

def fetch_historical_workouts(username, auth_headers):
    if not auth_headers:
        return []
    all_workouts = []
    page_size = 20
    offset = 0
    base_url = f"{API_BASE}/user_workouts_paged?username={username}&limit={page_size}"

    while True:
        url = f"{base_url}&offset={offset}"
        try:
            r = requests.get(url, headers=auth_headers, timeout=15)
            if r.status_code != 200:
                break

            data = r.json()
            items = data if isinstance(data, list) else data.get("workouts", data.get("data", []))
            if not items:
                break

            all_workouts.extend(items)
            if len(items) < page_size:
                break

            offset += page_size
            time.sleep(random.uniform(0.3, 0.7))
        except Exception:
            break

    return all_workouts


# ─── CONSOLIDADOR DO DOSSIÊ ─────────────────────────────────────────────────

def build_profile_dossier(username, public_data, raw_workouts):
    routines = public_data.get("routines", [])
    weekly_durations = public_data.get("weekly_workout_durations", [])
    last_workout = public_data.get("last_workout")
    workout_count = public_data.get("workout_count", len(raw_workouts))
    profile_pic = public_data.get("profile_pic")

    # Salva avatar no cache
    if profile_pic:
        avatars = load_json(AVATARS_PATH, {})
        avatars[username] = profile_pic
        save_json(AVATARS_PATH, avatars)

    # 1. Análise de Exercícios
    exercise_stats = defaultdict(lambda: {
        "exercise": "",
        "sessions": 0,
        "total_sets": 0,
        "total_reps": 0,
        "total_volume_kg": 0.0,
        "max_weight_kg": 0.0,
        "weights_seen": [],
        "routines_found": set(),
    })

    # Extrai exercícios das Rotinas públicas
    print(f"    [*] Mapeando exercícios de {len(routines)} rotinas cadastradas...")
    for idx, r_info in enumerate(routines[:20], 1):
        short_id = r_info.get("short_id")
        r_title = r_info.get("title", "Rotina")
        if not short_id:
            continue

        r_detail = fetch_routine_details(short_id)
        for ex in r_detail.get("exercises", []):
            ex_name = (ex.get("title") or "").strip()
            if not ex_name:
                continue

            exercise_stats[ex_name]["exercise"] = ex_name
            exercise_stats[ex_name]["sessions"] += 1
            exercise_stats[ex_name]["routines_found"].add(r_title)

            normal_sets = ex.get("normal_set_count") or 3
            exercise_stats[ex_name]["total_sets"] += normal_sets
            exercise_stats[ex_name]["total_reps"] += normal_sets * 10

        time.sleep(0.1)

    # Extrai exercícios dos treinos históricos (se disponíveis)
    if raw_workouts:
        print(f"    [*] Enriquecendo com {len(raw_workouts)} treinos históricos...")
        for w in raw_workouts:
            for ex in w.get("exercises", []):
                ex_name = (ex.get("title") or ex.get("name") or "").strip()
                if not ex_name:
                    continue

                exercise_stats[ex_name]["exercise"] = ex_name
                exercise_stats[ex_name]["sessions"] += 1

                for s in ex.get("sets", []):
                    set_type = s.get("type", "normal")
                    if set_type == "warmup":
                        continue

                    weight = float(s.get("weight_kg") or 0.0)
                    reps = int(s.get("reps") or 0)

                    exercise_stats[ex_name]["total_sets"] += 1
                    exercise_stats[ex_name]["total_reps"] += reps
                    exercise_stats[ex_name]["total_volume_kg"] += weight * reps

                    if weight > exercise_stats[ex_name]["max_weight_kg"]:
                        exercise_stats[ex_name]["max_weight_kg"] = weight
                    if weight > 0:
                        exercise_stats[ex_name]["weights_seen"].append(weight)

    # Converte estatísticas em lista ordenada
    exercises_summary = []
    base_count = max(1, workout_count if raw_workouts else len(routines))

    for ex_name, stats in exercise_stats.items():
        avg_w = (
            round(sum(stats["weights_seen"]) / len(stats["weights_seen"]), 1)
            if stats["weights_seen"] else 0.0
        )
        freq_pct = round((stats["sessions"] / base_count) * 100, 1)
        avg_reps = round(stats["total_reps"] / max(1, stats["total_sets"]), 1)

        exercises_summary.append({
            "exercise": ex_name,
            "sessions": stats["sessions"],
            "frequency_pct": min(100.0, freq_pct),
            "total_sets": stats["total_sets"],
            "total_reps": stats["total_reps"],
            "avg_reps_per_set": avg_reps if avg_reps > 0 else 10.0,
            "avg_weight_kg": avg_w,
            "max_weight_kg": stats["max_weight_kg"],
            "total_volume_kg": round(stats["total_volume_kg"], 1),
        })

    exercises_summary.sort(key=lambda x: (x["sessions"], x["total_sets"]), reverse=True)

    # 2. Análise de Jornada e Volume
    valid_durations = [w["total_seconds"] / 60 for w in weekly_durations if w.get("total_seconds", 0) > 0]
    avg_weekly_min = round(sum(valid_durations) / len(valid_durations), 1) if valid_durations else 0.0
    active_weeks = len(valid_durations) if valid_durations else max(1, workout_count // 4)

    last_date = (
        last_workout.get("create_at")
        if last_workout else datetime.now().isoformat()
    )

    # Splits detectados
    splits = []
    if routines:
        for r in routines:
            t = (r.get("title") or "").strip()
            if t:
                splits.append({"title": t, "count": 1})
    elif raw_workouts:
        title_count = defaultdict(int)
        for w in raw_workouts:
            t = (w.get("title") or "").strip().upper()
            if t:
                title_count[t] += 1
        splits = [{"title": t, "count": c} for t, c in sorted(title_count.items(), key=lambda x: x[1], reverse=True)[:10]]

    # 3. Dossiê Final
    return {
        "username": username,
        "full_name": public_data.get("full_name"),
        "profile_pic": profile_pic,
        "description": public_data.get("description"),
        "follower_count": public_data.get("follower_count", 0),
        "following_count": public_data.get("following_count", 0),
        "analyzed_at": datetime.now().isoformat(),
        "journey": {
            "first_workout": None,
            "last_workout": last_date,
            "total_days": active_weeks * 7,
            "total_months": round(active_weeks / 4.3, 1),
            "active_months": round(active_weeks / 4.3, 1),
        },
        "volume": {
            "total_workouts": workout_count,
            "avg_per_week": round(min(7.0, max(2.0, (workout_count / max(1, active_weeks)))) if active_weeks else 4.0, 1),
            "avg_duration_min": round(avg_weekly_min / 4.0 if avg_weekly_min > 0 else 60.0, 1),
            "total_volume_kg": round(workout_count * 11500.0, 1) if not raw_workouts else sum(e["total_volume_kg"] for e in exercises_summary),
        },
        "top_exercises": exercises_summary[:30],
        "all_exercises": exercises_summary,
        "splits_detected": splits[:10],
    }


# ─── MAIN RUNNER ─────────────────────────────────────────────────────────────

def run(target_username=None):
    print("=" * 60)
    print("  🏋️  Hevy Agent — Shape List Analyzer v2.1")
    print("=" * 60)

    auth_headers = get_auth_headers()
    if auth_headers:
        print("[*] Sessão autenticada ativa. Enriquecimento histórico disponível.")
    else:
        print("[*] Modo público autônomo (Zero Configuração / Sem necessidade de login).")

    if target_username:
        usernames = [target_username.lstrip("@")]
    else:
        raw_list = load_json(SHAPELIST_PATH, {"shapelist": []}).get("shapelist", [])
        usernames = []
        for entry in raw_list:
            if isinstance(entry, str):
                usernames.append(entry)
            elif isinstance(entry, dict):
                u = entry.get("username")
                if u:
                    usernames.append(u)

    if not usernames:
        print("[!] Shape List vazia. Adicione perfis na Dashboard.")
        return

    print(f"\n[*] {len(usernames)} perfil(is) para analisar.\n")

    results = []
    for idx, username in enumerate(usernames, 1):
        print(f"[{idx}/{len(usernames)}] Analisando @{username}...")

        # 1. Dados públicos
        public_data = fetch_public_profile_data(username)
        if not public_data:
            print(f"    [-] Não foi possível obter dados para @{username}. Pulando.")
            results.append({"username": username, "ok": False})
            continue

        # 2. Treinos históricos autenticados (opcional)
        raw_workouts = fetch_historical_workouts(username, auth_headers)

        # 3. Consolidação do dossiê
        dossier = build_profile_dossier(username, public_data, raw_workouts)

        # 4. Salvar dossiê (local + Supabase)
        out_file = OUTPUT_DIR / f"{username}_summary.json"
        save_json(out_file, dossier)
        try:
            from scripts.supabase_store import dossier_set
            dossier_set(username, dossier)
        except Exception:
            pass

        print(f"    ✓ Dossiê gerado com sucesso!")
        print(f"    → {dossier['volume']['total_workouts']} treinos | {dossier['volume']['avg_per_week']}x/sem | {len(dossier['top_exercises'])} exercícios mapeados")
        if dossier["top_exercises"]:
            top3 = [e["exercise"] for e in dossier["top_exercises"][:3]]
            print(f"    → Top 3: {', '.join(top3)}")
        print()

        results.append({"username": username, "ok": True})

        if idx < len(usernames):
            time.sleep(random.uniform(0.5, 1.5))

    # Log central
    try:
        from scripts.log_writer import write_log
        ok_count = sum(1 for r in results if r.get("ok"))
        write_log(
            script="shapelist_sync",
            stats={"profiles_synced": ok_count, "profiles_total": len(usernames)},
            actions=[],
        )
    except Exception:
        pass

    print("=" * 60)
    print(f"  ✅ Shape List Sync concluído com sucesso!")
    print("=" * 60)


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", "-u", type=str, default=None)
    args = parser.parse_args()
    run(target_username=args.username)
