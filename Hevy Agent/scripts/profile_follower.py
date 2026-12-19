"""
Hevy Agent - Profile Followers (API Only)

Permite seguir uma quantidade aleatória dos seguidores de um perfil específico.
(Exemplo: seguir 200 pessoas aleatórias que seguem o 'cbum').
"""

import sys
import os
import random
import time
import json
import requests
from datetime import datetime, timezone, timedelta
from scripts.workout_follower import api_get, get_headers, save_log, get_my_username, get_following, follow_user, API_BASE
from scripts.log_writer import write_crash_log

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


def has_recent_workout(username, days=7):
    """Retorna True se o perfil público tiver pelo menos 1 treino nos últimos `days` dias."""
    url = f"{API_BASE}/public_user_profile/{username}"
    try:
        r = requests.get(
            url,
            headers={
                "x-api-key": "shelobs_hevy_web",
                "accept": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
            },
            timeout=6,
        )
        if r.status_code != 200:
            return False
        data = r.json()
        if not isinstance(data, dict) or data.get("private_profile") is True:
            return False
        lw = data.get("last_workout")
        if not isinstance(lw, dict):
            return False

        dt = None
        created = lw.get("created_at")
        if isinstance(created, str) and created:
            try:
                dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
            except ValueError:
                dt = None
        if dt is None:
            ts = lw.get("end_time") or lw.get("start_time")
            if isinstance(ts, (int, float)) and ts > 0:
                dt = datetime.fromtimestamp(ts, tz=timezone.utc)

        if dt is None:
            return False
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        return dt >= cutoff
    except Exception:
        return False


def get_profile_followers(target_username, headers):
    """Obtém os seguidores de um perfil usando o endpoint oficial da API Hevy."""
    print(f"[*] Carregando seguidores de @{target_username}...")
    followers = set()
    
    # O endpoint oficial /followers/{username} retorna a lista de seguidores
    data = api_get(
        f"{API_BASE}/followers/{target_username}",
        headers,
        "Profile Followers",
    )
    if data:
        items = data if isinstance(data, list) else data.get("data", [])
        for u in items:
            if isinstance(u, dict):
                # Pula contas privadas para evitar solicitações pendentes
                if u.get("profile_privacy") == "private" or u.get("is_private") is True:
                    continue
                un = u.get("username")
                if un:
                    followers.add(un.lower())
            elif isinstance(u, str):
                followers.add(u.lower())
                
    print(f"[OK] Encontrados {len(followers)} seguidores de @{target_username}.")
    return followers


