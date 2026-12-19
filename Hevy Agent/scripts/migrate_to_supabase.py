"""
migrate_to_supabase.py — Migra todos os JSONs locais atuais do Hevy Agent para o Supabase.
Uso: python -m scripts.migrate_to_supabase
"""

import json
import sys
from pathlib import Path
from scripts.supabase_store import is_supabase_enabled, kv_set, dossier_set, log_insert, ROOT_DIR

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")


def _read_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"[!] Erro lendo {path.name}: {e}")
    return default


def main():
    if not is_supabase_enabled():
        print("[!] SUPABASE_URL ou SUPABASE_SERVICE_ROLE_KEY não configurados.")
        sys.exit(1)

    kv_mappings = [
        ("settings", ROOT_DIR / "config" / "settings.json", {}),
        ("session", ROOT_DIR / "config" / "session.json", {}),
        ("whitelist", ROOT_DIR / "config" / "whitelist.json", {"whitelist": []}),
        ("blacklist", ROOT_DIR / "config" / "blacklist.json", {"blacklist": []}),
        ("hunterlist", ROOT_DIR / "config" / "hunterlist.json", {"hunterlist": []}),
        ("shapelist", ROOT_DIR / "config" / "shapelist.json", {"shapelist": []}),
        ("avatars", ROOT_DIR / "config" / "avatars.json", {}),
        ("hunter_comments", ROOT_DIR / "config" / "hunter_comments.json", {}),
        ("frozen_list", ROOT_DIR / "data" / "frozen_list.json", {}),
        ("last_following", ROOT_DIR / "data" / "last_following.json", []),
        ("last_followers", ROOT_DIR / "data" / "last_followers.json", []),
        ("follow_history", ROOT_DIR / "data" / "follow_history.json", {}),
        ("hunter_interactions", ROOT_DIR / "data" / "hunter_interactions.json", {}),
        ("engagement", ROOT_DIR / "data" / "engagement.json", {}),
    ]

    print("=== MIGRANDO KV PARA SUPABASE ===")
    for key, path, default in kv_mappings:
        data = _read_json(path, default)
        ok = kv_set(key, data)
        size = len(data) if hasattr(data, "__len__") else 1
        print(f"  [{'OK' if ok else 'ERRO'}] {key} ({size} itens/chaves)")

    # Shapelist dossiers
    shapelist_dir = ROOT_DIR / "data" / "shapelist"
    if shapelist_dir.exists():
        print("\n=== MIGRANDO DOSSIÊS DA SHAPELIST ===")
        for f in sorted(shapelist_dir.glob("*_summary.json")):
            username = f.name.replace("_summary.json", "")
            data = _read_json(f, {})
            ok = dossier_set(username, data)
            print(f"  [{'OK' if ok else 'ERRO'}] @{username}")

    # Logs recentes (últimos 10)
    history_path = ROOT_DIR / "logs" / "history.json"
    if history_path.exists():
        print("\n=== MIGRANDO LOGS RECENTES ===")
        entries = _read_json(history_path, [])
        if isinstance(entries, list):
            for entry in reversed(entries[:10]):
                ok = log_insert(
                    script=entry.get("script", "unknown"),
                    status=entry.get("status", "ok"),
                    stats=entry.get("stats", {}),
                    actions=entry.get("actions", []),
                    duration_seconds=entry.get("duration_seconds"),
                    error=entry.get("error"),
                    finished_at=entry.get("timestamp"),
                )
                print(f"  [{'OK' if ok else 'ERRO'}] {entry.get('script')} ({entry.get('timestamp')})")

    print("\n[OK] Migração para o Supabase concluída!")


if __name__ == "__main__":
    main()
