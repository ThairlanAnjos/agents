"""
goodreads_worker.py — Worker Playwright headless para sincronização Life OS -> Goodreads.

Carrega `session_goodreads` (storage_state do Playwright) a partir do cofre `books_agent_kv` no Supabase.
Se a sessão não estiver configurada, retorna 'skipped' sem bloquear o Hardcover.
Se os cookies expirarem, grava `last_error` em `session_goodreads` para alerta no painel `/agents/books`.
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


def _extract_goodreads_id(book: dict[str, Any]) -> str | None:
    if book.get("goodreads_id"):
        return str(book["goodreads_id"]).strip()
    link = str(book.get("goodreads_link") or "")
    m = re.search(r"/book/show/(\d+)", link)
    return m.group(1) if m else None


class GoodreadsWorker:
    def __init__(self) -> None:
        self.session_doc = kv_get("session_goodreads", None)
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
            page.goto("https://www.goodreads.com/", wait_until="domcontentloaded", timeout=30000)
            html = page.content()
            if "/user/sign_in" in page.url or (
                "Sign In" in html and "siteHeader__personal" not in html and "HeaderPersonalNav" not in html
            ):
                self._mark_session_error("Sessão Goodreads expirada. Atualize os cookies em /agents/books/settings.")
                self._session_invalid = True
                return False
            # Limpa erro anterior se autenticado com sucesso
            if self.session_doc.get("last_error"):
                self.session_doc["last_error"] = None
                self.session_doc["last_verified_at"] = now_iso()
                kv_set("session_goodreads", self.session_doc)
            return True
        finally:
            page.close()

    def _mark_session_error(self, message: str) -> None:
        if isinstance(self.session_doc, dict):
            self.session_doc["last_error"] = message
            self.session_doc["updated_at"] = now_iso()
            kv_set("session_goodreads", self.session_doc)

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
            return {"status": "skipped", "detail": "Sessão Goodreads não configurada"}
        if self._session_invalid or not self._context:
            return {"status": "error", "detail": "Sessão Goodreads expirada"}

        status_lower = str(book.get("status") or "").lower()
        if status_lower not in ("active", "done"):
            return {"status": "skipped", "detail": "Status fora do escopo"}

        authors_joined = " ".join(str(a) for a in (book.get("author") or [])).lower()
        if "augusto cury" in authors_joined:
            return {"status": "skipped", "detail": "Autor bloqueado (Augusto Cury)"}

        page = self._context.new_page()
        try:
            gr_id = _extract_goodreads_id(book)
            if gr_id:
                target_url = f"https://www.goodreads.com/book/show/{gr_id}"
            else:
                q = str(book.get("isbn") or book.get("name") or "").strip()
                search_url = f"https://www.goodreads.com/search?q={urllib.parse.quote(q)}"
                page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
                first_link = page.locator("a.bookTitle").first
                if first_link.count() == 0:
                    err = "Livro não localizado na busca do Goodreads"
                    update_book_sync_state(
                        book,
                        "goodreads",
                        {"status": "error", "error": err, "syncedAt": now_iso()},
                    )
                    return {"status": "error", "detail": err}
                href = first_link.get_attribute("href") or ""
                m = re.search(r"/book/show/(\d+)", href)
                gr_id = m.group(1) if m else None
                target_url = urllib.parse.urljoin("https://www.goodreads.com", href)

            page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
            if "/user/sign_in" in page.url:
                self._mark_session_error("Sessão Goodreads expirada durante atualização.")
                self._session_invalid = True
                return {"status": "error", "detail": "Sessão expirada"}

            shelf_label = "Read" if status_lower == "done" else "Currently Reading"

            # Abre seletor de prateleira (BookActions moderna do Goodreads)
            shelf_btn = page.locator(
                "button[aria-label*='Tap to choose a shelf'], "
                "button.Button--wtr, "
                "div.BookActions button"
            ).first
            if shelf_btn.count() > 0:
                shelf_btn.click(timeout=8000)
                opt = page.locator(
                    f"button:has-text('{shelf_label}'), li:has-text('{shelf_label}')"
                ).first
                if opt.count() > 0:
                    opt.click(timeout=8000)
                    page.wait_for_timeout(1200)

            # Avaliação por estrelas (1..5) quando concluído
            rating_raw = book.get("rating")
            if status_lower == "done" and rating_raw not in (None, "", 0, "0"):
                try:
                    stars = int(round(float(rating_raw)))
                    if 1 <= stars <= 5:
                        star_btn = page.locator(
                            f"button[aria-label='Rate {stars} out of 5']"
                        ).first
                        if star_btn.count() > 0:
                            star_btn.click(timeout=5000)
                            page.wait_for_timeout(800)
                except Exception:
                    pass

            # Resenha pública (exclusivamente a partir do evento finished + review_url)
            review_md, _ = resolve_public_review_markdown(book, history, teaser_template)
            if status_lower == "done" and review_md and gr_id:
                review_edit_link = page.locator("a[href*='/review/edit/']").first
                if review_edit_link.count() > 0:
                    rev_href = review_edit_link.get_attribute("href")
                    if rev_href:
                        page.goto(
                            urllib.parse.urljoin("https://www.goodreads.com", rev_href),
                            wait_until="domcontentloaded",
                            timeout=25000,
                        )
                        textarea = page.locator(
                            "textarea#review_review_usertext, textarea[name*='review']"
                        ).first
                        if textarea.count() > 0:
                            textarea.fill(review_md)
                            save_btn = page.locator(
                                "input[type='submit'][name='next'], button[type='submit']:has-text('Post'), button[type='submit']:has-text('Save')"
                            ).first
                            if save_btn.count() > 0:
                                save_btn.click(timeout=8000)
                                page.wait_for_timeout(1200)

            canonical_url = (
                f"https://www.goodreads.com/book/show/{gr_id}" if gr_id else target_url
            )
            sync_record = {
                "status": "synced",
                "syncedAt": now_iso(),
                "externalId": gr_id,
                "externalUrl": canonical_url,
            }
            extra: dict[str, Any] = {}
            if gr_id:
                extra["goodreads_id"] = gr_id
                if not book.get("goodreads_link"):
                    extra["goodreads_link"] = canonical_url

            update_book_sync_state(book, "goodreads", sync_record, extra_cols=extra or None)
            update_history_entries_sync_state(history, "goodreads", sync_record)
            return {
                "status": "synced",
                "detail": f"{shelf_label} -> Goodreads #{gr_id or 'ok'}",
            }
        except Exception as exc:
            err = f"Playwright Goodreads: {str(exc)[:180]}"
            update_book_sync_state(
                book,
                "goodreads",
                {"status": "error", "error": err, "syncedAt": now_iso()},
            )
            return {"status": "error", "detail": err}
        finally:
            page.close()
