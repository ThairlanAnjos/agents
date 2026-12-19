import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from scripts.supabase_store import load_store, save_store

ROOT_DIR = Path(__file__).resolve().parent.parent
HISTORY_PATH = ROOT_DIR / "data" / "follow_history.json"
AVATARS_PATH = ROOT_DIR / "config" / "avatars.json"


def load_history() -> dict:
    return load_store("follow_history", HISTORY_PATH, {})


def save_history(history: dict):
    save_store("follow_history", HISTORY_PATH, history)


def bootstrap_legacy_if_needed(following_list: list[str], history: dict | None = None) -> dict:
    """Se o histórico ainda não existe, marca os atuais 'seguindo' como legacy=True."""
    if history is None:
        history = load_history()
    if not history and following_list:
        now = datetime.now().isoformat()
        for u in following_list:
            if not u:
                continue
            key = u.lower()
            history[key] = {
                "username": u,
                "followed_at": now,
                "source": "legacy",
                "legacy": True,
                "followed_back_at": None,
                "unfollowed_at": None,
            }
        save_history(history)
    return history


def record_follow(username: str, source: str = "manual"):
    """Registra que começamos a seguir `username` agora."""
    if not username:
        return
    history = load_history()
    key = username.lower()
    now = datetime.now().isoformat()
    existing = history.get(key)
    if not existing or existing.get("unfollowed_at") is not None:
        history[key] = {
            "username": username,
            "followed_at": now,
            "source": source,
            "legacy": False,
            "followed_back_at": None,
            "unfollowed_at": None,
        }
        save_history(history)


def record_unfollow(username: str):
    """Marca que demos unfollow em `username` agora."""
    if not username:
        return
    history = load_history()
    key = username.lower()
    if key in history and history[key].get("unfollowed_at") is None:
        history[key]["unfollowed_at"] = datetime.now().isoformat()
        save_history(history)


def sync_follow_state(following_list: list[str], followers_list: list[str]) -> dict:
    """
    Sincroniza o histórico com as listas atuais de seguindo e seguidores:
    - Novos em following_list -> adiciona com source='manual', legacy=False
    - Presentes em followers_list sem followed_back_at -> grava followed_back_at=now (SDV!)
    - Ausentes de following_list sem unfollowed_at -> grava unfollowed_at=now
    """
    history = load_history()
    history = bootstrap_legacy_if_needed(following_list, history)

    now = datetime.now().isoformat()
    following_map = {u.lower(): u for u in following_list if u}
    followers_lower = {u.lower() for u in followers_list if u}

    new_follows = 0
    new_sdv = 0
    unfollowed = 0

    for key, orig_name in following_map.items():
        entry = history.get(key)
        if not entry or entry.get("unfollowed_at") is not None:
            history[key] = {
                "username": orig_name,
                "followed_at": now,
                "source": "manual",
                "legacy": False,
                "followed_back_at": None,
                "unfollowed_at": None,
            }
            new_follows += 1

    for key in followers_lower:
        entry = history.get(key)
        if entry and entry.get("unfollowed_at") is None and entry.get("followed_back_at") is None:
            entry["followed_back_at"] = now
            new_sdv += 1

    for key, entry in history.items():
        if entry.get("unfollowed_at") is None and key not in following_map:
            entry["unfollowed_at"] = now
            unfollowed += 1

    save_history(history)
    return {"new_follows": new_follows, "new_sdv": new_sdv, "unfollowed": unfollowed}


def is_in_grace_period(username: str, grace_days: int = 30, history: dict | None = None) -> bool:
    """Retorna True se o perfil não for legacy e ainda estiver dentro da carência de `grace_days`."""
    if grace_days <= 0:
        return False
    if history is None:
        history = load_history()
    entry = history.get(username.lower())
    if not entry or entry.get("legacy") or entry.get("unfollowed_at") is not None:
        return False
    followed_at_str = entry.get("followed_at")
    if not followed_at_str:
        return False
    try:
        followed_at = datetime.fromisoformat(followed_at_str)
        return datetime.now() < followed_at + timedelta(days=grace_days)
    except (TypeError, ValueError):
        return False


def get_sdv_report(days: int = 7, grace_days: int = 30) -> dict:
    """Gera o relatório de quem seguiu de volta (SDV) nos últimos `days` dias."""
    history = load_history()
    avatars = load_store("avatars", AVATARS_PATH, {})
    now = datetime.now()
    cutoff = now - timedelta(days=days)

    recent_sdv = []
    pending_grace_count = 0
    total_tracked = 0
    total_sdv = 0

    for key, entry in history.items():
        if entry.get("legacy"):
            continue
        total_tracked += 1
        sdv_str = entry.get("followed_back_at")
        followed_str = entry.get("followed_at")

        if sdv_str:
            total_sdv += 1
            try:
                sdv_dt = datetime.fromisoformat(sdv_str)
                if sdv_dt >= cutoff:
                    days_to_sdv = None
                    if followed_str:
                        try:
                            days_to_sdv = max(0, (sdv_dt - datetime.fromisoformat(followed_str)).days)
                        except (TypeError, ValueError):
                            pass
                    orig = entry.get("username") or key
                    recent_sdv.append({
                        "username": orig,
                        "followed_at": followed_str,
                        "followed_back_at": sdv_str,
                        "days_to_sdv": days_to_sdv,
                        "source": entry.get("source", "manual"),
                        "avatar": avatars.get(orig) or avatars.get(key) or None,
                    })
            except (TypeError, ValueError):
                pass
        elif entry.get("unfollowed_at") is None and is_in_grace_period(key, grace_days, history):
            pending_grace_count += 1

    recent_sdv.sort(key=lambda x: x.get("followed_back_at") or "", reverse=True)
    sdv_rate = round((total_sdv / total_tracked) * 100, 1) if total_tracked > 0 else 0.0

    return {
        "days": days,
        "grace_days": grace_days,
        "recent_sdv": recent_sdv,
        "recent_sdv_count": len(recent_sdv),
        "pending_grace_count": pending_grace_count,
        "total_tracked": total_tracked,
        "total_sdv": total_sdv,
        "sdv_rate": sdv_rate,
    }
