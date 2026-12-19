"""
Hevy Agent — Safety Guard & Human Pacing

Centraliza travas de segurança e ritmo humano:
1. Circuit Breaker (Disjuntor): pausa o sistema por 30–60 min em HTTP 429 persistente ou 401/403.
2. Trava Cruzada Follow -> Smart Clean: bloqueia limpeza por 48h após lote de follows.
3. Janela de horário humano (07:00–21:00) e pausas aleatórias.
4. Limites máximos humanos por sessão.
"""

import json
import os
import random
import time
from datetime import datetime, timedelta
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
COOLDOWNS_PATH = ROOT_DIR / "data" / "system_cooldowns.json"

DEFAULT_ACTIVE_START_HOUR = 7
DEFAULT_ACTIVE_END_HOUR = 21
DEFAULT_FOLLOW_LOCK_HOURS = 48
DEFAULT_CIRCUIT_BREAKER_MINUTES = 45


def _load_cooldowns() -> dict:
    if COOLDOWNS_PATH.exists():
        try:
            with open(COOLDOWNS_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (IOError, json.JSONDecodeError):
            pass
    return {}


def _save_cooldowns(data: dict) -> None:
    os.makedirs(COOLDOWNS_PATH.parent, exist_ok=True)
    with open(COOLDOWNS_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def trip_circuit_breaker(reason: str, minutes: int = DEFAULT_CIRCUIT_BREAKER_MINUTES, requires_reauth: bool = False) -> dict:
    """Ativa o disjuntor global para interromper o lote e evitar bloqueios."""
    now = datetime.now()
    until = now + timedelta(minutes=minutes)
    data = _load_cooldowns()
    cb = {
        "active": True,
        "reason": reason,
        "tripped_at": now.isoformat(),
        "until": until.isoformat(),
        "requires_reauth": requires_reauth,
    }
    data["circuit_breaker"] = cb
    _save_cooldowns(data)
    return cb


def clear_circuit_breaker() -> None:
    """Limpa o estado do disjuntor global."""
    data = _load_cooldowns()
    if "circuit_breaker" in data:
        data.pop("circuit_breaker", None)
        _save_cooldowns(data)


def get_circuit_breaker_status() -> dict:
    """Retorna o estado atual do disjuntor global."""
    data = _load_cooldowns()
    cb = data.get("circuit_breaker")
    if not isinstance(cb, dict) or not cb.get("active"):
        return {"active": False, "reason": "", "until": None, "remaining_minutes": 0, "requires_reauth": False}

    until_str = cb.get("until")
    requires_reauth = bool(cb.get("requires_reauth", False))
    try:
        until_dt = datetime.fromisoformat(until_str)
    except Exception:
        return {"active": False, "reason": "", "until": None, "remaining_minutes": 0, "requires_reauth": False}

    now = datetime.now()
    if now >= until_dt and not requires_reauth:
        clear_circuit_breaker()
        return {"active": False, "reason": "", "until": None, "remaining_minutes": 0, "requires_reauth": False}

    remaining_min = max(1, int((until_dt - now).total_seconds() // 60) + 1) if now < until_dt else 0
    return {
        "active": True,
        "reason": cb.get("reason", "Disjuntor de segurança ativo"),
        "until": until_str,
        "remaining_minutes": remaining_min,
        "requires_reauth": requires_reauth,
    }


def is_circuit_breaker_active() -> tuple[bool, str]:
    status = get_circuit_breaker_status()
    if status["active"]:
        return True, status["reason"]
    return False, ""


def record_follow_batch(source: str, count: int, lock_hours: int = DEFAULT_FOLLOW_LOCK_HOURS) -> dict:
    """Registra um lote de follows e ativa a janela de respiro para o Smart Clean."""
    if count <= 0:
        return get_smart_clean_lock()

    now = datetime.now()
    unlock_at = now + timedelta(hours=lock_hours)
    data = _load_cooldowns()
    data["smart_clean_lock"] = {
        "source": source,
        "followed_count": count,
        "locked_at": now.isoformat(),
        "unlock_at": unlock_at.isoformat(),
        "lock_hours": lock_hours,
    }
    _save_cooldowns(data)
    return get_smart_clean_lock()


def get_smart_clean_lock() -> dict:
    """Retorna se o Smart Clean está bloqueado aguardando retorno pós-Follow."""
    data = _load_cooldowns()
    lock = data.get("smart_clean_lock")
    if not isinstance(lock, dict) or not lock.get("unlock_at"):
        return {
            "locked": False,
            "unlock_at": None,
            "remaining_hours": 0,
            "remaining_minutes": 0,
            "reason": "",
            "source": "",
        }

    try:
        unlock_dt = datetime.fromisoformat(lock["unlock_at"])
    except Exception:
        return {
            "locked": False,
            "unlock_at": None,
            "remaining_hours": 0,
            "remaining_minutes": 0,
            "reason": "",
            "source": "",
        }

    now = datetime.now()
    if now >= unlock_dt:
        return {
            "locked": False,
            "unlock_at": None,
            "remaining_hours": 0,
            "remaining_minutes": 0,
            "reason": "",
            "source": lock.get("source", ""),
        }

    remaining_secs = int((unlock_dt - now).total_seconds())
    remaining_hours = remaining_secs // 3600
    remaining_minutes = (remaining_secs % 3600) // 60
    source = lock.get("source", "follow")
    reason = (
        f"Aguardando janela de retorno pós-Follow ({source}) — "
        f"libera em {remaining_hours}h{remaining_minutes:02d}m."
    )
    return {
        "locked": True,
        "unlock_at": lock["unlock_at"],
        "remaining_hours": remaining_hours,
        "remaining_minutes": remaining_minutes,
        "reason": reason,
        "source": source,
    }


def is_within_active_window(start_hour: int = DEFAULT_ACTIVE_START_HOUR, end_hour: int = DEFAULT_ACTIVE_END_HOUR) -> bool:
    """Retorna True se o horário atual estiver dentro da janela humana (ex: 07h–21h)."""
    hour = datetime.now().hour
    return start_hour <= hour < end_hour


def human_session_cap(configured_limit: int, min_cap: int = 15, max_cap: int = 25) -> int:
    """Limita o lote a um teto humano aleatório por sessão."""
    sampled = random.randint(min_cap, max_cap)
    if configured_limit and configured_limit > 0:
        return min(int(configured_limit), sampled)
    return sampled


def human_delay(
    min_s: float = 2.0,
    max_s: float = 5.0,
    long_pause_chance: float = 0.12,
    long_min: float = 40.0,
    long_max: float = 95.0,
) -> float:
    """Executa uma pausa aleatória, inserindo respiros longos ocasionais."""
    if random.random() < long_pause_chance:
        pause = random.uniform(long_min, long_max)
        print(f"    [☕] Respiro humano aleatório ({int(pause)}s)...")
        time.sleep(pause)
        return pause
    pause = random.uniform(min_s, max_s)
    time.sleep(pause)
    return pause
