# Hardcover — Catálogo, Librarian Standards & API GraphQL

Referência técnica oficial consolidada para o **Books Sync Agent** e para o ecossistema **Life OS**, baseada nas documentações oficiais do Hardcover (*Book Standards*, *Edition Standards*, *ISBN and ASIN*, *Author Standards*) e na introspecção direta do endpoint GraphQL (`https://api.hardcover.app/v1/graphql`).

---

## 1. Links Oficiais

- **Book Standards:** https://docs.hardcover.app/librarians/standards/bookstandards/
- **Author Standards:** https://docs.hardcover.app/librarians/standards/authorstandards/
- **Importador Web de Livros:** https://hardcover.app/books/new
- **API GraphQL Oficial:** `https://api.hardcover.app/v1/graphql`

---

## 2. Como Funciona o Cadastro Web (`/books/new`)

- O formulário `https://hardcover.app/books/new` é um importador de passo único baseado exclusivamente em **identificador externo** (`platformId` + `externalId`):
  - `ISBN 10 or 13` (`platformId = 8`)
  - `Amazon ASIN` (`platformId = -1`)
  - `Goodreads ID` (`platformId = 1`)
  - `OpenLibrary ID` (`platformId = 3`)
  - `Google Books ID` (`platformId = 20`)
  - `Audible ASIN` (`platformId = 32`)
- **Autores são criados automaticamente** ao importar um livro (não existe rota `/authors/new`; novos contribuidores podem ser vinculados inline na edição da edição em `/editions/<id>/edit`).
- **Atenção ao lag de busca para livros recém-criados:** livros adicionados por contas com papel `reader` recebem uma flag interna de *"user added"* e podem não aparecer imediatamente na busca textual geral (`search(query_type: "Book")`) até aprovação por bibliotecários. Porém, **são encontrados imediatamente via API GraphQL** por `isbn_13`, `isbn_10`, `asin`, `book_mappings` (`external_id` do Goodreads) ou `slug`.

---

## 3. Regras dos Hardcover Librarian Standards

### Livros & Edições
- **Título do Livro:** usar o título oficial em inglês se existir; caso contrário, o **título original sem tradução não oficial**. Não embutir nome de série no título (exceto quando o título publicado inclui o prefixo). Subtítulos separados por `:`.
- **Descrição & Headline:** sinopse sem spoilers vinda de fonte oficial (editora/autor > LoC/WorldCat > livrarias > Open Library/Google Books), removendo frases promocionais/elogios. *Headline* opcional e curta (deixar em branco se não for da editora).
- **Classificação:** preencher *Literary Type* (`Fiction` ou `Non-Fiction`, evitando `Unknown`) e *Book Category* (`Book`, `Novella` ~80–160 págs., `Short Story`, `Poetry`, `Collection`).
- **ISBN & ASIN (Brasil):**
  - Prefixos ISBN do Brasil: `85` / `978-65` / `978-85` (Portugal: `972`).
  - Livros físicos têm ISBN-10 geralmente igual ao ASIN; eBooks Kindle costumam usar ASIN iniciado por `B` (ex.: `B0C9TWKCZH`). Se o eBook não possuir ISBN, marcar `no_isbn: true`.
- **Editora (`Publisher`):** deixar em branco quando o livro for autopublicado no próprio nome do autor ou listado genericamente como `"Independently Published"` / `"Independente"`.
- **Contagem de páginas (eBook):** preferir páginas referenciadas da edição impressa (Kindle *print-matched*) > contagem da loja/editora.
- **Capas:** JPEG/PNG sem transparência, recomendado **>= 300×450 px** (pontuação de qualidade `width × height`: `< 33.000` = Ruim, `33.000–99.999` = Ok, `>= 100.000` = Boa).

### Autores
- **Nome & Personal Name:** `name` = nome de publicação atual. `name_personal` somente para nome civil público diferente de um pseudônimo — caso contrário, deixar em branco.
- **Biografia (`bio`):** texto puro (sem Markdown/HTML), conciso, neutro e factual. Proibido texto gerado por IA ou copiado da Wikipedia/Goodreads/StoryGraph. Deve terminar com crédito da fonte entre parênteses, ex.: `(Source: Author's official website).`
- **Campos dedicados:** não repetir cidade, país ou datas de nascimento/morte na bio quando existem os campos `location`, `country_id`, `born_year`/`born_date`.
- **Foto do autor:** foto real do autor (nunca capa de livro), JPEG/PNG, **>= 300×300 px** (`>= 100.000` px = Boa).

---

## 4. Referência da API GraphQL de Catálogo