def run_profile_follower(target_arg=None, limit_arg=None):
    if target_arg:
        target = target_arg.strip().replace("@", "")
    else:
        target = input("De qual perfil deseja seguir seguidores? (ex: cbum): ").strip().replace("@", "")
    
    if not target:
        return

    # Token via Playwright
    print("\n[*] Obtendo token via browser...")
    from scripts.browser_bridge import run_sync
    session = run_sync()
    if not session or not session.get("token"):
        print("[!] Não foi possível obter o token. Verifique o login no Hevy.")
        write_crash_log("profile_follower", "Token expirado ou ausente", "Abra o hevy.com no Chrome para renovar a sessão.")
        return

    token = session["token"]
    headers = get_headers(token)

    # Coleta os seguidores do perfil alvo
    all_users = get_profile_followers(target, headers)

    if not all_users:
        print(f"[!] @{target} não expõe seguidores na API do Hevy (lista privada/vazia).")
        from scripts.log_writer import write_log
        write_log(
            script="profile_follower",
            stats={"total": 0, "followed": 0, "errors": 1},
            actions=[{
                "user": target,
                "action": "SKIP",
                "status": "error",
                "time": time.strftime("%H:%M:%S"),
                "detail": f"@{target} oculta a lista de seguidores no Hevy (API retornou vazio). Use outro perfil público (ex: anthonygirgis, cbum) ou Seguir via Workout.",
            }],
        )
        return

    # Instancia as regras para filtrar blacklist e frozen
    from scripts.rules_engine import RulesEngine
    engine = RulesEngine()

    # Remove usuários bloqueados (Blacklist e Frozen vivos)
    all_users = {u for u in all_users if u not in engine.blacklist and not engine.is_frozen(u)}

    # Filtra com a nossa lista
    my_username = (session.get("username") or get_my_username(headers) or "").lower()
    if my_username:
        all_users.discard(my_username)

    following = get_following(my_username, headers) if my_username else set()

    candidates = sorted(all_users - following)
    already_following = sorted(all_users & following)

    print(f"[*] Já seguia   : {len(already_following)}")
    print(f"[*] Para seguir : {len(candidates)}")

    if not candidates:
        print("\n[OK] Você já segue todos os usuários extraídos.")
        # Registra log de execução para o dashboard (mesmo sem novos candidatos)
        save_log(f"followers_of_{target}", all_users, [], already_following, [], [], script_name="profile_follower")
        return
        
    print("\n" + "-"*40)
    if limit_arg is not None:
        limit_input = str(limit_arg)
    else:
        limit_input = input("Deseja seguir quantas pessoas NO MÁXIMO?\n(Deixe em branco para seguir TODOS extraídos): ").strip()
        
    max_follows = None
    if limit_input.isdigit():
        max_follows = int(limit_input)
        print(f"[*] Meta: até {max_follows} perfis ativos (com treino nos últimos 7 dias) entre {len(candidates)} candidatos...")
    else:
        print(f"[*] Analisando todos os {len(candidates)} candidatos (pulando inativos há +7 dias)...")
    random.shuffle(candidates)
    print("-" * 40)

    # ── Follow ──────────────────────────────────────────────────────────────
    print(f"\n{'='*60}")
    print("SEGUINDO USUÁRIOS ATIVOS (TREINO NOS ÚLTIMOS 7 DIAS)")
    print(f"{'='*60}")

    followed, requested, failed, skipped_inactive = [], [], [], 0

    for i, username in enumerate(candidates, 1):
        from scripts.safety_guard import is_circuit_breaker_active, human_delay
        cb_active, cb_reason = is_circuit_breaker_active()
        if cb_active:
            print(f"\n[⚡] Disjuntor ativo ({cb_reason}). Encerrando lote com segurança.")
            break

        if max_follows is not None and len(followed) >= max_follows:
            print(f"\n[OK] Meta de {max_follows} perfis seguidos atingida!")
            break

        print(f"[{i}/{len(candidates)}] @{username}...", end=" ", flush=True)
        if not has_recent_workout(username, days=7):
            print("(pulado: sem treino nos últimos 7 dias)")
            skipped_inactive += 1
            time.sleep(random.uniform(0.2, 0.5))
            continue

        status = follow_user(username, headers)

        if status == "followed":
            print("[OK]")
            followed.append(username)
            try:
                from scripts.follow_tracker import record_follow
                record_follow(username, source="clonador")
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
    print(f"[OK] Seguidos: {len(followed)}  |  Solicitados: {len(requested)}  |  Pulados (inativos >7d): {skipped_inactive}  |  Falhas: {len(failed)}")

    if followed:
        from scripts.safety_guard import record_follow_batch
        record_follow_batch("Clonador de Perfil", len(followed), lock_hours=48)

    save_log(f"followers_of_{target}", all_users, followed, already_following, requested, failed, script_name="profile_follower")

    # Dispara o alinhamento/auto-cura para consolidar os novos perfis seguidos no banco local
    print("\n[*] Iniciando alinhamento e sincronização automática das listas...")
    try:
        from scripts import self_healing
        self_healing.main()
    except Exception as eh:
        print(f"[!] Erro ao executar alinhamento automático: {eh}")


def main(target_arg=None, limit_arg=None):
    print("=" * 60)
    print("  HEVY AGENT - SEGUIDOR POR PERFIL (CLONADOR)")
    print("=" * 60)
    try:
        run_profile_follower(target_arg, limit_arg)
    except Exception as e:
        print(f"\n[CRASH] Erro na execução do Clonador de Perfil: {e}")
        write_crash_log("profile_follower", "Falha de Execução", str(e))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        target_param = sys.argv[1]
        limit_param = sys.argv[2] if len(sys.argv) > 2 else None
        main(target_param, limit_param)
    else:
        main()
