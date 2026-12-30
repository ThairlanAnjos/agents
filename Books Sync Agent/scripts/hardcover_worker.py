"""
hardcover_worker.py — Worker oficial GraphQL para sincronização Life OS -> Hardcover.

Documentação oficial validada via Context7 (/hardcoverapp/hardcover-docs):
  - Endpoint: https://api.hardcover.app/v1/graphql
  - Status IDs: 2 = Currently Reading ('active'), 3 = Read ('done')
  - Precisão de data (finished_at_precision): 1 = dia exato, 3 = apenas ano (reading_year)
"""

from __future__ import annotations

import difflib
import os
import re
import time
import unicodedata
from typing import Any

import requests

from scripts.supabase_store import (
    kv_set,
    normalize_iso_date,
    now_iso,
    resolve_inbox_reminder,
    resolve_public_review_markdown,
    update_book_sync_state,
    update_history_entries_sync_state,
    upsert_inbox_reminder,
)

HARDCOVER_API_URL = "https://api.hardcover.app/v1/graphql"
HARDCOVER_ADD_BOOK_URL = "https://hardcover.app/books/new"

# IDs canônicos verificados na API GraphQL do Hardcover (docs/hardcover-standards.md)
HC_LANG_PT_BR = 185  # Portuguese (BR) — code2: pb, code3: pob
HC_LANG_PT = 130     # Portuguese — code2: pt, code3: por
HC_COUNTRY_BR = 33   # Brazil — code2: br
HC_FORMAT_PHYSICAL = 1
HC_FORMAT_AUDIO = 2
HC_FORMAT_EBOOK = 4

# platform_id oficiais aceitos por upsert_book (CreateBookFromPlatformInput)
HC_PLATFORM_ISBN = 8
HC_PLATFORM_AMAZON_ASIN = -1
HC_PLATFORM_GOODREADS = 1

_GENERIC_PUBLISHERS = {
    "independente",
    "independently published",
    "self-published",
    "self published",
    "autopublicado",
    "amazon digital services",
    "amazon digital services llc",
    "kindle direct publishing",
    "kdp",
}


def _strip_accents(text: str) -> str:
    norm = unicodedata.normalize("NFD", text or "")
    return "".join(ch for ch in norm if unicodedata.category(ch) != "Mn").lower().strip()


def _clean_isbn(raw: Any) -> str | None:
    if not raw:
        return None
    cleaned = re.sub(r"[^0-9Xx]", "", str(raw)).upper()
    return cleaned if len(cleaned) in (10, 13) else None


def _isbn13_to_isbn10(isbn: str | None) -> str | None:
    if not isbn or len(isbn) != 13 or not isbn.startswith("978") or not isbn.isdigit():
        return None
    core = isbn[3:12]
    total = sum(int(core[i]) * (10 - i) for i in range(9))
    rem = (11 - (total % 11)) % 11
    check = "X" if rem == 10 else str(rem)
    return core + check


def _isbn_candidates(raw: Any) -> list[str]:
    clean = _clean_isbn(raw)
    if not clean:
        return []
    out = [clean]
    if len(clean) == 13:
        i10 = _isbn13_to_isbn10(clean)
        if i10 and i10 not in out:
            out.append(i10)
    return out


def _extract_asin(book: dict[str, Any]) -> str | None:
    link = str(book.get("amazon_link") or "").strip()
    if not link:
        return None
    m = re.search(r"/(?:dp|gp/product|asin)/([A-Za-z0-9]{10})(?:[/?#]|$)", link, re.I)
    return m.group(1).upper() if m else None


def _extract_goodreads_id(book: dict[str, Any]) -> str | None:
    gr_id = book.get("goodreads_id")
    if gr_id:
        return str(gr_id).strip()
    link = str(book.get("goodreads_link") or "").strip()
    if link:
        m = re.search(r"/book/show/(\d+)", link)
        if m:
            return m.group(1)
    return None


def _primary_author(book: dict[str, Any]) -> str:
    authors = book.get("author") or []
    if isinstance(authors, list) and authors:
        return str(authors[0]).strip()
    return str(authors or "").strip()


def _is_pt_br_book(book: dict[str, Any], isbns: list[str]) -> bool:
    lang = _strip_accents(str(book.get("language") or ""))
    if any(tok in lang for tok in ("pt", "portugues", "brazil", "brasil", "pb")):
        return True
    for code in isbns:
        if code.startswith(("97865", "97885", "85", "65")):
            return True
    if "amazon.com.br" in str(book.get("amazon_link") or "").lower():
        return True
    return False


def _detect_reading_format_id(book: dict[str, Any], asin: str | None, isbns: list[str]) -> int:
    fmt = _strip_accents(str(book.get("edition_format") or ""))
    if any(tok in fmt for tok in ("audio", "audible", "audiobook")):
        return HC_FORMAT_AUDIO
    if any(tok in fmt for tok in ("ebook", "e-book", "kindle", "digital", "epub")):
        return HC_FORMAT_EBOOK
    if asin and asin.startswith("B") and not isbns:
        return HC_FORMAT_EBOOK
    return HC_FORMAT_PHYSICAL


