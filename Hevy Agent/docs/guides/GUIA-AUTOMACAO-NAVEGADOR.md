# 🤖 Guia de Automação Web com Remote Debugging

Aprenda a criar automações que usam seu navegador já aberto (com login feito) através do Remote Debugging.

## 💡 Por Que Usar Remote Debugging?

### Problema Tradicional
```
Selenium abre novo navegador → Sem cookies → Precisa fazer login → Lento
```

### Solução com Remote Debugging
```
Selenium conecta no seu navegador → Cookies já existem → Já está logado → Rápido
```

### Vantagens
- ✅ Não precisa fazer login toda vez
- ✅ Usa cookies e sessões existentes
- ✅ Mantém extensões instaladas
- ✅ Mais rápido e confiável
- ✅ Apenas abre nova aba (não fecha o navegador)

## 🚀 Setup Básico

### 1. Abrir Navegador com Remote Debugging

**Windows (Edge/Chrome):**
```batch
@echo off
:: Verifica se já está rodando
tasklist /FI "IMAGENAME eq msedge.exe" 2>NUL | find /I /N "msedge.exe">NUL
if "%ERRORLEVEL%"=="0" (
    echo Navegador ja esta rodando!
    exit /b 0
)

:: Abre com remote debugging
start "" "C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" ^
  --remote-debugging-port=9222 ^
  --user-data-dir="%USERPROFILE%\AppData\Local\Microsoft\Edge\User Data"
```

**Linux/Mac (Chrome):**
```bash
#!/bin/bash
google-chrome --remote-debugging-port=9222 --user-data-dir="$HOME/.config/google-chrome" &
```

### 2. Conectar com Selenium

```python
from selenium import webdriver
from selenium.webdriver.edge.options import Options

# Configurar para conectar no navegador existente
options = Options()
options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")

# Conecta (não abre novo navegador!)
driver = webdriver.Edge(options=options)

# Agora você controla o navegador que já estava aberto
driver.get("https://exemplo.com")
```

## 🔍 Extrair Token de Autenticação

### Onde Procurar

1. **localStorage** (mais comum)
2. **sessionStorage**
3. **Cookies**
4. **Headers de requisições**

### Código para Extrair

```python
def extract_token(driver):
    """Extrai token do navegador."""
    
    # 1. Tenta localStorage
    token = driver.execute_script("return localStorage.getItem('token');")
    if token:
        return token
    
    # 2. Tenta sessionStorage
    token = driver.execute_script("return sessionStorage.getItem('token');")
    if token:
        return token
    
    # 3. Tenta cookies
    cookies = driver.get_cookies()
    for cookie in cookies:
        if 'token' in cookie['name'].lower():
            value = cookie['value']
            
            # Se for JSON encoded, decodifica
            if value.startswith('%7B'):
                import urllib.parse, json
                decoded = urllib.parse.unquote(value)
                data = json.loads(decoded)
                return data.get('access_token', value)
            
            return value
    
    # 4. Busca em TODOS os storages
    all_storage = driver.execute_script("""
        let data = {};
        for (let i = 0; i < localStorage.length; i++) {
            let key = localStorage.key(i);
            data[key] = localStorage.getItem(key);
        }
        return data;
    """)
    
    for key, value in all_storage.items():
        if 'token' in key.lower() or 'auth' in key.lower():
            return value
    
    return None
```

## 🎯 Template Completo

```python
import requests
import socket
import subprocess
import time
from selenium import webdriver
from selenium.webdriver.edge.options import Options

# ==================== CONFIG ====================
API_URL = "https://api.exemplo.com"
TOKEN = None

# ==================== NAVEGADOR ====================

def check_browser_running(port=9222):
    """Verifica se navegador está rodando."""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(1)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        return result == 0
    except:
        return False

def open_browser():
    """Abre navegador com remote debugging."""
    if check_browser_running():
        print("✅ Navegador já está rodando!")
        return True
    
    print("🚀 Abrindo navegador...")
    subprocess.Popen(["abrir-navegador.bat"], shell=True)
    time.sleep(10)
    return True

def connect_browser():
    """Conecta no navegador existente."""
    options = Options()
    options.add_experimental_option("debuggerAddress", "127.0.0.1:9222")
    return webdriver.Edge(options=options)

def extract_token(driver):
    """Extrai token (use código acima)."""
    # ... código de extração ...
    pass

# ==================== API ====================

def api_request(endpoint, method="GET", data=None):
    """Faz requisição para API."""
    headers = {
        "Authorization": f"Bearer {TOKEN}",
        "Content-Type": "application/json"
    }
    
    url = f"{API_URL}/{endpoint}"
    
    if method == "GET":
        response = requests.get(url, headers=headers)
    elif method == "POST":
        response = requests.post(url, json=data, headers=headers)
    
    return response.json() if response.ok else None

# ==================== MAIN ====================

def main():
    global TOKEN
    
    # 1. Garante que navegador está rodando
    if not check_browser_running():
        open_browser()
    
    # 2. Conecta no navegador
    driver = connect_browser()
    
    # 3. Navega para o site
    driver.get("https://exemplo.com")
    time.sleep(2)
    
    # 4. Extrai token
    TOKEN = extract_token(driver)
    if not TOKEN:
        print("❌ Token não encontrado!")
        return
    
    print(f"✅ Token: {TOKEN[:20]}...")
    
    # 5. Usa a API
    data = api_request("endpoint")
    print(f"✅ Dados: {data}")
    
    # Navegador continua aberto!

if __name__ == "__main__":
    main()
```

