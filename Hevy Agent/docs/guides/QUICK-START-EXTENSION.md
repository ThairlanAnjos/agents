# ⚡ QUICK START - Hevy Agent Extension

## 3 Passos (5 minutos)

### 1️⃣ Instalar Extensão

```
Chrome → chrome://extensions
         → Ativar "Modo do Desenvolvedor"
         → "Carregar extensão não empacotada"
         → Selecione: extensions/chrome-extension/
```

### 2️⃣ Registrar Native Host (Admin)

```bash
setup-native-host.bat    # clique 2x (como admin)
                         # aguarde ✅ confirmação
```

### 3️⃣ Deixar Serviço Rodando

```bash
start-hevy-service.bat   # clique 2x
                         # pode fechar a janela
                         # serviço continua rodando
```

---

## Usar Todo Dia

1. **Clique** no ícone 🏋️ (Chrome)
2. **Clique** "Iniciar Serviços" (if offline)
3. **Aguarde** 3 segundos
4. **Dashboard abre** automático ✅

---

## Verificar Status

**Extension mostra**:
- 🟢 Online = Tudo pronto
- 🟡 Iniciando = Carregando
- 🔴 Offline = Clique "Iniciar"

---

## Troubleshooting

```bash
# Se não funciona, verificar:

# 1. Serviço rodando?
tasklist | findstr python

# 2. Python OK?
.venv\Scripts\python.exe --version

# 3. Portas livres?
netstat -ano | findstr :7433
netstat -ano | findstr :8501

# 4. Reabrir Chrome
# (refresh de native host)
```

---

## Auto-Iniciar no Boot

1. Criar atalho de `start-hevy-service.bat`
2. Colocar em: `C:\Users\[você]\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup`
3. Pronto! Ao ligar o PC, serviço inicia automático

---

**Versão**: 3.0  
**Ideal para**: Usar via navegador, sem terminal, sem GUI  
**Tempo de setup**: 5 minutos