def _sort_editions_pt_br_first(editions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(
        editions,
        key=lambda ed: (
            0
            if (ed.get("language") or {}).get("code2") == "pb"
            or (ed.get("language") or {}).get("code3") == "pob"
            else 1
            if (ed.get("language") or {}).get("code2") == "pt"
            or (ed.get("language") or {}).get("code3") == "por"
            else 2
        ),
    )


def _build_missing_book_inbox_description(book: dict[str, Any], reason: str) -> str:
    isbns = _isbn_candidates(book.get("isbn"))
    asin = _extract_asin(book)
    gr_id = _extract_goodreads_id(book)

    hints: list[str] = []
    if isbns:
        hints.append(f"ISBN: {isbns[0]}")
    if asin:
        hints.append(f"Amazon ASIN: {asin}")
    if gr_id:
        hints.append(f"Goodreads ID: {gr_id}")

    id_part = (
        f"Use um destes IDs em {HARDCOVER_ADD_BOOK_URL}: {' | '.join(hints)}."
        if hints
        else f"Cadastre um ISBN, ASIN ou Goodreads ID no livro e importe em {HARDCOVER_ADD_BOOK_URL}."
    )
    author = _primary_author(book)
    author_tag = f" ({author})" if author else ""
    return (
        f"O livro \"{book.get('name') or book.get('id')}\"{author_tag} [{book.get('id')}] "
        f"não foi encontrado nem pôde ser criado automaticamente no Hardcover ({reason}). "
        f"{id_part}"
    )


class HardcoverClient:
    def __init__(self, token: str | None = None) -> None:
        raw_token = (token or os.environ.get("HARDCOVER_API_TOKEN") or "").strip()
        if not raw_token:
            raise RuntimeError("HARDCOVER_API_TOKEN não configurado.")
        self.auth_header = (
            raw_token if raw_token.startswith("Bearer ") else f"Bearer {raw_token}"
        )
        self.user_id: int | None = None
        self.username: str | None = None

    def graphql(
        self, query: str, variables: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        for attempt in range(3):
            res = requests.post(
                HARDCOVER_API_URL,
                headers={
                    "Content-Type": "application/json",
                    "Authorization": self.auth_header,
                },
                json={"query": query, "variables": variables or {}},
                timeout=30,
            )
            if res.status_code == 429 and attempt < 2:
                time.sleep(2.0 * (attempt + 1))
                continue
            res.raise_for_status()
            payload = res.json()
            if payload.get("errors"):
                err_msg = "; ".join(
                    str(e.get("message") or e) for e in payload["errors"]
                )
                raise RuntimeError(f"Hardcover GraphQL: {err_msg}")
            return payload.get("data") or {}
        raise RuntimeError("Hardcover GraphQL excedeu tentativas (429).")

    def verify_me(self) -> tuple[int, str]:
        if self.user_id and self.username:
            return self.user_id, self.username
        data = self.graphql("{ me { id username } }")
        me_raw = data.get("me")
        me = me_raw[0] if isinstance(me_raw, list) and me_raw else me_raw
        if not me or not me.get("id"):
            raise RuntimeError("Token do Hardcover inválido ou sem usuário associado.")
        self.user_id = int(me["id"])
        self.username = str(me.get("username") or "")
        kv_set(
            "hardcover_account",
            {
                "user_id": self.user_id,
                "username": self.username,
                "verified_at": now_iso(),
            },
        )
        return self.user_id, self.username

    def resolve_book_and_edition(
        self, book: dict[str, Any], refresh_edition: bool = False
    ) -> tuple[int, int | None, str | None, int | None] | None:
        """Retorna (hardcover_book_id, edition_id, slug, edition_pages) ou None."""
        cached_book_id = book.get("hardcover_book_id")
        cached_edition_id = book.get("hardcover_edition_id")
        cached_slug = book.get("hardcover_slug")
        if cached_book_id and cached_edition_id and not refresh_edition:
            return (
                int(cached_book_id),
                int(cached_edition_id),
                str(cached_slug) if cached_slug else None,
                int(book["page_count"]) if book.get("page_count") else None,
            )

        # 1. Busca exata por ISBN-13 e ISBN-10 convertido
        isbns = _isbn_candidates(book.get("isbn"))
        if isbns:
            q_isbn = """
            query FindByIsbns($isbns: [String!]) {
              editions(
                where: {
                  _or: [
                    { isbn_13: { _in: $isbns } },
                    { isbn_10: { _in: $isbns } }
                  ]
                }
                order_by: { users_count: desc_nulls_last }
                limit: 8
              ) {
                id
                pages
                isbn_13
                isbn_10
                language {
                  code2
                  code3
                }
                book {
                  id
                  slug
                  title
                  pages
                }
              }
            }
            """
            data = self.graphql(q_isbn, {"isbns": isbns})
            editions = _sort_editions_pt_br_first(data.get("editions") or [])
            for ed in editions:
                b_obj = ed.get("book")
                if b_obj and b_obj.get("id"):
                    return (
                        int(b_obj["id"]),
                        int(ed["id"]) if ed.get("id") else None,
                        b_obj.get("slug"),
                        ed.get("pages") or b_obj.get("pages"),
                    )

        # 1.2. Busca exata por Amazon ASIN (essencial para eBooks Kindle e livros "user added")
        asin = _extract_asin(book)
        if asin:
            q_asin = """
            query FindByAsin($asin: String!) {
              editions(
                where: { asin: { _eq: $asin } }
                order_by: { users_count: desc_nulls_last }
                limit: 8
              ) {
                id
                pages
                asin
                language {
                  code2
                  code3
                }
                book {
                  id
                  slug
                  title
                  pages
                }
              }
            }
            """
            try:
                editions = _sort_editions_pt_br_first(
                    self.graphql(q_asin, {"asin": asin}).get("editions") or []
                )
                for ed in editions:
                    b_obj = ed.get("book")
                    if b_obj and b_obj.get("id"):
                        return (
                            int(b_obj["id"]),
                            int(ed["id"]) if ed.get("id") else None,
                            b_obj.get("slug"),
                            ed.get("pages") or b_obj.get("pages"),
                        )
            except Exception:
                pass

        # 1.5. Busca canônica por Goodreads ID em book_mappings do Hardcover
        gr_id = _extract_goodreads_id(book)
        if gr_id:
            q_map = """
            query FindByGoodreadsMapping($extId: String!) {
              book_mappings(
                where: { external_id: { _eq: $extId } }
                limit: 3
              ) {
                book_id
                edition_id
                edition {
                  pages
                }
                book {
                  id
                  slug
                  pages
                }
              }
            }
            """
            try:
                m_rows = (
                    self.graphql(q_map, {"extId": str(gr_id)}).get("book_mappings")
                    or []
                )
                for row in m_rows:
                    b_obj = row.get("book")
                    ed_obj = row.get("edition") or {}
                    if b_obj and b_obj.get("id"):
                        return (
                            int(b_obj["id"]),
                            int(row["edition_id"]) if row.get("edition_id") else None,
                            b_obj.get("slug"),
                            ed_obj.get("pages") or b_obj.get("pages"),
                        )
            except Exception:
                pass

        # 1.8. Busca exata por slug salvo (útil para livros recém-criados fora da busca geral)
        if cached_slug:
            q_slug = """
            query FindBySlug($slug: String!) {
              books(where: { slug: { _eq: $slug } }, limit: 1) {
                id
                slug
                pages
                editions(order_by: { users_count: desc_nulls_last }, limit: 12) {
                  id
                  pages
                  language {
                    code2
                    code3
                  }
                }
              }
            }
            """
            try:
                rows = self.graphql(q_slug, {"slug": str(cached_slug)}).get("books") or []
                if rows:
                    b_obj = rows[0]
                    eds = _sort_editions_pt_br_first(b_obj.get("editions") or [])
                    chosen = eds[0] if eds else None
                    return (
                        int(b_obj["id"]),
                        int(chosen["id"]) if chosen and chosen.get("id") else None,
                        b_obj.get("slug"),
                        (chosen.get("pages") if chosen else None) or b_obj.get("pages"),
                    )
            except Exception:
                pass

        # 2. Fallback: Search GraphQL por título + autor
        title = str(book.get("name") or "").strip()
        original_title = str(book.get("original_title") or "").strip()
        authors = book.get("author") or []
        primary_author = (
            str(authors[0]).strip()
            if isinstance(authors, list) and authors
            else str(authors or "").strip()
        )
        short_title = title.split(":")[0].strip() if ":" in title else title

        queries: list[str] = []
        for candidate_title in (title, original_title, short_title):
            if not candidate_title:
                continue
            q_str = f"{candidate_title} {primary_author}".strip()
            if q_str not in queries:
                queries.append(q_str)
        if title and title not in queries:
            queries.append(title)

        q_search = """
        query SearchBook($query: String!) {
          search(query: $query, query_type: "Book", per_page: 8, page: 1) {
            ids
            results
          }
        }
        """

        target_titles = [
            _strip_accents(t) for t in (title, original_title, short_title) if t
        ]
        norm_author = _strip_accents(primary_author)
        author_tokens = [tok for tok in re.split(r"\s+", norm_author) if len(tok) >= 3]

        best_id: int | None = None
        best_score = 0.0

        for q_str in queries:
            s_data = self.graphql(q_search, {"query": q_str})
            search_out = s_data.get("search") or {}
            results = search_out.get("results") or {}
            hits = (
                results.get("hits")
                if isinstance(results, dict)
                else results
                if isinstance(results, list)
                else []
            )
            for hit in hits or []:
                doc = hit.get("document") if isinstance(hit, dict) and "document" in hit else hit
                if not isinstance(doc, dict) or not doc.get("id"):
                    continue
                cand_id = int(doc["id"])
                cand_title = _strip_accents(str(doc.get("title") or ""))
                cand_alt = [
                    _strip_accents(str(a))
                    for a in (doc.get("alternative_titles") or [])
                    if a
                ]
                cand_authors = " ".join(
                    _strip_accents(str(a)) for a in (doc.get("author_names") or [])
                )

                title_ratios = [
                    difflib.SequenceMatcher(None, tt, ct).ratio()
                    for tt in target_titles
                    for ct in ([cand_title] + cand_alt)
                    if tt and ct
                ]
                t_score = max(title_ratios) if title_ratios else 0.0

                a_score = 0.0
                if author_tokens and cand_authors:
                    matched_toks = sum(1 for tok in author_tokens if tok in cand_authors)
                    a_score = matched_toks / len(author_tokens)
                elif not author_tokens:
                    a_score = 0.5

                total_score = (t_score * 0.65) + (a_score * 0.35)
                if author_tokens and a_score == 0 and t_score < 0.92:
                    continue
                if total_score > best_score:
                    best_score = total_score
                    best_id = cand_id

            if best_id and best_score >= 0.72:
                break

        if not best_id or best_score < 0.52:
            return None

        # Carrega detalhes do livro e prioriza edição em português brasileiro (pb/pob -> pt/por)
        q_book = """
        query BookById($id: Int!) {
          books_by_pk(id: $id) {
            id
            slug
            pages
            editions(
              order_by: { users_count: desc_nulls_last }
              limit: 25
            ) {
              id
              pages
              isbn_13
              isbn_10
              language {
                code2
                code3
              }
            }
          }
        }
        """
        b_data = self.graphql(q_book, {"id": best_id}).get("books_by_pk")
        if not b_data:
            return (best_id, None, None, None)

        editions = b_data.get("editions") or []
        chosen_ed = None
        for ed in editions:
            lang = ed.get("language") or {}
            if lang.get("code2") == "pb" or lang.get("code3") == "pob":
                chosen_ed = ed
                break
        if not chosen_ed:
            for ed in editions:
                lang = ed.get("language") or {}
                if lang.get("code2") == "pt" or lang.get("code3") == "por":
                    chosen_ed = ed
                    break
        if not chosen_ed and editions:
            chosen_ed = editions[0]

        return (
            int(b_data["id"]),
            int(chosen_ed["id"]) if chosen_ed and chosen_ed.get("id") else None,
            b_data.get("slug"),
            (chosen_ed.get("pages") if chosen_ed else None) or b_data.get("pages"),
        )

    def _resolve_or_create_author(
        self, author_name: str, country_id: int | None = None
    ) -> int | None:
        clean_name = author_name.strip()
        if not clean_name:
            return None

        # 1. Busca exata por nome
        q_exact = """
        query FindAuthorExact($name: String!) {
          authors(where: { name: { _eq: $name } }, limit: 3) {
            id
            name
          }
        }
        """
        try:
            rows = self.graphql(q_exact, {"name": clean_name}).get("authors") or []
            if rows and rows[0].get("id"):
                return int(rows[0]["id"])
        except Exception:
            pass

        # 2. Busca via search(query_type: "Author") exigindo alta correspondência
        q_search = """
        query SearchAuthor($query: String!) {
          search(query: $query, query_type: "Author", per_page: 5, page: 1) {
            results
          }
        }
        """
        norm_target = _strip_accents(clean_name)
        try:
            s_out = self.graphql(q_search, {"query": clean_name}).get("search") or {}
            res = s_out.get("results") or {}
            hits = res.get("hits") if isinstance(res, dict) else res if isinstance(res, list) else []
            for hit in hits or []:
                doc = hit.get("document") if isinstance(hit, dict) and "document" in hit else hit
                if not isinstance(doc, dict) or not doc.get("id"):
                    continue
                if _strip_accents(str(doc.get("name") or "")) == norm_target:
                    return int(doc["id"])
        except Exception:
            pass

        # 3. Criação via insert_author (seguindo Author Standards: sem name_personal, sem bio inventada)
        m_ins = """
        mutation CreateAuthor($object: AuthorInputType!) {
          insert_author(object: $object) {
            id
            errors
          }
        }
        """
        obj: dict[str, Any] = {"name": clean_name}
        if country_id:
            obj["country_id"] = country_id
        try:
            ins = self.graphql(m_ins, {"object": obj}).get("insert_author") or {}
            if ins.get("id") and not ins.get("errors"):
                return int(ins["id"])
        except Exception:
            pass
        return None

    def upsert_book_from_platform(
        self,
        platform_id: int,
        external_id: str,
        max_polls: int = 6,
        poll_interval_sec: float = 4.5,
    ) -> tuple[tuple[int, int | None, str | None, int | None] | None, str | None]:
        """
        Importa um livro no catálogo do Hardcover via `upsert_book(book: CreateBookFromPlatformInput!)`
        — mesma mutação oficial usada em `https://hardcover.app/books/new` e liberada para contas `reader`.
        Quando retorna `status == "fetching"`, faz polling curto até concluir (`created`/`found`).
        """
        m_upsert = """
        mutation UpsertBookFromPlatform($book: CreateBookFromPlatformInput!) {
          upsert_book(book: $book) {
            id
            edition_id
            status
            errors
            book {
              id
              slug
              pages
            }
            edition {
              id
              pages
            }
          }
        }
        """
        last_status = ""
        for attempt in range(max_polls):
            try:
                res = (
                    self.graphql(
                        m_upsert,
                        {
                            "book": {
                                "platform_id": int(platform_id),
                                "external_id": str(external_id).strip(),
                            }
                        },
                    ).get("upsert_book")
                    or {}
                )
            except Exception as exc:
                return None, f"upsert_book falhou ({str(exc)[:140]})"

            if res.get("errors"):
                errs = "; ".join(str(e) for e in res["errors"])
                return None, f"upsert_book: {errs[:140]}"

            b_obj = res.get("book") or {}
            ed_obj = res.get("edition") or {}
            hc_book_id = b_obj.get("id") or res.get("id")
            hc_edition_id = ed_obj.get("id") or res.get("edition_id")
            last_status = str(res.get("status") or "").lower()

            if hc_book_id:
                return (
                    (
                        int(hc_book_id),
                        int(hc_edition_id) if hc_edition_id else None,
                        b_obj.get("slug"),
                        ed_obj.get("pages") or b_obj.get("pages"),
                    ),
                    None,
                )

            if last_status == "fetching" and attempt < max_polls - 1:
                time.sleep(poll_interval_sec)
                continue
            break

        if last_status == "fetching":
            return None, "importação assíncrona no Hardcover ainda em andamento (fetching)"
        return None, f"upsert_book sem resultado (status={last_status or 'unknown'})"

    def create_book_in_catalog(
        self, book: dict[str, Any]
    ) -> tuple[tuple[int, int | None, str | None, int | None] | None, str | None]:
        """
        Modo híbrido inteligente (Hardcover Librarian Standards):
        1. Tenta primeiro `upsert_book` por identificador externo (funciona em contas `reader`):
           ISBN-13 (platform_id=8) -> Amazon ASIN (platform_id=-1) -> Goodreads ID (platform_id=1) -> ISBN-10 (8).
        2. Se nenhum identificador resolver via `upsert_book`, tenta `insert_book` manual
           (disponível para contas Supporter/Librarian) quando houver ISBN-13/ASIN + metadados mínimos.
        Retorna (resolved_tuple, error_reason).
        """
        isbns = _isbn_candidates(book.get("isbn"))
        isbn_13 = next((c for c in isbns if len(c) == 13), None)
        isbn_10 = next((c for c in isbns if len(c) == 10), None)
        asin = _extract_asin(book)
        gr_id = _extract_goodreads_id(book)

        # 1. Estratégia principal (funciona em contas reader): upsert_book por identificador oficial
        platform_attempts: list[tuple[int, str, str]] = []
        if isbn_13:
            platform_attempts.append((HC_PLATFORM_ISBN, isbn_13, f"ISBN-13 {isbn_13}"))
        if asin and asin != isbn_10:
            platform_attempts.append((HC_PLATFORM_AMAZON_ASIN, asin, f"ASIN {asin}"))
        if gr_id:
            platform_attempts.append((HC_PLATFORM_GOODREADS, gr_id, f"Goodreads {gr_id}"))
        if isbn_10:
            platform_attempts.append((HC_PLATFORM_ISBN, isbn_10, f"ISBN-10 {isbn_10}"))

        upsert_errors: list[str] = []
        for plat_id, ext_id, label in platform_attempts:
            resolved, up_err = self.upsert_book_from_platform(plat_id, ext_id)
            if resolved:
                return resolved, None
            if up_err:
                upsert_errors.append(f"{label}: {up_err}")

        # 2. Fallback secundário: insert_book manual (requer conta Supporter ou Librarian)
        if not isbn_13 and not asin:
            base_err = "; ".join(upsert_errors) if upsert_errors else "sem ISBN-13, ASIN ou Goodreads ID"
            return None, base_err

        raw_title = str(book.get("original_title") or book.get("name") or "").strip()
        author_name = _primary_author(book)
        page_count = int(book["page_count"]) if book.get("page_count") else None
        release_date = normalize_iso_date(book.get("publication_date"))

        if not raw_title or not author_name:
            return None, "; ".join(upsert_errors) or "título ou autor ausente"
        if not page_count and not release_date and not book.get("original_publication_year"):
            return None, "; ".join(upsert_errors) or "sem contagem de páginas nem data de publicação"

        # Separa subtítulo por ':' seguindo Book Standards
        title = raw_title
        subtitle: str | None = None
        if ":" in raw_title:
            head, tail = raw_title.split(":", 1)
            if head.strip() and tail.strip():
                title = head.strip()
                subtitle = tail.strip()

        is_br = _is_pt_br_book(book, isbns)
        country_id = HC_COUNTRY_BR if is_br else None
        reading_format_id = _detect_reading_format_id(book, asin, isbns)

        dto: dict[str, Any] = {
            "title": title,
            "reading_format_id": reading_format_id,
        }
        if subtitle:
            dto["subtitle"] = subtitle
        if isbn_13:
            dto["isbn_13"] = isbn_13
        if isbn_10:
            dto["isbn_10"] = isbn_10
        if asin:
            dto["asin"] = asin
        if not isbn_13 and not isbn_10:
            dto["no_isbn"] = True
        if page_count and page_count > 0:
            dto["page_count"] = page_count
        if release_date:
            dto["release_date"] = release_date
        if is_br:
            dto["language_id"] = HC_LANG_PT_BR
            dto["country_id"] = HC_COUNTRY_BR

        ed_fmt = str(book.get("edition_format") or "").strip()
        if ed_fmt:
            dto["edition_format"] = ed_fmt

        # Nota (Edition Standards): não enviamos publisher_id genérico para autopublicados;
        # resolvemos ou criamos o autor para vincular em `contributions`.
        author_id = self._resolve_or_create_author(author_name, country_id=country_id)
        if author_id:
            dto["contributions"] = [{"author_id": author_id, "contribution": "Author"}]

        m_insert_book = """
        mutation InsertBookToCatalog($edition: EditionInput!) {
          insert_book(edition: $edition) {
            id
            created
            matched_by
            throttled
            errors
            edition {
              id
              pages
              book_id
              book {
                id
                slug
                pages
              }
            }
          }
        }
        """
        try:
            res = (
                self.graphql(m_insert_book, {"edition": {"dto": dto}}).get(
                    "insert_book"
                )
                or {}
            )
        except Exception as exc:
            return None, f"API recusou insert_book ({str(exc)[:140]})"

        if res.get("throttled"):
            return None, "limite diário de criação no Hardcover atingido (throttled)"
        if res.get("errors"):
            errs = "; ".join(str(e) for e in res["errors"])
            return None, f"Hardcover insert_book: {errs[:140]}"

        ed_obj = res.get("edition") or {}
        b_obj = ed_obj.get("book") or {}
        hc_book_id = b_obj.get("id") or ed_obj.get("book_id")
        hc_edition_id = ed_obj.get("id") or res.get("id")
        if not hc_book_id:
            return None, "insert_book não retornou book_id válido"

        return (
            (
                int(hc_book_id),
                int(hc_edition_id) if hc_edition_id else None,
                b_obj.get("slug"),
                ed_obj.get("pages") or b_obj.get("pages") or page_count,
            ),
            None,
        )


def _compute_dates_and_precision(
    book: dict[str, Any], history: list[dict[str, Any]]
) -> tuple[str | None, str | None, int | None]:
    """
    Resolve (started_date, finished_date, finished_at_precision) sanitizando datas invertidas.
    """
    started_entries = [
        normalize_iso_date(e.get("event_date"))
        for e in history
        if e.get("event_type") == "started" and normalize_iso_date(e.get("event_date"))
    ]
    finished_entries = [
        e for e in history if e.get("event_type") == "finished"
    ]

    started_date = (
        started_entries[-1] if started_entries else normalize_iso_date(book.get("started"))
    )
    finished_date = (
        normalize_iso_date(finished_entries[-1].get("event_date"))
        if finished_entries
        else None
    ) or normalize_iso_date(book.get("finished"))

    reading_year = book.get("reading_year")
    if not reading_year and finished_entries:
        reading_year = finished_entries[-1].get("reading_year")

    precision: int | None = None
    if str(book.get("status") or "").lower() == "done":
        if finished_date:
            precision = 1  # dia exato
        elif reading_year:
            finished_date = f"{int(reading_year)}-12-31"
            precision = 3  # apenas ano

    # Evita enviar started_at posterior a finished_at (ex.: registros migrados com timestamp de cadastro)
    if started_date and finished_date and started_date > finished_date:
        started_date = None

    return started_date, finished_date, precision


def _compute_current_pages(
    book: dict[str, Any], history: list[dict[str, Any]], fallback_pages: int | None
) -> int | None:
    total_pages = int(book["page_count"]) if book.get("page_count") else fallback_pages
    if str(book.get("status") or "").lower() == "done":
        return total_pages

    for entry in reversed(history):
        if entry.get("current_page") is not None:
            return int(entry["current_page"])
        if entry.get("progress_percent") is not None and total_pages:
            return max(
                0,
                min(
                    total_pages,
                    round((float(entry["progress_percent"]) / 100.0) * total_pages),
                ),
            )

    if book.get("progress") is not None and total_pages:
        raw_p = float(book["progress"])
        pct = raw_p * 100.0 if 0 < raw_p <= 1.0 else raw_p
        return max(0, min(total_pages, round((pct / 100.0) * total_pages)))

    return None


def sync_book_to_hardcover(
    client: HardcoverClient,
    book: dict[str, Any],
    history: list[dict[str, Any]],
    teaser_template: str,
    is_backfill: bool = False,
) -> dict[str, Any]:
    user_id, _ = client.verify_me()
    status_lower = str(book.get("status") or "").lower()
    if status_lower not in ("active", "done"):
        return {"status": "skipped", "detail": f"Status '{status_lower}' fora do escopo"}

    reminder_id = f"books-agent-hc-missing-{book['id']}"
    created_in_catalog = False
    resolved = client.resolve_book_and_edition(book, refresh_edition=is_backfill)
    if not resolved:
        resolved, create_err = client.create_book_in_catalog(book)
        if resolved:
            created_in_catalog = True
        else:
            reason = create_err or "não encontrado no catálogo do Hardcover"
            upsert_inbox_reminder(
                reminder_id=reminder_id,
                title=f"Hardcover: cadastrar \"{book.get('name') or book['id']}\"",
                description=_build_missing_book_inbox_description(book, reason),
                set_name="library",
                reminder_type="reminder",
            )
            err = (
                f"Não encontrado no Hardcover ({reason}). "
                f"Alerta enviado ao Inbox com atalho para {HARDCOVER_ADD_BOOK_URL}."
            )
            update_book_sync_state(
                book,
                "hardcover",
                {"status": "error", "error": err, "syncedAt": now_iso()},
            )
            return {"status": "error", "detail": err}

    hc_book_id, hc_edition_id, hc_slug, hc_pages = resolved
    hc_status_id = 3 if status_lower == "done" else 2

    rating_val: float | None = None
    if book.get("rating") not in (None, "", 0, "0"):
        try:
            r_num = float(book["rating"])
            if 0.5 <= r_num <= 5.0:
                rating_val = r_num
        except Exception:
            rating_val = None

    started_date, finished_date, precision = _compute_dates_and_precision(book, history)
    review_md, reviewed_at = resolve_public_review_markdown(
        book, history, teaser_template
    )

    # Verifica se já existe user_book no Hardcover
    q_existing = """
    query ExistingUserBook($userId: Int!, $bookId: Int!) {
      user_books(
        where: { user_id: { _eq: $userId }, book_id: { _eq: $bookId } }
        limit: 1
      ) {
        id
        status_id
        rating
        edition_id
        user_book_reads(order_by: { id: desc }) {
          id
          started_at
          finished_at
          progress_pages
          edition_id
        }
      }
    }
    """
    existing_rows = (
        client.graphql(q_existing, {"userId": user_id, "bookId": hc_book_id}).get(
            "user_books"
        )
        or []
    )
    existing_ub = existing_rows[0] if existing_rows else None

    ub_payload: dict[str, Any] = {
        "status_id": hc_status_id,
    }
    if hc_edition_id:
        ub_payload["edition_id"] = hc_edition_id
    if rating_val is not None:
        ub_payload["rating"] = rating_val
    if started_date:
        ub_payload["first_started_reading_date"] = started_date
    if finished_date and status_lower == "done":
        ub_payload["last_read_date"] = finished_date
    if precision is not None:
        ub_payload["finished_at_precision"] = precision
    if review_md:
        ub_payload["review_markdown"] = review_md
        ub_payload["review_has_spoilers"] = False
        if reviewed_at:
            ub_payload["reviewed_at"] = reviewed_at

    if not existing_ub:
        create_obj = {
            "book_id": hc_book_id,
            "imported": bool(is_backfill),
            **ub_payload,
        }
        m_insert = """
        mutation InsertUserBook($object: UserBookCreateInput!) {
          insert_user_book(object: $object) {
            error
            user_book {
              id
              status_id
              user_book_reads(order_by: { id: desc }) {
                id
                started_at
                finished_at
                progress_pages
              }
            }
          }
        }
        """
        ins_res = client.graphql(m_insert, {"object": create_obj}).get(
            "insert_user_book"
        ) or {}
        if ins_res.get("error"):
            raise RuntimeError(f"insert_user_book: {ins_res['error']}")
        ub = ins_res.get("user_book") or {}
        user_book_id = int(ub["id"])
        reads = ub.get("user_book_reads") or []
    else:
        user_book_id = int(existing_ub["id"])
        m_update = """
        mutation UpdateUserBook($id: Int!, $object: UserBookUpdateInput!) {
          update_user_book(id: $id, object: $object) {
            error
            user_book {
              id
              status_id
              user_book_reads(order_by: { id: desc }) {
                id
                started_at
                finished_at
                progress_pages
              }
            }
          }
        }
        """
        upd_res = client.graphql(
            m_update, {"id": user_book_id, "object": ub_payload}
        ).get("update_user_book") or {}
        if upd_res.get("error"):
            raise RuntimeError(f"update_user_book: {upd_res['error']}")
        ub = upd_res.get("user_book") or {}
        reads = ub.get("user_book_reads") or existing_ub.get("user_book_reads") or []

    # Sincroniza user_book_reads (datas exatas/ano ou página atual em leitura ativa)
    progress_pages = _compute_current_pages(book, history, hc_pages)
    read_obj: dict[str, Any] = {}
    if hc_edition_id:
        read_obj["edition_id"] = hc_edition_id
    if started_date:
        read_obj["started_at"] = started_date
    if status_lower == "done" and finished_date:
        read_obj["finished_at"] = finished_date
        if precision is not None:
            read_obj["finished_at_precision"] = precision
    if progress_pages is not None and progress_pages > 0:
        read_obj["progress_pages"] = progress_pages

    if read_obj:
        if reads:
            latest_read_id = int(reads[0]["id"])
            m_upd_read = """
            mutation UpdateRead($id: Int!, $object: DatesReadInput!) {
              update_user_book_read(id: $id, object: $object) {
                error
                user_book_read { id }
              }
            }
            """
            client.graphql(m_upd_read, {"id": latest_read_id, "object": read_obj})
        elif finished_date or started_date or progress_pages:
            m_ins_read = """
            mutation InsertRead($userBookId: Int!, $read: DatesReadInput!) {
              insert_user_book_read(user_book_id: $userBookId, user_book_read: $read) {
                error
                user_book_read { id }
              }
            }
            """
            client.graphql(
                m_ins_read, {"userBookId": user_book_id, "read": read_obj}
            )

    # Publica comentários públicos de progresso/nota no Reading Journal (sem duplicar)
    unsynced_notes = [
        e
        for e in history
        if e.get("event_type") in ("progress", "note")
        and str(e.get("comment") or "").strip()
        and (e.get("external_sync") or {}).get("hardcover", {}).get("status") != "synced"
    ]
    m_journal = """
    mutation AddReadingNote($object: ReadingJournalCreateType!) {
      insert_reading_journal(object: $object) {
        errors
        reading_journal { id }
      }
    }
    """
    for note_entry in unsynced_notes:
        j_obj: dict[str, Any] = {
            "book_id": hc_book_id,
            "event": "note",
            "entry": str(note_entry["comment"]).strip(),
            "privacy_setting_id": 1,
            "tags": [],
        }
        if hc_edition_id:
            j_obj["edition_id"] = hc_edition_id
        note_date = normalize_iso_date(note_entry.get("event_date"))
        if note_date:
            j_obj["action_at"] = note_date
        if note_entry.get("current_page") is not None:
            j_obj["metadata"] = {"page": int(note_entry["current_page"])}

        client.graphql(m_journal, {"object": j_obj})

    hc_url = f"https://hardcover.app/books/{hc_slug}" if hc_slug else None
    sync_record = {
        "status": "synced",
        "syncedAt": now_iso(),
        "externalId": str(hc_book_id),
        "externalUrl": hc_url,
    }
    update_book_sync_state(
        book,
        "hardcover",
        sync_record,
        extra_cols={
            "hardcover_book_id": hc_book_id,
            "hardcover_edition_id": hc_edition_id,
            "hardcover_slug": hc_slug,
            "hardcover_user_book_id": user_book_id,
        },
    )
    update_history_entries_sync_state(history, "hardcover", sync_record)
    resolve_inbox_reminder(reminder_id)

    time.sleep(0.35)
    detail = (
        f"Concluído ({finished_date or 'sem data'})"
        if status_lower == "done"
        else f"Lendo ({progress_pages or 0} págs.)"
    )
    catalog_tag = " [criado no catálogo]" if created_in_catalog else ""
    return {
        "status": "synced",
        "detail": f"{detail} -> hardcover #{hc_book_id}{catalog_tag}",
        "external_id": str(hc_book_id),
    }


def reconcile_removed_hardcover_books(
    client: HardcoverClient, eligible_books: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Garante que o Hardcover reflita exatamente os livros elegíveis (active/done) do Life OS,
    removendo qualquer user_book cujo livro foi apagado ou movido para fora de active/done,
    ou cujo autor seja bloqueado (ex.: Augusto Cury).
    """
    user_id, _ = client.verify_me()
    allowed_hc_ids = {
        int(b["hardcover_book_id"])
        for b in eligible_books
        if b.get("hardcover_book_id")
    }
    q = """
    query AllMyBooks($userId: Int!) {
      user_books(where: { user_id: { _eq: $userId } }) {
        id
        book_id
        status_id
        book {
          title
          contributions {
            author {
              name
            }
          }
        }
      }
    }
    """
    rows = client.graphql(q, {"userId": user_id}).get("user_books") or []
    removed_actions: list[dict[str, Any]] = []
    m_del = """
    mutation DeleteUserBook($id: Int!) {
      delete_user_book(id: $id) {
        id
      }
    }
    """
    for ub in rows:
        ub_id = int(ub["id"])
        b_id = int(ub["book_id"])
        b_obj = ub.get("book") or {}
        b_title = str(b_obj.get("title") or f"#{b_id}")
        authors_str = " ".join(
            str((c.get("author") or {}).get("name") or "")
            for c in (b_obj.get("contributions") or [])
        ).lower()

        is_blocked_author = "augusto cury" in authors_str
        is_orphan = b_id not in allowed_hc_ids

        if is_blocked_author or is_orphan:
            client.graphql(m_del, {"id": ub_id})
            reason = (
                "Autor bloqueado (Augusto Cury)"
                if is_blocked_author
                else "Removido do Life OS (active/done)"
            )
            removed_actions.append(
                {
                    "book_id": str(b_id),
                    "title": b_title,
                    "target": "hardcover",
                    "status": "synced",
                    "detail": f"Removido do Hardcover ({reason})",
                }
            )
            time.sleep(0.3)
    return removed_actions