### IDs Canônicos Verificados no Hardcover
| Entidade | Nome | ID | Código |
| :--- | :--- | :---: | :--- |
| Idioma | `Portuguese (BR)` | `185` | `pb` / `pob` |
| Idioma | `Portuguese` | `130` | `pt` / `por` |
| País | `Brazil` | `33` | `br` |
| Formato de leitura | `Read` (Físico) | `1` | — |
| Formato de leitura | `Listened` (Áudio) | `2` | — |
| Formato de leitura | `Both` | `3` | — |
| Formato de leitura | `Ebook` | `4` | — |

### Mutações Oficiais Expostas (Validado ao Vivo)
- **`upsert_book(book: CreateBookFromPlatformInput!)` *(funciona em contas `reader`!)*** — é a mutação oficial executada pelo formulário `/books/new`. Aceita `{ platform_id, external_id, book_id? }` (`8` = ISBN, `-1` = Amazon ASIN, `1` = Goodreads ID, `3` = OpenLibrary, `20` = Google Books, `32` = Audible). Retorna `{ id, edition_id, status, errors, book { id slug pages }, edition { id pages } }`. Quando `status == "fetching"`, a importação é assíncrona (~10–15s) e basta refazer a chamada (idempotente) até `status == "created"` / `"found"`. Validado ao vivo em conta `reader` tanto via ISBN-13 (`platform_id: 8`, *a janela no 3º andar*) quanto via Amazon ASIN (`platform_id: -1`, *Foge comigo?*), vinculando autores existentes automaticamente.
- **`insert_book(edition: EditionInput)` *(restrito a contas Supporter e Librarian)*** — criação manual via `BookDtoInput` (retorna `Only supporters and librarians can add books and editions manually.` em contas `reader`).
- `insert_edition(book_id: Int, edition: EditionInput)` / `insert_author(object: AuthorInputType)` / `insert_book_mapping(object: BookMappingInput)`
- `update_book(book: BookInput, id: Int)` / `update_edition(edition: EditionInput, id: Int)` / `update_author(author: AuthorInputType, id: Int)`

### Campos de `EditionInput.dto` (`BookDtoInput`)
`title`, `subtitle`, `isbn_13`, `isbn_10`, `asin`, `no_isbn`, `page_count`, `release_date`, `language_id`, `country_id`, `reading_format_id`, `edition_format`, `edition_information`, `publisher_id`, `image_id`, `audio_seconds`, `contributions` (`[{ author_id, contribution }]`).

---

## 5. Política Híbrida do Books Sync Agent

1. **Ordem de Resolução (`resolve_book_and_edition`):**
   1. Cache no Supabase (`hardcover_book_id` + `hardcover_edition_id`)
   2. `editions` por `isbn_13` / `isbn_10` (priorizando `pb`/`pob` → `pt`/`por`)
   3. `editions` por **Amazon `asin`** (extraído de `amazon_link`, ex.: `/dp/B0C9TWKCZH`)
   4. `book_mappings` por `goodreads_id` (ou extraído de `goodreads_link`)
   5. `books` por `hardcover_slug` (quando salvo)
   6. `search(query_type: "Book")` com score combinado de título + autor
2. **Quando não encontrado no catálogo (Modo Híbrido Inteligente):**
   - **Tentativa 1 (API `upsert_book` — funciona em conta `reader`):** importa automaticamente por identificador externo com polling curto (`fetching` → `created`) na ordem: **ISBN-13** (`platform_id = 8`) → **Amazon ASIN** (`platform_id = -1`) → **Goodreads ID** (`platform_id = 1`) → **ISBN-10** (`platform_id = 8`).
   - **Tentativa 2 (Fallback `insert_book` — contas Supporter/Librarian):** se nenhum identificador resolver via `upsert_book` e houver ISBN-13/ASIN + metadados mínimos confiáveis, monta `BookDtoInput` aderente aos *Librarian Standards* (idioma `185`, país `33`, formato, `no_isbn: true` quando só houver ASIN) e chama `insert_book`.
   - **Fallback Final (Inbox do Life OS):** se não houver identificador externo ou ambas as mutações falharem, o agente cria/atualiza um alerta em `inbox_reminders` (`id: "books-agent-hc-missing-<book_id>"`, `set: "library"`) contendo o título do livro, os identificadores prontos para copiar e o link direto `https://hardcover.app/books/new`.
   - **Limpeza automática:** assim que o livro for sincronizado com sucesso no Hardcover, o alerta correspondente em `inbox_reminders` é marcado automaticamente como lido (`is_read: true`).
