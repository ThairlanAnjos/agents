# Books Sync Agent (Omnichannel Reading Publisher)

Agente autônomo em nuvem (GitHub Actions + Python) responsável por sincronizar leituras ativas (`active`) e concluídas (`done`) registradas no **Life OS** com **Hardcover**, **Goodreads** e **Skoob**.

## Regras de Escopo e Privacidade

1. **Life OS como Fonte da Verdade:** Apenas livros em leitura (`active`) e concluídos (`done`) são espelhados. A fila `queue` ("Quero ler") e `dropped` permanecem exclusivamente no Life OS.
2. **Privacidade por Design:** O campo geral `books.notes` nunca é lido nem enviado pelo agente (100% privado no Life OS).
3. **Comentários Públicos & Funil do Site:**
   - Comentários em eventos `progress` / `note` em `book_reading_history` são publicados como notas/atualizações de leitura.
   - Comentários em eventos `finished` compõem a resenha pública, anexando automaticamente o convite com `review_url` para o artigo no site pessoal quando informado.
4. **Isolamento de Falhas:** O Hardcover opera 100% via API GraphQL oficial (`HARDCOVER_API_TOKEN`). Goodreads e Skoob operam via Playwright com `storage_state` persistido no cofre `books_agent_kv` (Supabase) — se uma sessão expirar, o painel `/agents/books` sinaliza a renovação sem jamais interromper o Hardcover.
5. **Catálogo do Hardcover (ASIN + Modo Híbrido):** O worker resolve edições por ISBN-13/ISBN-10, **Amazon ASIN**, Goodreads ID (`book_mappings`) e busca textual. Quando um livro não existe no Hardcover, importa automaticamente via **`upsert_book`** (ISBN `8` → ASIN `-1` → Goodreads `1`, funcional em contas `reader` com polling `fetching` → `created`), com fallback para `insert_book` (*Supporter/Librarian*) seguindo os [*Hardcover Librarian Standards*](docs/hardcover-standards.md) e, se ainda falhar, registra lembrete no **Inbox do Life OS** (`inbox_reminders`) com os IDs prontos e link `https://hardcover.app/books/new`.

## Comandos

```bash
# Sincronizar apenas itens pendentes
python -m scripts.cloud_runner sync_pending

# Sincronizar um livro específico
python -m scripts.cloud_runner sync_book --book-id BK-8

# Reespelhar todos os livros active/done (modo importação silenciosa no Hardcover)
python -m scripts.cloud_runner backfill_all

# Capturar cookies de Goodreads ou Skoob localmente em 1 passo e enviar ao Supabase
python -m scripts.capture_sessions goodreads
python -m scripts.capture_sessions skoob
```