## 📋 Checklist para Novo Projeto

### 1. Descobrir a API
- [ ] Abra DevTools (F12) > Network
- [ ] Faça uma ação no site
- [ ] Veja as requisições XHR/Fetch
- [ ] Copie a URL da API
- [ ] Copie os headers (Authorization, etc)

### 2. Encontrar o Token
- [ ] DevTools > Application > Storage
- [ ] Procure em localStorage
- [ ] Procure em sessionStorage
- [ ] Procure em Cookies
- [ ] Anote onde está e o nome da chave

### 3. Testar Manualmente
```bash
# Teste com curl
curl -H "Authorization: Bearer SEU_TOKEN" https://api.exemplo.com/endpoint
```

### 4. Implementar
- [ ] Criar script BAT para abrir navegador
- [ ] Implementar extração de token
- [ ] Implementar chamadas da API
- [ ] Testar tudo junto

## 🏗️ Estrutura de Projeto Recomendada

```
meu-projeto/
├── script.py                    # Script principal
├── abrir-navegador.bat          # Abre navegador com debug
├── requirements.txt             # Dependências
├── .gitignore                   # Ignora dados sensíveis
│
├── config/
│   └── settings.json            # Configurações
│
└── logs/                        # Logs de execução
```

### requirements.txt
```
selenium==4.39.0
requests==2.32.5
```

### .gitignore
```
logs/
*.token
config/settings.json
__pycache__/
.venv/
```

## 💡 Dicas Importantes

### Verificar se Navegador Está Rodando

```python
import socket

def check_browser(port=9222):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex(('127.0.0.1', port))
    sock.close()
    return result == 0  # True = rodando
```

### Aguardar Login Automático

```python
from selenium.webdriver.support.ui import WebDriverWait

# Se não estiver logado, aguarda
if "login" in driver.current_url:
    print("⚠️  Faça login no navegador...")
    WebDriverWait(driver, 180).until(
        lambda d: "login" not in d.current_url
    )
    print("✅ Login detectado!")
```

### Não Fechar o Navegador

```python
# ❌ NÃO faça isso:
driver.quit()  # Fecha o navegador!

# ✅ Faça isso:
# Simplesmente não chame quit()
# O navegador continua aberto
```

## 🔒 Segurança

### Boas Práticas

- ✅ Nunca commite tokens no Git
- ✅ Use `.gitignore` para proteger dados
- ✅ Token em memória (não salve em arquivo)
- ✅ Use variáveis de ambiente quando possível

### .gitignore Essencial

```
# Dados sensíveis
*.token
config.json
settings.json

# Logs
logs/
*.log

# Python
__pycache__/
.venv/
*.pyc
```

## 🐛 Troubleshooting

### "Connection refused"
**Causa:** Navegador não está rodando com remote debugging.
**Solução:** Execute o script BAT primeiro.

### "Invalid session id"
**Causa:** Navegador fechou.
**Solução:** Não use `driver.quit()`. Deixe o navegador aberto.

### "Token não encontrado"
**Causa:** Token está em outro lugar.
**Solução:** Use DevTools para encontrar manualmente onde está.

### Navegador fecha sozinho
**Causa:** Você está usando `driver.quit()`.
**Solução:** Remova essa linha. O navegador deve continuar aberto.

## 📚 Exemplos de Uso

### Instagram
- Token: Cookie `sessionid`
- API: Graph API
- Porta: 9222

### Twitter/X
- Token: Cookie (http-only)
- API: REST API v2
- Porta: 9222

### LinkedIn
- Token: Cookie `li_at`
- API: LinkedIn API
- Porta: 9222

## 🎓 Recursos

- [Selenium Docs](https://www.selenium.dev/documentation/)
- [Chrome DevTools Protocol](https://chromedevtools.github.io/devtools-protocol/)
- [Remote Debugging](https://www.selenium.dev/documentation/webdriver/drivers/remote_webdriver/)

---

**Dica Final:** Comece simples! Primeiro faça funcionar a conexão, depois extraia o token, depois use a API. Um passo de cada vez. 🚀
