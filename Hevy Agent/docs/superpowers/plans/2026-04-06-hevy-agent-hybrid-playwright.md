# Hevy Agent: Modelo Híbrido & Playwright Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrar a automação do Hevy para Playwright, organizar a estrutura de arquivos e implementar a lógica de sincronização híbrida (Terminal + Extensão) com regras de Whitelist, Blacklist e Frozen List.

**Architecture:** O Playwright atuará como um extrator de credenciais e configurações do `localStorage` do navegador (Chrome). A lógica de negócio (API) continuará em Python (`requests`), utilizando um arquivo local para gerenciar o estado da Frozen List.

**Tech Stack:** Playwright (Python), Requests, JSON, Native Python.

---

### Task 1: Preparação e Limpeza da Casa

**Files:**
- Create: `config/settings.json`
- Modify: `requirements.txt`
- Cleanup: Mover `whitelist.json` e arquivos `.md` da raiz para pastas apropriadas.

- [ ] **Step 1: Atualizar dependências**
- [ ] **Step 2: Criar estrutura de pastas (config, data, logs, scripts)**
- [ ] **Step 3: Organizar arquivos existentes e criar settings.json**
- [ ] **Step 4: Commit inicial de estrutura**

---

### Task 2: Implementar a Ponte Playwright (O Sincronizador)

**Files:**
- Create: `scripts/browser_bridge.py`
- Test: `tests/test_bridge.py`

- [ ] **Step 1: Instalar Playwright no ambiente (`playwright install chromium`)**
- [ ] **Step 2: Criar o script de extração de dados do localStorage**
- [ ] **Step 3: Validar a ponte com um teste manual**
- [ ] **Step 4: Commit da ponte**

---

### Task 3: Lógica da "Metralhadora" (Rules Engine)

**Files:**
- Modify: `scripts/followers_manager.py`
- Create: `data/frozen_list.json`

- [ ] **Step 1: Implementar o motor de regras (Whitelist, Blacklist, Frozen)**
- [ ] **Step 2: Implementar detecção de unfollow manual (Drift Detection)**
- [ ] **Step 3: Salvar logs e persistir Frozen List**
- [ ] **Step 4: Commit da lógica de negócio**

---

### Task 4: Ajustar o Menu Principal e Organização Final

**Files:**
- Modify: `main.py`
- Cleanup: Remover arquivos residuais da raiz.

- [ ] **Step 1: Atualizar caminhos no main.py**
- [ ] **Step 2: Teste de integração final (Terminal + Playwright)**
- [ ] **Step 3: Commit final**
