# Hevy Agent: Dashboard & Pescador Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Transformar o Python no "Pescador de Tokens" definitivo e criar um Dashboard HTML interativo para visualizar os resultados.

**Architecture:** O Playwright extrai o token do LocalStorage do Hevy. O Python executa as ações via API e gera um relatório HTML moderno que abre automaticamente no navegador padrão.

**Tech Stack:** Playwright (Python), Jinja2 (ou f-strings para simplicidade), Vanilla CSS (Petrona + Instrument Serif), JSON.

---

### Task 1: Refinar o "Pescador" (scripts/browser_bridge.py)

**Files:**
- Modify: `scripts/browser_bridge.py`
- Test: `python scripts/browser_bridge.py`

- [ ] **Step 1: Atualizar o script de extração JS interno**
Garantir que ele pegue as chaves corretas: `ACCOUNT_LOCAL_STORAGE_KEY` e `FOLLOW_COUNTS_STORAGE_KEY`.

```javascript
() => {
    const accountData = JSON.parse(localStorage.getItem('ACCOUNT_LOCAL_STORAGE_KEY') || '{}');
    const followCounts = JSON.parse(localStorage.getItem('FOLLOW_COUNTS_STORAGE_KEY') || '{}');
    return {
        token: accountData.token || null,
        username: accountData.username || null,
        user_id: accountData.id || null,
        counts: followCounts,
        sync: JSON.parse(localStorage.getItem('hevy_agent_sync') || '{}')
    };
}
```

- [ ] **Step 2: Implementar persistência em `config/session.json`**
Salvar o resultado da extração para reutilização.

```python
def save_session(data):
    os.makedirs("config", exist_ok=True)
    with open("config/session.json", "w") as f:
        json.dump(data, f, indent=4)
```

- [ ] **Step 3: Testar a extração e persistência**
Run: `python scripts/browser_bridge.py`
Expected: Arquivo `config/session.json` criado com token e username válidos.

- [ ] **Step 4: Commit**

---

### Task 2: Criar o Gerador de Relatório (Dashboard HTML)

**Files:**
- Create: `scripts/report_generator.py`
- Create: `templates/report_style.css`

- [ ] **Step 1: Criar o script de geração de HTML**
Uma função que recebe a lista de ações e gera um `output/report.html`.

- [ ] **Step 2: Estilizar com Petrona e Instrument Serif**
Garantir o visual "editorial" que o usuário gosta.

- [ ] **Step 3: Testar gerando um relatório fake**
Run: `python scripts/report_generator.py`
Expected: Arquivo `output/report.html` aberto no navegador.

- [ ] **Step 4: Commit**

---

### Task 3: Integração Final no `main.py`

**Files:**
- Modify: `main.py`

- [ ] **Step 1: Atualizar o fluxo principal**
Adicionar a chamada para o bridge no início e para o gerador de relatório no fim.

- [ ] **Step 2: Teste de integração real**
Executar o fluxo completo e verificar se o relatório reflete as ações tomadas.

- [ ] **Step 3: Commit final**
