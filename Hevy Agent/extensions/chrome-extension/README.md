# 🏋️ Hevy Agent - Extensão Chrome + Launcher

A forma mais elegante de usar o Hevy Agent: **Clique na extensão e tudo inicia automático!**

## 🎯 Como Funciona

1. **Clique na extensão** → Popup mostra status
2. **Clique "Iniciar"** → Hevy Service inicia tudo em background
3. **Dashboard abre** → No seu navegador preferido
4. **Tudo automático** → Sem terminals, sem GUI, sem complicação

## ⚙️ Setup (Primeira vez)

### Passo 1: Instalar Extensão Chrome

1. Abra `chrome://extensions`
2. Ative **"Modo do desenvolvedor"** (canto superior direito)
3. Clique **"Carregar extensão não empacotada"**
4. Selecione a pasta `chrome-extension`

### Passo 2: Registrar Native Host (Requer Admin)

1. Execute `setup-native-host.bat` **como administrador**
2. Aguarde a confirmação ✅
3. Feche e reabra o Chrome

### Passo 3: Inicializar Serviço (Uma vez)

Execute uma vez para deixar rodando:

```bash
start-hevy-service.bat
```

Isso inicia o `hevy_service.py` em background. Você pode fechar a janela, o serviço continua rodando.

## 🚀 Usar a Extensão

Após setup:

1. **Clique no ícone 🏋️** da extensão (canto superior direito do Chrome)
2. **Pop-up aparece** mostrando status
3. **Clique "Iniciar Serviços"** (se offline)
4. **Aguarde** 3-5 segundos
5. **Dashboard abre** automaticamente

## 🛠️ Componentes

### hevy_service.py
- **O coração** - Orquestrador de serviços
- Roda 24/7 em background
- Inicia Dashboard + Server sob demanda
- Expõe API HTTP para extensão chamar

### Extensão Chrome
- **popup.html/js** - Interface ao clicar na extensão
- **background.js** - Service worker que monitora status
- **manifest.json** - Configuração do Native Host

## 📊 Fluxo de Dados

```
Chrome Extension Click
    ↓
popup.sendMessage("startServices")
    ↓
background.js (Service Worker)
    ↓
Native Host (hevy_native_host.py)
    ↓
start-hevy-service.bat
    ↓
hevy_service.py (HTTP Server :7433)
    ↓
Inicia: Dashboard (8501) + Server (7432)
    ↓
Extension detects: "Online!" ✅
    ↓
Abre: http://localhost:8501 no navegador
```

## 🔍 Troubleshooting

### Extensão não consegue iniciar serviço

**Solução:**
```bash
# Verificar se serviço já está rodando
start-hevy-service.bat

# Verificar se venv é válido
.venv\Scripts\python.exe --version
```

### Native Host não funciona

**Solução:**
```bash
# Executar setup novamente como admin
setup-native-host.bat
```

### Dashboard não abre no navegador

**Verificar:**
1. Extensão mostra "Online"?
2. Streamlit está em requirements.txt?
3. Porta 8501 não está em uso?

```bash
# Verificar porta
netstat -ano | findstr :8501
```

### Ver logs do serviço

O serviço não tem UI, mas você pode:

```bash
# Iniciar serviço em modo visível para debug
.venv\Scripts\python.exe hevy_service.py
```

## 🎨 Customização

### Mudar porta do serviço

Edit `hevy_service.py`:
```python
# Linha ~18
SERVER_PORT = 7433  # Mudar aqui
```

### Auto-iniciar ao boot do Windows

Crie atalho em:
```
C:\Users\[seu_user]\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup
```

Aponte para: `start-hevy-service.bat`

## 📋 Checklist Pós-Setup

- [ ] Extensão instalada em `chrome://extensions`
- [ ] Native Host registrado (execute `setup-native-host.bat`)
- [ ] Serviço rodando (`start-hevy-service.bat` executado)
- [ ] Clique na extensão → Popup mostra ✅ status
- [ ] "Iniciar Serviços" funciona
- [ ] Dashboard abre no navegador

## 💡 Tips

1. **Deixe hevy_service.bat rodando sempre** (coloque em Startup do Windows)
2. **Clique na extensão regularmente** - mantém status atualizado
3. **Se offline**: Verifique firewall/antivírus bloqueando localhost

---

**Versão:** 3.0  
**Última atualização:** 2026-04-18
