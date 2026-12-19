# Reorganization and Cleanup Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Organize project items into a structured hierarchy (docs, config, scripts, utils, extensions) to improve maintainability and clarity.

**Architecture:** Tiered organization with clear folder responsibilities. Root remains clean, containing only entry points and essential metadata.

**Tech Stack:** Shell commands (mv, cp, rm).

---

### Task 1: Documentation Hierarchy and Migration

**Files:**
- Create: `docs/guides/`, `docs/research/`, `docs/diagnostics/`, `docs/design/`
- Modify: Root folder (moving files)

- [ ] **Step 1: Create subdirectories in docs/**
```bash
mkdir -p docs/guides docs/research docs/diagnostics docs/design
```

- [ ] **Step 2: Move Guides to docs/guides/**
Files: `CONFIGURACAO-COMPLETA.md`, `GUIA-AUTOMACAO-NAVEGADOR.md`, `INSTALACAO-MCP-COMPLETA.md`, `QUICK-START-EXTENSION.md`, `QUICKSTART.md`
```bash
mv CONFIGURACAO-COMPLETA.md GUIA-AUTOMACAO-NAVEGADOR.md INSTALACAO-MCP-COMPLETA.md QUICK-START-EXTENSION.md QUICKSTART.md docs/guides/
```

- [ ] **Step 3: Move Research to docs/research/**
Files: `chrome-extension-debugging-research.md`, `hevy-api-integration-findings.md`, `INVESTIGACAO_EXTENSAO.md`
```bash
mv chrome-extension-debugging-research.md hevy-api-integration-findings.md INVESTIGACAO_EXTENSAO.md docs/research/
```

- [ ] **Step 4: Move Diagnostics to docs/diagnostics/**
Files: `ERRO_DIAGNOSTICO_COMPLETO.md`
```bash
mv ERRO_DIAGNOSTICO_COMPLETO.md docs/diagnostics/
```

- [ ] **Step 5: Move Design System to docs/design/**
Files: `visual-indicators-system.md`
```bash
mv visual-indicators-system.md docs/design/
```

- [ ] **Step 6: Move General Docs to docs/**
Files: `ARQUITETURA.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `ESTRUTURA.md`, `FAQ.md`, `memo.md`, `PROJECT_HISTORY.md`, `PROJECT_STATUS.md`, `PROJECT_STRUCTURE.md`, `project-evolution-timeline.md`, `START_HERE.md`, `TASKS.md`
```bash
mv ARQUITETURA.md CHANGELOG.md CONTRIBUTING.md ESTRUTURA.md FAQ.md memo.md PROJECT_HISTORY.md PROJECT_STATUS.md PROJECT_STRUCTURE.md project-evolution-timeline.md START_HERE.md TASKS.md docs/
```

### Task 2: Config and Metadata Cleanup

**Files:**
- Modify: Root folder, `config/mcp/`

- [ ] **Step 1: Create mcp config folder**
```bash
mkdir -p config/mcp
```

- [ ] **Step 2: Move MCP configs**
```bash
mv hevy-mcp-config.json mcp-config-completo.json config/mcp/
```

- [ ] **Step 3: Clean up package files**
If `package.json` is empty or redundant, we'll keep it for now as it defines the project root for some tools.

### Task 3: Extension Consolidation

**Files:**
- Modify: `chrome-extension/`, `extensions/chrome-extension/`

- [ ] **Step 1: Verify the content of extensions/chrome-extension/ background.js**
We identified that root version has autodiscovery while subfolder version has badges. We will merge them into root first, then move root to extensions.

- [ ] **Step 2: Copy missing logic from extensions/chrome-extension/background.js to chrome-extension/background.js (Badge logic)**
```javascript
// Add this to chrome-extension/background.js loop
setInterval(async () => {
    const online = await isServerOnline();
    if (online) {
        chrome.action.setBadgeText({ text: "✓" });
        chrome.action.setBadgeBackgroundColor({ color: "#10b981" });
    } else {
        chrome.action.setBadgeText({ text: "" });
    }
}, 5000);
```

- [ ] **Step 3: Remove extensions/chrome-extension/ folder**
```bash
rm -rf extensions/chrome-extension
```

- [ ] **Step 4: Move root chrome-extension to extensions/chrome-extension**
```bash
mv chrome-extension extensions/chrome-extension
```

### Task 4: Root Script Cleanup

**Files:**
- Modify: Root folder, `utils/`

- [ ] **Step 1: Move auxiliary scripts to utils/**
Files: `reorganize.ps1`, `scratch_test_hevy.py`
```bash
mv reorganize.ps1 scratch_test_hevy.py utils/
```

### Task 5: Reference Updates

**Files:**
- Modify: `Hevy Agent.bat`, `scripts/convert_icon.py`, `docs/START_HERE.md`

- [ ] **Step 1: Update Hevy Agent.bat if it points to root folders that moved**

- [ ] **Step 2: Update scripts/convert_icon.py path**
Change `..", "chrome-extension"` to `..", "extensions", "chrome-extension"`.

- [ ] **Step 3: Update docs/START_HERE.md to reflect new folder locations**
