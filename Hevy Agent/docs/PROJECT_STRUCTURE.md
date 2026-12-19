# 🏋️ Hevy Agent - Estrutura do Projeto

## 📁 Organização Atual

```
Hevy Agent/
│
├── 🔌 extensions/
│   └── chrome-extension/          # Extensão Chrome (o launcher!)
│       ├── manifest.json
│       ├── popup.html + popup.js  # Interface visual (✨ NOVA)
│       ├── background.js          # Service worker (✨ NOVA)
│       ├── content.js
│       └── style.css
│
├── 📦 services/
│   ├── hevy_service.py            # Orquestrador (roda 24/7) ✨ NOVO
│   ├── hevy_native_host.py        # Windows bridge ✨ NOVO
│   ├── hevy-service.bat           # Launcher visível
│   ├── start-hevy-service.bat     # Launcher invisível (🚀 USE ESTE)
│   └── setup-native-host.bat      # Setup Windows
│
├── 🛠️ utils/
│   ├── launcher.py                # GUI launcher (alternativa)
│   ├── launcher.bat
│   ├── dashboard.py               # Dashboard Streamlit
│   ├── main.py
│   ├── debug_*.py                 # Scripts de debug
│   ├── test_*.py                  # Scripts de teste
│   ├── diagnose_*.py              # Scripts de diagnóstico
│   └── _*.py                      # Utilitários
│
├── 📚 docs/
│   ├── README.md                  # Intro geral
│   ├── QUICK-START-EXTENSION.md   # 🎯 LEIA ISTO PRIMEIRO
│   ├── ARQUITETURA.md
│   ├── CHANGELOG.md
│   ├── FAQ.md
│   ├── QUICKSTART.md
│   ├── TASKS.md
│   └── ... (outras documentações)
│
├── 💻 scripts/ (PRINCIPAL)
│   ├── hunter_engine.py           # AI comentários
│   ├── followers_manager.py       # Gerenciar followers
│   ├── workouts_manager.py        # Gerenciar treinos
│   ├── browser_bridge.py          # Token extraction 🔑
│   ├── lists_server.py            # Servidor de listas (:7432)
│   ├── report_generator.py
│   ├── workout_creator.py
│   ├── profile_follower.py
│   ├── avatar_sync.py
│   └── ... (scripts principais)
│
├── ⚙️ config/
│   ├── settings.json
│   ├── session.json
│   ├── whitelist.json
│   ├── blacklist.json
│   ├── hunterlist.json
│   ├── avatars.json
│   └── setup.bat
│
├── 💾 data/
│   ├── frozen_list.json
│   ├── last_following.json
│   ├── workouts_input/
│   ├── workouts_processed/
│   └── browser_profile/
│
├── 📝 logs/
│   ├── history.json
│   └── [data]/
│
├── 📤 output/
│   ├── report.html
│   └── [JSONs exportados]
│
├── 🎨 templates/
│   └── report_style.css
│
└── 📄 Raiz (root)
    ├── package.json
    ├── requirements.txt
    ├── requirements-service.txt   # Para hevy_service.py
    ├── README.md
    └── .venv/ (.env virtual)
```

---

## 🎯 O Que Cada Pasta Faz

### 🔌 **extensions/** - Extensão Chrome
- **Seu launcher visual!** Clique no ícone 🏋️ do Chrome
- Pop-up lindo mostra status
- Um clique = tudo inicia (no background)

### 📦 **services/** - Serviços Background
- **hevy_service.py** - O cerebro! Orquestra tudo (HTTP :7433)
- **start-hevy-service.bat** - Execute 1x, deixa rodando
- **setup-native-host.bat** - Setup inicial (admin)

### 🛠️ **utils/** - Utilitários & Testes
- Scripts de teste/debug (não use direto)
- Dashboard antigo (se quiser rodar sem extensão)
- GUI launcher alternativa (não use)

### 📚 **docs/** - Documentação
- 👉 **QUICK-START-EXTENSION.md** - Comece aqui!
- **README.md** - Visão geral
- **ARQUITETURA.md** - Como funciona tudo
- **FAQ.md** - Perguntas comuns

### 💻 **scripts/** - O Coração
- Tudo que faz o Hevy Agent funcionar
- Sincronização, IA, automação
- **Deixe lá, não mexa!** 😄

### ⚙️ **config/** - Configurações
- Suas listas (whitelist, blacklist, etc)
- Credenciais
- Settings

### 💾 **data/** - Dados
- Cache, treinos, browser profiles
- Dados procesados

---

## 🚀 Fluxo de Uso (Simples!)

```
1. Primeira vez:
   ├─ chrome://extensions
   ├─ Carregar "extensions/chrome-extension"
   ├─ Run: setup-native-host.bat (admin)
   ├─ Run: start-hevy-service.bat (leave open)
   └─ Done! ✅

2. Todo dia:
   ├─ Clique na extensão 🏋️
   ├─ Clique "Iniciar" (se offline)
   ├─ Dashboard abre automático
   └─ Use normalmente ✅

3. Parar:
   └─ Feche a extensão (serviço continua rodando)
```

---

## 📊 Qual Arquivo Para Cada Situação?

| Situação | Arquivo | Pasta |
|----------|---------|-------|
| Iniciar tudo | `start-hevy-service.bat` | `services/` |
| Setup Windows | `setup-native-host.bat` | `services/` |
| Testar token | `test_login_simple.py` | `utils/` |
| Debug storage | `debug_complete_storage.py` | `utils/` |
| Dashboard direto | `dashboard.py` | `utils/` |
| GUI launcher | `launcher.py` | `utils/` |
| Scripts principais | `hunter_engine.py`, etc | `scripts/` |

---

## 🔍 Troubleshoot

```bash
# Extensão não funciona?
1. Verificar: start-hevy-service.bat rodando
2. Executar: setup-native-host.bat (admin)
3. Reabrir Chrome

# Dashboard não abre?
1. Verificar: porta 8501 livre
   netstat -ano | findstr :8501
2. Run: start-hevy-service.bat

# Tokens não detectados?
1. Verificar: browser_bridge.py (scripts/)
2. Debug: debug_complete_storage.py (utils/)
3. Test: test_login_simple.py (utils/)
```

---

## 💡 Pro Tips

1. ✅ Deixe `start-hevy-service.bat` rodando sempre
2. ✅ Coloque em Windows Startup para auto-iniciar ao boot
3. ✅ Extension popup mostra status em tempo real
4. ✅ Não mexa em `scripts/` - é o coração!
5. ✅ Use `docs/` quando tiver dúvidas

---

**Última atualização**: 2026-04-18  
**Versão**: 3.0 (Extension Launcher)  
**Status**: ✅ Tudo organizado e pronto!
