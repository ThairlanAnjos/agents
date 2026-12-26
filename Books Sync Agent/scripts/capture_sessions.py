"""
capture_sessions.py — Utilitário interativo local (1 comando) para autenticar
Goodreads e/ou Skoob em uma janela real do navegador e enviar o storage_state
direto para o cofre do Supabase (`books_agent_kv`).

Uso:
  python -m scripts.capture_sessions goodreads
  python -m scripts.capture_sessions skoob
"""

from __future__ import annotations

import argparse
import sys

from scripts.supabase_store import kv_set, now_iso

TARGETS = {
    "goodreads": ("https://www.goodreads.com/user/sign_in", "goodreads.com"),
    "skoob": ("https://www.skoob.com.br/login/", "skoob.com.br"),
}


def main() -> None:
    if sys.stdout.encoding != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Captura sessão Playwright de Goodreads ou Skoob e grava no Supabase."
    )
    parser.add_argument("target", choices=["goodreads", "skoob"])
    args = parser.parse_args()

    login_url, domain_suffix = TARGETS[args.target]
    from playwright.sync_api import sync_playwright

    print(f"\n[*] Abrindo navegador para login em {args.target.upper()} ({login_url})...")
    print("[*] Faça login normalmente. Quando estiver na página inicial logado, volte aqui e pressione ENTER.")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1280, "height": 820})
        page = context.new_page()
        page.goto(login_url)
        input("\n>>> Pressione ENTER aqui após concluir o login no navegador... ")

        state = context.storage_state()
        cookies = [
            c
            for c in (state.get("cookies") or [])
            if domain_suffix in str(c.get("domain") or "").lower()
        ]
        browser.close()

    if not cookies:
        print(f"[!] Nenhum cookie do domínio {domain_suffix} foi encontrado.")
        sys.exit(1)

    ok = kv_set(
        f"session_{args.target}",
        {
            "storage_state": state,
            "cookie_count": len(cookies),
            "account_hint": None,
            "updated_at": now_iso(),
            "last_verified_at": now_iso(),
            "last_error": None,
        },
    )
    if ok:
        print(
            f"[OK] Sessão de {args.target.upper()} salva no Supabase com {len(cookies)} cookies!"
        )
    else:
        print("[!] Falha ao salvar no Supabase. Verifique SUPABASE_URL e SUPABASE_SERVICE_ROLE_KEY.")
        sys.exit(1)


if __name__ == "__main__":
    main()
