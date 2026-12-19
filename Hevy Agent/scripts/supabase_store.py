"""
supabase_store.py — Camada de persistência unificada do Hevy Agent (Supabase REST + fallback local).

Usa `requests` direto contra o PostgREST do Supabase (sem dependências pesadas).
Variáveis de ambiente suportadas:
  - SUPABASE_URL (ou NEXT_PUBLIC_SUPABASE_URL)
  - SUPABASE_SERVICE_ROLE_KEY
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
import requests

ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present():
    """Carrega .env local (Hevy Agent ou Life OS) apenas se as env vars ainda não estiverem setadas."""
    if os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_ROLE_KEY"):
        return
    candidates = [
        ROOT_DIR / ".env",
        ROOT_DIR / ".env.local",
        Path(r"D:\Pessoal\05 - Others\Projetos\Life OS\.env.local"),
    ]
    for env_path in candidates:
        if not env_path.exists():
            continue
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k in ("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY") and not os.environ.get(k):
                    os.environ[k] = v
        except Exception:
            pass


_load_dotenv_if_present()


def get_supabase_config():
    url = (os.environ.get("SUPABASE_URL") or os.environ.get("NEXT_PUBLIC_SUPABASE_URL") or "").rstrip("/")
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or ""
    return url, key


def is_supabase_enabled() -> bool:
    url, key = get_supabase_config()
    return bool(url and key)


def _headers(extra: dict | None = None) -> dict:
    _, key = get_supabase_config()
    h = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if extra:
        h.update(extra)
    return h


def kv_get(key: str, default=None):
    """Lê uma chave JSONB da tabela `hevy_kv`."""
    if not is_supabase_enabled():
        return default
    url, _ = get_supabase_config()
    try:
        r = requests.get(
            f"{url}/rest/v1/hevy_kv",
            params={"key": f"eq.{key}", "select": "value"},
            headers=_headers(),
            timeout=15,
        )
        if r.status_code == 200:
            rows = r.json()
            if rows and isinstance(rows, list):
                return rows[0].get("value", default)
    except Exception as e:
        print(f"[!] Supabase kv_get('{key}') falhou: {e}")
    return default


def kv_set(key: str, value) -> bool:
    """Grava (upsert) uma chave JSONB na tabela `hevy_kv`."""
    if not is_supabase_enabled():
        return False
    url, _ = get_supabase_config()
    payload = {
        "key": key,
        "value": value,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        r = requests.post(
            f"{url}/rest/v1/hevy_kv",
            headers=_headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
            json=payload,
            timeout=20,
        )
        return r.status_code in (200, 201, 204)
    except Exception as e:
        print(f"[!] Supabase kv_set('{key}') falhou: {e}")
        return False


def dossier_set(username: str, data: dict) -> bool:
    if not is_supabase_enabled():
        return False
    url, _ = get_supabase_config()
    payload = {
        "username": username.lower(),
        "data": data,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        r = requests.post(
            f"{url}/rest/v1/hevy_shapelist_dossiers",
            headers=_headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
            json=payload,
            timeout=20,
        )
        return r.status_code in (200, 201, 204)
    except Exception as e:
        print(f"[!] Supabase dossier_set('{username}') falhou: {e}")
        return False


def log_insert(script: str, status: str, stats: dict, actions: list, duration_seconds: float | None = None, error: str | None = None, finished_at: str | None = None) -> bool:
    """Insere um log de execução em `hevy_logs` e mantém apenas os 10 mais recentes."""
    if not is_supabase_enabled():
        return False
    url, _ = get_supabase_config()
    payload = {
        "script": script,
        "status": status,
        "stats": stats or {},
        "actions": actions or [],
        "duration_seconds": duration_seconds,
        "error": error,
        "finished_at": finished_at or datetime.now(timezone.utc).isoformat(),
    }
    try:
        r = requests.post(
            f"{url}/rest/v1/hevy_logs",
            headers=_headers({"Prefer": "return=minimal"}),
            json=payload,
            timeout=15,
        )
        if r.status_code in (200, 201, 204):
            _trim_logs(limit=10)
            return True
    except Exception as e:
        print(f"[!] Supabase log_insert('{script}') falhou: {e}")
    return False


def _trim_logs(limit: int = 10):
    """Mantém apenas os últimos `limit` logs em `hevy_logs`."""
    url, _ = get_supabase_config()
    try:
        r = requests.get(
            f"{url}/rest/v1/hevy_logs",
            params={"select": "id", "order": "created_at.desc", "offset": str(limit)},
            headers=_headers(),
            timeout=10,
        )
        if r.status_code == 200:
            old_ids = [row["id"] for row in r.json() if "id" in row]
            if old_ids:
                ids_csv = ",".join(old_ids)
                requests.delete(
                    f"{url}/rest/v1/hevy_logs",
                    params={"id": f"in.({ids_csv})"},
                    headers=_headers(),
                    timeout=10,
                )
    except Exception:
        pass


def set_run_status(script: str, status: str, github_run_id: str | None = None) -> bool:
    """Atualiza estado de execução de um script em `hevy_runs` ('running' | 'idle')."""
    if not is_supabase_enabled():
        return False
    url, _ = get_supabase_config()
    now = datetime.now(timezone.utc).isoformat()
    payload = {
        "script": script,
        "status": status,
        "started_at": now if status == "running" else None,
        "updated_at": now,
        "github_run_id": github_run_id or os.environ.get("GITHUB_RUN_ID"),
    }
    try:
        r = requests.post(
            f"{url}/rest/v1/hevy_runs",
            headers=_headers({"Prefer": "resolution=merge-duplicates,return=minimal"}),
            json=payload,
            timeout=10,
        )
        return r.status_code in (200, 201, 204)
    except Exception:
        return False


def load_store(kv_key: str, local_path: str | Path, default):
    """Lê do Supabase se habilitado (com fallback para arquivo local)."""
    if is_supabase_enabled():
        val = kv_get(kv_key, None)
        if val is not None:
            return val
    p = Path(local_path)
    if not p.is_absolute():
        p = ROOT_DIR / p
    if p.exists():
        try:
            with open(p, "r", encoding="utf-8") as f:
                return json.load(f)
        except (IOError, json.JSONDecodeError):
            pass
    return default


def save_store(kv_key: str, local_path: str | Path, data) -> bool:
    """Grava no Supabase (se habilitado) e também atualiza o arquivo local em dev."""
    ok_sb = kv_set(kv_key, data) if is_supabase_enabled() else False
    p = Path(local_path)
    if not p.is_absolute():
        p = ROOT_DIR / p
    try:
        os.makedirs(p.parent, exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return ok_sb
