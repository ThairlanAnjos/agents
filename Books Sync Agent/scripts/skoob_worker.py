"""
skoob_worker.py — Worker Playwright headless para sincronização Life OS -> Skoob.

Carrega `session_skoob` (storage_state do Playwright) a partir do cofre `books_agent_kv` no Supabase.
Se a sessão não estiver configurada, retorna 'skipped' sem bloquear o Hardcover.
"""

from __future__ import annotations

import re
import urllib.parse
from typing import Any

from scripts.supabase_store import (
    kv_get,
    kv_set,
    now_iso,
    resolve_public_review_markdown,
    update_book_sync_state,
    update_history_entries_sync_state,
)


def _extract_skoob_id(book: dict[str, Any]) -> str | None:
    if book.get("skoob_id"):
        return str(book["skoob_id"]).strip()
    link = str(book.get("skoob_link") or "")
    m_pt = re.search(r"/pt/book/(\d+)", link)
    if m_pt:
        return m_pt.group(1)
    m = re.search(r"-(\d+)(?:ed\d+)?\.html", link)
    if m:
        return m.group(1)
    m2 = re.search(r"/livro/(\d+)", link)
    return m2.group(1) if m2 else None


class SkoobWorker:
    def __init__(self) -> None:
        self.session_doc = kv_get("session_skoob", None)
        self._playwright = None
        self._browser = None
        self._context = None
        self._session_invalid = False

    def is_configured(self) -> bool:
        if not isinstance(self.session_doc, dict):
            return False
        st = self.session_doc.get("storage_state")
        cookies = st.get("cookies") if isinstance(st, dict) else None
        return bool(cookies and len(cookies) > 0)

    def start(self) -> bool:
        if not self.is_configured():
            return False
        from playwright.sync_api import sync_playwright

        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch(headless=True)
        self._context = self._browser.new_context(
            storage_state=self.session_doc["storage_state"],
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
        )
        page = self._context.new_page()
        try:
            page.goto("https://www.skoob.com.br/", wait_until="domcontentloaded", timeout=30000)
            html = page.content()
            if "/login" in page.url or ("Entrar" in html and "/usuario/" not in html and "Sair" not in html):
                self._mark_session_error("Sessão Skoob expirada. Atualize os cookies em /agents/books/settings.")
                self._session_invalid = True
                return False
            if self.session_doc.get("last_error"):
                self.session_doc["last_error"] = None
                self.session_doc["last_verified_at"] = now_iso()
                kv_set("session_skoob", self.session_doc)
            return True
        finally:
            page.close()

    def _mark_session_error(self, message: str) -> None:
        if isinstance(self.session_doc, dict):
            self.session_doc["last_error"] = message
            self.session_doc["updated_at"] = now_iso()
            kv_set("session_skoob", self.session_doc)

    def close(self) -> None:
        try:
            if self._context:
                self._context.close()
            if self._browser:
                self._browser.close()
            if self._playwright:
                self._playwright.stop()
        except Exception:
            pass

    def sync_book(
        self,
        book: dict[str, Any],
        history: list[dict[str, Any]],
        teaser_template: str,
    ) -> dict[str, Any]:
        if not self.is_configured():
            return {"status": "skipped", "detail": "Sessão Skoob não configurada"}
        if self._session_invalid or not self._context:
            return {"status": "error", "detail": "Sessão Skoob expirada"}

        status_lower = str(book.get("status") or "").lower()
        if status_lower not in ("active", "done"):
            return {"status": "skipped", "detail": "Status fora do escopo"}

        authors_joined = " ".join(str(a) for a in (book.get("author") or [])).lower()
        if "augusto cury" in authors_joined:
            return {"status": "skipped", "detail": "Autor bloqueado (Augusto Cury)"}

        page = self._context.new_page()
        try:
            skoob_link = str(book.get("skoob_link") or "").strip()
            skoob_id = _extract_skoob_id(book)

            if skoob_id and not skoob_link:
                target_url = f"https://www.skoob.com.br/pt/book/{skoob_id}"
            elif skoob_link:
                target_url = skoob_link
            else:
                q = str(book.get("isbn") or book.get("name") or "").strip()
                search_url = (
                    f"https://www.skoob.com.br/livro/lista/busca:{urllib.parse.quote(q)}/tipo:geral"
                )
                page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                first_book = page.locator("a[href*='/livro/'], div.box_lista_busca_vertical a").first
                if first_book.count() == 0:
                    err = "Livro não encontrado na busca do Skoob"
                    update_book_sync_state(
                        book,
                        "skoob",
                        {"status": "error", "error": err, "syncedAt": now_iso()},
                    )
                    return {"status": "error", "detail": err}
                href = first_book.get_attribute("href") or ""
                target_url = urllib.parse.urljoin("https://www.skoob.com.br", href)
                m = re.search(r"-(\d+)(?:ed\d+)?\.html", target_url)
                if m:
                    skoob_id = m.group(1)

            page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
            if "/login" in page.url:
                self._mark_session_error("Sessão Skoob expirada durante atualização.")
                self._session_invalid = True
                return {"status": "error", "detail": "Sessão expirada"}

            # No Skoob: 1 = Lido ('done'), 2 = Lendo ('active')
            shelf_text = "Lido" if status_lower == "done" else "Lendo"
            shelf_trigger = page.locator(
                "button:has-text('Adicionar'), button:has-text('Estante'), div.menu-livro-estante a, a.btn-estante"
            ).first
            if shelf_trigger.count() > 0:
                shelf_trigger.click(timeout=6000)
                opt = page.locator(
                    f"a:has-text('{shelf_text}'), li:has-text('{shelf_text}'), button:has-text('{shelf_text}')"
                ).first
                if opt.count() > 0:
                    opt.click(timeout=6000)
                    page.wait_for_timeout(1200)

            # Resenha pública se concluído e com comentário/link canônico
            review_md, _ = resolve_public_review_markdown(book, history, teaser_template)
            if status_lower == "done" and review_md:
                resenha_btn = page.locator("a:has-text('Escrever resenha'), a[href*='/resenha/']").first
                if resenha_btn.count() > 0:
                    resenha_btn.click(timeout=6000)
                    page.wait_for_load_state("domcontentloaded", timeout=15000)
                    ta = page.locator("textarea[name*='resenha'], textarea").first
                    if ta.count() > 0:
                        ta.fill(review_md)
                        sub = page.locator("button[type='submit'], input[type='submit']").first
                        if sub.count() > 0:
                            sub.click(timeout=6000)
                            page.wait_for_timeout(1200)

            sync_record = {
                "status": "synced",
                "syncedAt": now_iso(),
                "externalId": skoob_id,
                "externalUrl": target_url,
            }
            extra: dict[str, Any] = {"skoob_link": target_url}
            if skoob_id:
                extra["skoob_id"] = skoob_id

            update_book_sync_state(book, "skoob", sync_record, extra_cols=extra)
            update_history_entries_sync_state(history, "skoob", sync_record)
            return {
                "status": "synced",
                "detail": f"{shelf_text} -> Skoob #{skoob_id or 'ok'}",
            }
        except Exception as exc:
            err = f"Playwright Skoob: {str(exc)[:180]}"
            update_book_sync_state(
                book,
                "skoob",
                {"status": "error", "error": err, "syncedAt": now_iso()},
            )
            return {"status": "error", "detail": err}
        finally:
            page.close()
