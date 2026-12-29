"""
supabase_store.py — Camada de persistência e regras de elegibilidade do Books Sync Agent.

Regras estritas de negócio (alinhadas com Life OS):
  1. Apenas livros com status 'active' (Lendo agora) e 'done' (Lidos) são sincronizados.
     Livros em 'queue' e 'dropped' são estritamente ignorados.
  2. O campo geral `books.notes` é 100% PRIVADO no Life OS (nunca enviado a plataformas externas).
  3. Comentários em `book_reading_history.comment` são públicos:
     - Eventos `progress` / `note` -> atualização/nota pública de leitura.
     - Eventos `finished` -> resenha pública, anexando o link canônico (`review_url`) quando presente.
"""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent

DEFAULT_SETTINGS: dict[str, Any] = {
    "targets": {
        "hardcover": True,
        "goodreads": True,
        "skoob": True,
    },
    "auto_dispatch": True,
    "website_url": "https://thairlananjos.com",
    "teaser_template": "Confira a resenha completa no meu site: {url}",
}


def _load_dotenv_if_present() -> None:
    candidates = [
        ROOT_DIR / ".env",
        ROOT_DIR / ".env.local",
        Path(r"D:\Pessoal\05 - Others\Projetos\Life OS\.env.local"),
    ]
    wanted = {
        "SUPABASE_URL",
        "NEXT_PUBLIC_SUPABASE_URL",
        "SUPABASE_SERVICE_ROLE_KEY",
        "HARDCOVER_API_TOKEN",
        "LIFEOS_MCP_SECRET",
    }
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
                if k in wanted and not os.environ.get(k):
                    os.environ[k] = v
        except Exception:
            pass


_load_dotenv_if_present()


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_supabase_config() -> tuple[str, str]:
    url = (
        os.environ.get("SUPABASE_URL")
        or os.environ.get("NEXT_PUBLIC_SUPABASE_URL")
        or ""
    ).rstrip("/")
    key = (os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or "").strip()
    return url, key


def _headers(extra: dict[str, str] | None = None) -> dict[str, str]:
    _, key = get_supabase_config()
    h = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if extra:
        h.update(extra)
    return h


def kv_get(key: str, default: Any = None) -> Any:
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return default
    try:
        r = requests.get(
            f"{url}/rest/v1/books_agent_kv",
            params={"key": f"eq.{key}", "select": "value"},
            headers=_headers(),
            timeout=20,
        )
        if r.status_code == 200:
            rows = r.json()
            if rows and isinstance(rows, list):
                return rows[0].get("value", default)
    except Exception as exc:
        print(f"[!] kv_get('{key}') falhou: {exc}")
    return default


def kv_set(key: str, value: Any) -> bool:
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return False
    try:
        r = requests.post(
            f"{url}/rest/v1/books_agent_kv",
            params={"on_conflict": "key"},
            headers=_headers({"Prefer": "resolution=merge-duplicates"}),
            json={"key": key, "value": value, "updated_at": now_iso()},
            timeout=20,
        )
        return r.status_code in (200, 201, 204)
    except Exception as exc:
        print(f"[!] kv_set('{key}') falhou: {exc}")
        return False


def get_settings() -> dict[str, Any]:
    raw = kv_get("settings", {}) or {}
    targets = raw.get("targets") if isinstance(raw.get("targets"), dict) else {}
    return {
        "targets": {
            "hardcover": bool(targets.get("hardcover", True)),
            "goodreads": bool(targets.get("goodreads", True)),
            "skoob": bool(targets.get("skoob", True)),
        },
        "auto_dispatch": bool(raw.get("auto_dispatch", True)),
        "website_url": str(
            raw.get("website_url") or DEFAULT_SETTINGS["website_url"]
        ).rstrip("/"),
        "teaser_template": str(
            raw.get("teaser_template") or DEFAULT_SETTINGS["teaser_template"]
        ).strip(),
    }


def create_run(mode: str, book_id: str | None = None, triggered_by: str = "cloud") -> str | None:
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return None
    try:
        r = requests.post(
            f"{url}/rest/v1/books_agent_runs",
            headers=_headers({"Prefer": "return=representation"}),
            json={
                "mode": mode,
                "status": "running",
                "book_id": book_id,
                "triggered_by": triggered_by,
                "started_at": now_iso(),
            },
            timeout=20,
        )
        if r.status_code in (200, 201):
            rows = r.json()
            if rows and isinstance(rows, list):
                return rows[0].get("id")
    except Exception as exc:
        print(f"[!] create_run falhou: {exc}")
    return None


def finish_run(
    run_id: str | None,
    status: str,
    stats: dict[str, Any],
    actions: list[dict[str, Any]],
    duration_seconds: float,
    error_message: str | None = None,
) -> None:
    if not run_id:
        return
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return
    try:
        requests.patch(
            f"{url}/rest/v1/books_agent_runs",
            params={"id": f"eq.{run_id}"},
            headers=_headers(),
            json={
                "status": status,
                "stats": stats,
                "actions": actions,
                "error_message": error_message,
                "finished_at": now_iso(),
                "duration_seconds": round(duration_seconds, 2),
            },
            timeout=20,
        )
    except Exception as exc:
        print(f"[!] finish_run falhou: {exc}")


# Seleciona explicitamente colunas de `books` EXCLUINDO `notes` para garantir por design
# que o campo privado `books.notes` jamais transite para fora do Life OS.
BOOK_SELECT_COLS = (
    "id,name,original_title,author,status,rating,progress,page_count,"
    "reading_year,started,finished,isbn,publisher,language,edition_format,"
    "publication_date,original_publication_year,amazon_link,goodreads_link,"
    "goodreads_id,skoob_link,skoob_id,review_url,hardcover_book_id,"
    "hardcover_edition_id,hardcover_slug,hardcover_user_book_id,external_sync"
)


