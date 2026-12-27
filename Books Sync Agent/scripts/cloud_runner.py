"""
cloud_runner.py — Entrypoint unificado do Books Sync Agent (GitHub Actions & Local).

Modos:
  python -m scripts.cloud_runner sync_pending
  python -m scripts.cloud_runner sync_book --book-id BK-8
  python -m scripts.cloud_runner backfill_all
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from typing import Any

if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

from scripts.goodreads_worker import GoodreadsWorker
from scripts.hardcover_worker import (
    HardcoverClient,
    reconcile_removed_hardcover_books,
    sync_book_to_hardcover,
)
from scripts.skoob_worker import SkoobWorker
from scripts.supabase_store import (
    create_run,
    fetch_book_history,
    fetch_eligible_books,
    finish_run,
    get_settings,
)


def _needs_sync(
    book: dict[str, Any],
    history: list[dict[str, Any]],
    target: str,
    force_all: bool,
) -> bool:
    if force_all:
        return True
    book_sync = (book.get("external_sync") or {}).get(target) or {}
    if book_sync.get("status") != "synced":
        return True
    for entry in history:
        entry_sync = (entry.get("external_sync") or {}).get(target) or {}
        if entry_sync.get("status") != "synced":
            return True
    return False


def run_sync(
    mode: str,
    book_id: str | None = None,
    only_target: str | None = None,
) -> int:
    start_ts = time.time()
    triggered_by = "github_actions" if os.environ.get("GITHUB_ACTIONS") else "local"
    run_id = create_run(mode=mode, book_id=book_id, triggered_by=triggered_by)

    stats: dict[str, int] = {
        "books_processed": 0,
        "hardcover_synced": 0,
        "goodreads_synced": 0,
        "skoob_synced": 0,
        "errors": 0,
    }
    actions: list[dict[str, Any]] = []
    force_all = mode in ("backfill_all", "sync_book")

    gr_worker: GoodreadsWorker | None = None
    sk_worker: SkoobWorker | None = None

    try:
        settings = get_settings()
        targets_cfg = settings["targets"]
        teaser_template = settings["teaser_template"]

        do_hc = targets_cfg.get("hardcover", True) and (
            not only_target or only_target == "hardcover"
        )
        do_gr = targets_cfg.get("goodreads", True) and (
            not only_target or only_target == "goodreads"
        )
        do_sk = targets_cfg.get("skoob", True) and (
            not only_target or only_target == "skoob"
        )

        books = fetch_eligible_books(book_id=book_id)
        print(f"[*] Books Sync Agent ({mode}) — {len(books)} livros elegíveis (active/done).")

        hc_client: HardcoverClient | None = None
        if do_hc:
            try:
                hc_client = HardcoverClient()
                uid, uname = hc_client.verify_me()
                print(f"[*] Hardcover autenticado: @{uname} (id={uid})")
            except Exception as exc:
                print(f"[!] Hardcover indisponível: {exc}")
                stats["errors"] += 1
                actions.append(
                    {
                        "target": "hardcover",
                        "title": "Autenticação API",
                        "status": "error",
                        "detail": str(exc),
                    }
                )
                hc_client = None

        if do_gr:
            gr_worker = GoodreadsWorker()
            if gr_worker.is_configured():
                print("[*] Inicializando sessão Playwright do Goodreads...")
                gr_worker.start()
            else:
                print("[-] Goodreads sem sessão configurada (ignorado sem bloquear Hardcover).")
                gr_worker = None

        if do_sk:
            sk_worker = SkoobWorker()
            if sk_worker.is_configured():
                print("[*] Inicializando sessão Playwright do Skoob...")
                sk_worker.start()
            else:
                print("[-] Skoob sem sessão configurada (ignorado sem bloquear Hardcover).")
                sk_worker = None

        for book in books:
            b_id = book["id"]
            b_title = book.get("name") or b_id
            history = fetch_book_history(b_id)
            touched = False

            # 1. Hardcover (API GraphQL Oficial)
            if hc_client and _needs_sync(book, history, "hardcover", force_all):
                touched = True
                try:
                    res = sync_book_to_hardcover(
                        hc_client,
                        book,
                        history,
                        teaser_template=teaser_template,
                        is_backfill=(mode == "backfill_all"),
                    )
                    st = res.get("status", "ok")
                    if st == "synced":
                        stats["hardcover_synced"] += 1
                    elif st == "error":
                        stats["errors"] += 1
                    actions.append(
                        {
                            "book_id": b_id,
                            "title": b_title,
                            "target": "hardcover",
                            "status": st,
                            "detail": res.get("detail"),
                        }
                    )
                    print(f"  [HC] {b_id} ({b_title}): {st} — {res.get('detail')}")
                except Exception as exc:
                    stats["errors"] += 1
                    err_txt = str(exc)[:200]
                    actions.append(
                        {
                            "book_id": b_id,
                            "title": b_title,
                            "target": "hardcover",
                            "status": "error",
                            "detail": err_txt,
                        }
                    )
                    print(f"  [HC ERRO] {b_id} ({b_title}): {err_txt}")

            # 2. Goodreads (Worker Playwright)
            if gr_worker and _needs_sync(book, history, "goodreads", force_all):
                touched = True
                res = gr_worker.sync_book(book, history, teaser_template)
                st = res.get("status", "skipped")
                if st == "synced":
                    stats["goodreads_synced"] += 1
                elif st == "error":
                    stats["errors"] += 1
                if st != "skipped":
                    actions.append(
                        {
                            "book_id": b_id,
                            "title": b_title,
                            "target": "goodreads",
                            "status": st,
                            "detail": res.get("detail"),
                        }
                    )
                    print(f"  [GR] {b_id} ({b_title}): {st} — {res.get('detail')}")

            # 3. Skoob (Worker Playwright)
            if sk_worker and _needs_sync(book, history, "skoob", force_all):
                touched = True
                res = sk_worker.sync_book(book, history, teaser_template)
                st = res.get("status", "skipped")
                if st == "synced":
                    stats["skoob_synced"] += 1
                elif st == "error":
                    stats["errors"] += 1
                if st != "skipped":
                    actions.append(
                        {
                            "book_id": b_id,
                            "title": b_title,
                            "target": "skoob",
                            "status": st,
                            "detail": res.get("detail"),
                        }
                    )
                    print(f"  [SK] {b_id} ({b_title}): {st} — {res.get('detail')}")

            if touched:
                stats["books_processed"] += 1

        # Reconciliação de remoções (apenas em execução completa sem filtro de book_id único)
        if hc_client and not book_id:
            try:
                removed = reconcile_removed_hardcover_books(hc_client, books)
                for r_act in removed:
                    actions.append(r_act)
                    print(f"  [HC CLEANUP] {r_act['title']}: {r_act['detail']}")
            except Exception as exc:
                print(f"  [!] Falha na reconciliação de órfãos do Hardcover: {exc}")

        duration = time.time() - start_ts
        finish_run(
            run_id=run_id,
            status="completed",
            stats=stats,
            actions=actions,
            duration_seconds=duration,
        )
        print(
            f"\n[OK] Finalizado em {duration:.1f}s — "
            f"Processados: {stats['books_processed']} | "
            f"HC: {stats['hardcover_synced']} | "
            f"GR: {stats['goodreads_synced']} | "
            f"SK: {stats['skoob_synced']} | "
            f"Erros: {stats['errors']}"
        )
        return 0
    except Exception as fatal_exc:
        duration = time.time() - start_ts
        finish_run(
            run_id=run_id,
            status="error",
            stats=stats,
            actions=actions,
            duration_seconds=duration,
            error_message=str(fatal_exc)[:300],
        )
        print(f"[FATAL] {fatal_exc}")
        return 1
    finally:
        if gr_worker:
            gr_worker.close()
        if sk_worker:
            sk_worker.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Books Sync Agent Cloud Runner")
    parser.add_argument(
        "mode",
        choices=["sync_pending", "sync_book", "backfill_all"],
        default="sync_pending",
        nargs="?",
    )
    parser.add_argument("--book-id", default=None)
    parser.add_argument(
        "--target",
        choices=["hardcover", "goodreads", "skoob"],
        default=None,
    )
    args = parser.parse_args()
    sys.exit(
        run_sync(
            mode=args.mode,
            book_id=args.book_id or None,
            only_target=args.target or None,
        )
    )


if __name__ == "__main__":
    main()
