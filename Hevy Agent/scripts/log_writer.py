"""
Hevy Agent — Log Writer Centralizado

Todas as escritas de log passam por aqui, acumulando em um único arquivo:
  logs/history.json

Estrutura do history.json:
{
  "executions": [
    {
      "id":        "2026-04-10_00-00-00",
      "script":    "followers_manager" | "workout_follower" | ...,
      "timestamp": "2026-04-10T00:00:00",
      "stats":     { ... },
      "actions":   [ {"user", "action", "status", "time"}, ... ]
    },
    ...
  ]
}
"""

import json
import os
import time
from datetime import datetime
from pathlib import Path
from scripts.supabase_store import log_insert, set_run_status

LOGS_DIR     = Path(__file__).parent.parent / "logs"
HISTORY_FILE = LOGS_DIR / "history.json"


def _ts() -> str:
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def _load_history() -> list:
    """Lê o histórico existente ou retorna lista vazia."""
    if HISTORY_FILE.exists():
        try:
            data = json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
            return data.get("executions", [])
        except Exception:
            pass
    return []


MAX_HISTORY_ENTRIES = 10


def _save_history(executions: list) -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    trimmed = executions[-MAX_HISTORY_ENTRIES:]
    HISTORY_FILE.write_text(
        json.dumps({"executions": trimmed}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _get_duration_seconds() -> float | None:
    raw = os.environ.get("HEVY_RUN_START_TS")
    if not raw:
        return None
    try:
        return round(max(0.0, time.time() - float(raw)), 1)
    except (TypeError, ValueError):
        return None


def write_log(script: str, stats: dict, actions: list) -> None:
    """
    Acumula uma entrada de log no history.json centralizado.

    :param script:  Nome do script (ex: 'followers_manager', 'workout_follower')
    :param stats:   Dict com métricas resumidas da execução
    :param actions: Lista de dicts com as ações realizadas
    """
    ts = _ts()
    duration_seconds = _get_duration_seconds()
    entry = {
        "id":        ts,
        "script":    script,
        "timestamp": datetime.now().isoformat(),
        "stats":     stats,
        "actions":   actions,
    }
    if duration_seconds is not None:
        entry["duration_seconds"] = duration_seconds

    executions = _load_history()
    executions.append(entry)
    _save_history(executions)

    log_insert(
        script=script,
        status="ok",
        stats=stats,
        actions=actions,
        duration_seconds=duration_seconds,
        finished_at=entry["timestamp"],
    )
    set_run_status(script, "idle")

    print(f"[OK] Log registrado em history.json + Supabase ({ts})")


def write_crash_log(script: str, reason: str, details: str = "") -> None:
    """
    Registra uma falha crítica que impediu o script de rodar completamente.
    Mostra o card vermelho no Dashboard.
    """
    ts = _ts()
    entry = {
        "id":        ts,
        "script":    script,
        "timestamp": datetime.now().isoformat(),
        "stats":     {
            "total": 0,
            "errors": 1,
            "crash": True
        },
        "actions":   [{
            "user": "SISTEMA",
            "action": "CRASH",
            "status": "error",
            "time": datetime.now().strftime("%H:%M:%S"),
            "detail": f"{reason} - {details}" if details else reason
        }],
    }

    executions = _load_history()
    executions.append(entry)
    _save_history(executions)

    log_insert(
        script=script,
        status="error",
        stats=entry["stats"],
        actions=entry["actions"],
        duration_seconds=_get_duration_seconds(),
        error=f"{reason} - {details}" if details else reason,
        finished_at=entry["timestamp"],
    )
    set_run_status(script, "idle")

    print(f"[CRASH] Falha registrada em history.json + Supabase: {reason}")


def list_logs(script_filter: str = None) -> list:
    """Retorna execuções em ordem decrescente de data."""
    executions = _load_history()
    if script_filter:
        executions = [e for e in executions if e.get("script") == script_filter]
    return sorted(executions, key=lambda e: e.get("timestamp", ""), reverse=True)