def fetch_eligible_books(book_id: str | None = None) -> list[dict[str, Any]]:
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        raise RuntimeError("SUPABASE_URL / SUPABASE_SERVICE_ROLE_KEY ausentes.")

    params: dict[str, str] = {
        "select": BOOK_SELECT_COLS,
        "status": "in.(active,done)",
        "order": "last_edited.desc.nullslast",
    }
    if book_id:
        params["id"] = f"eq.{book_id}"

    r = requests.get(
        f"{url}/rest/v1/books",
        params=params,
        headers=_headers(),
        timeout=25,
    )
    r.raise_for_status()
    rows = r.json()
    return [
        b
        for b in (rows if isinstance(rows, list) else [])
        if str(b.get("status") or "").lower() in ("active", "done")
    ]


def fetch_book_history(book_id: str) -> list[dict[str, Any]]:
    url, _ = get_supabase_config()
    r = requests.get(
        f"{url}/rest/v1/book_reading_history",
        params={
            "select": "*",
            "book_id": f"eq.{book_id}",
            "order": "session_number.asc,event_date.asc.nullsfirst,created_at.asc",
        },
        headers=_headers(),
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    return data if isinstance(data, list) else []


def update_book_sync_state(
    book: dict[str, Any],
    target: str,
    sync_entry: dict[str, Any],
    extra_cols: dict[str, Any] | None = None,
) -> None:
    url, _ = get_supabase_config()
    ext = dict(book.get("external_sync") or {})
    ext[target] = sync_entry
    book["external_sync"] = ext

    payload: dict[str, Any] = {"external_sync": ext}
    if extra_cols:
        payload.update(extra_cols)
        book.update(extra_cols)

    r = requests.patch(
        f"{url}/rest/v1/books",
        params={"id": f"eq.{book['id']}"},
        headers=_headers(),
        json=payload,
        timeout=20,
    )
    r.raise_for_status()


def update_history_entries_sync_state(
    entries: list[dict[str, Any]],
    target: str,
    sync_entry: dict[str, Any],
) -> None:
    if not entries:
        return
    url, _ = get_supabase_config()
    ts = now_iso()
    for entry in entries:
        ext = dict(entry.get("external_sync") or {})
        ext[target] = sync_entry
        entry["external_sync"] = ext
        requests.patch(
            f"{url}/rest/v1/book_reading_history",
            params={"id": f"eq.{entry['id']}"},
            headers=_headers(),
            json={"external_sync": ext, "updated_at": ts},
            timeout=15,
        )


def normalize_iso_date(val: Any) -> str | None:
    if not val:
        return None
    s = str(val).strip().replace("/", "-")
    m = re.match(r"^(\d{4}-\d{2}-\d{2})", s)
    return m.group(1) if m else None


def resolve_public_review_markdown(
    book: dict[str, Any],
    history: list[dict[str, Any]],
    teaser_template: str,
) -> tuple[str | None, str | None]:
    """
    Constrói a resenha pública exclusivamente a partir do evento 'finished' em
    book_reading_history (`comment` + `review_url` / `book.review_url`).
    Nunca utiliza `books.notes` (100% privado).
    Retorna (review_markdown, reviewed_date).
    """
    finished_entries = [e for e in history if e.get("event_type") == "finished"]
    latest_finished = finished_entries[-1] if finished_entries else None

    comment = (
        str(latest_finished.get("comment") or "").strip()
        if latest_finished
        else ""
    )
    review_url = (
        str(
            (latest_finished.get("review_url") if latest_finished else None)
            or book.get("review_url")
            or ""
        ).strip()
    )
    reviewed_date = (
        normalize_iso_date(latest_finished.get("event_date"))
        if latest_finished
        else None
    ) or normalize_iso_date(book.get("finished"))

    parts: list[str] = []
    if comment:
        parts.append(comment)
    if review_url:
        hook = (
            teaser_template.replace("{url}", review_url)
            if "{url}" in teaser_template
            else f"{teaser_template} {review_url}"
        )
        if review_url not in comment:
            parts.append(hook.strip())

    if not parts:
        return None, reviewed_date
    return "\n\n".join(parts), reviewed_date


def upsert_inbox_reminder(
    reminder_id: str,
    title: str,
    description: str,
    set_name: str = "library",
    reminder_type: str = "reminder",
) -> bool:
    """Cria ou atualiza um alerta acionável na tabela `inbox_reminders` do Life OS."""
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return False
    ts = now_iso()
    try:
        r = requests.post(
            f"{url}/rest/v1/inbox_reminders",
            params={"on_conflict": "id"},
            headers=_headers({"Prefer": "resolution=merge-duplicates"}),
            json={
                "id": reminder_id,
                "title": title,
                "description": description,
                "date": ts[:10],
                "set": set_name,
                "type": reminder_type,
                "is_read": False,
                "created_at": ts,
            },
            timeout=20,
        )
        return r.status_code in (200, 201, 204)
    except Exception as exc:
        print(f"[!] upsert_inbox_reminder('{reminder_id}') falhou: {exc}")
        return False


def resolve_inbox_reminder(reminder_id: str) -> bool:
    """Marca um alerta de `inbox_reminders` como lido após a pendência ser resolvida."""
    url, key_secret = get_supabase_config()
    if not url or not key_secret:
        return False
    try:
        r = requests.patch(
            f"{url}/rest/v1/inbox_reminders",
            params={"id": f"eq.{reminder_id}"},
            headers=_headers(),
            json={"is_read": True},
            timeout=15,
        )
        return r.status_code in (200, 204)
    except Exception:
        return False
