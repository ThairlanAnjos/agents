# 🏗️ Arquitetura do Sistema

## Visão Geral

```
┌─────────────────────────────────────────────────────────────┐
│                  HEVY FOLLOWERS MANAGER                      │
│                                                              │
│  Automação inteligente de gerenciamento de seguidores       │
└─────────────────────────────────────────────────────────────┘
```

## 🔄 Fluxo de Execução

```
┌──────────────┐
│   USUÁRIO    │
│  Executa     │
│  script      │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  1. VERIFICAÇÃO DO NAVEGADOR                             │
│                                                           │
│  ┌─────────────┐                                         │
│  │ Socket Test │ → Porta 9222 aberta?                    │
│  └─────┬───────┘                                         │
│        │                                                  │
│        ├─ SIM → Usa navegador existente                  │
│        │                                                  │
│        └─ NÃO → Executa abrir-edge-debug.bat             │
│                 └─> Abre Edge com --remote-debugging     │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  2. CONEXÃO SELENIUM                                      │
│                                                           │
│  ┌─────────────────────────────────────────┐            │
│  │  Selenium WebDriver                      │            │
│  │  ├─> debuggerAddress: 127.0.0.1:9222   │            │
│  │  └─> Conecta no Edge já aberto          │            │
│  └─────────────────────────────────────────┘            │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  3. NAVEGAÇÃO E LOGIN                                     │
│                                                           │
│  driver.get("https://hevy.com/user/{username}")          │
│                                                           │
│  ┌─────────────┐                                         │
│  │ URL Check   │ → Contém "login"?                       │
│  └─────┬───────┘                                         │
│        │                                                  │
│        ├─ SIM → Aguarda usuário fazer login (180s)       │
│        │                                                  │
│        └─ NÃO → Já está logado, continua                 │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  4. EXTRAÇÃO DE TOKEN                                     │
│                                                           │
│  Métodos (em ordem):                                      │
│                                                           │
│  ① localStorage                                           │
│     └─> Busca: auth_token, token, access_token...        │
│                                                           │
│  ② sessionStorage                                         │
│     └─> Busca: mesmas chaves                             │
│                                                           │
│  ③ Cookies                                                │
│     └─> Cookie: auth2.0-token                            │
│         └─> URL decode                                   │
│             └─> JSON parse                               │
│                 └─> Extrai: access_token                 │
│                                                           │
│  ④ Busca Completa                                         │
│     └─> Varre TODOS os storages                          │
│         └─> Procura por "token", "auth", "jwt"           │
│                                                           │
│  TOKEN_PURO = token extraído                             │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  5. REQUISIÇÕES À API                                     │
│                                                           │
│  Headers:                                                 │
│  ┌────────────────────────────────────────┐             │
│  │ Authorization: Bearer {TOKEN_PURO}     │             │
│  │ x-api-key: shelobs_hevy_web            │             │
│  │ User-Agent: Mozilla/5.0...             │             │
│  └────────────────────────────────────────┘             │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ GET /following/{username}            │                │
│  │ └─> Lista de quem você segue         │                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ GET /followers/{username}            │                │
│  │ └─> Lista de quem te segue           │                │
│  └─────────────────────────────────────┘                │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  6. ANÁLISE DE DADOS                                      │
│                                                           │
│  following_set = {user1, user2, user3, ...}              │
│  followers_set = {user2, user4, user5, ...}              │
│                                                           │
│  not_following_back = following_set - followers_set      │
│  └─> {user1, user3, ...}                                 │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ Carrega whitelist.json               │                │
│  │ whitelist = {user1, user6, ...}      │                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  users_safe = not_following_back - whitelist             │
│  └─> {user3, ...}                                        │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  7. UNFOLLOW AUTOMÁTICO                                   │
│                                                           │
│  Se AUTO_UNFOLLOW = True:                                │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ Seleciona aleatoriamente             │                │
│  │ random.randint(50, 60) usuários      │                │
│  │ de users_safe                        │                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  Para cada usuário:                                       │
│  ┌─────────────────────────────────────┐                │
│  │ POST /unfollow                       │                │
│  │ Body: {"username": "user3"}          │                │
│  │                                      │                │
│  │ ├─ 200/201/204 → ✅ Sucesso          │                │
│  │ └─ Outro → ⏭️ Falha                  │                │
│  └─────────────────────────────────────┘                │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│  8. GERAÇÃO DE LOGS                                       │
│                                                           │
│  timestamp = "2026-01-11_15-51-31"                       │
│                                                           │
│  Cria pasta: logs/{timestamp}/                           │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ Not Following back.md                │                │
│  │ └─> Lista COMPLETA de não-recíprocos│                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ Unfollowed.md                        │                │
│  │ └─> Quem foi removido HOJE           │                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  ┌─────────────────────────────────────┐                │
│  │ Not Following back before.md         │                │
│  │ └─> Quem FALTA remover               │                │
│  └─────────────────────────────────────┘                │
│                                                           │
│  Atualiza: not_following_back.md (raiz)                  │
│                                                           │
│  Rotação: Mantém apenas 3 pastas mais recentes           │
└──────────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────┐
│   CONCLUÍDO  │
│   ✅ Sucesso  │
└──────────────┘
```

## 🧩 Componentes

### 1. Interface do Usuário (CLI)

```
┌─────────────────────────────────────┐
│  Terminal / Command Prompt          │
│                                     │
│  > python folowers-manager.py       │
│                                     │
│  Output:                            │
│  ✅ Mensagens de status             │
│  📊 Estatísticas                    │
│  ⚠️  Avisos                          │
│  ❌ Erros                            │
└─────────────────────────────────────┘
```

### 2. Gerenciador de Navegador

```
┌─────────────────────────────────────┐
│  Browser Manager                    │
│                                     │
│  ├─ check_browser_running()         │
│  │  └─> Socket test na porta 9222  │
│  │                                  │
│  ├─ open_browser_with_debug()       │
│  │  └─> Executa .bat se necessário │
│  │                                  │
│  └─ extract_token_from_browser()    │
│     └─> Selenium + JavaScript       │
└─────────────────────────────────────┘
```

### 3. Cliente API

```
┌─────────────────────────────────────┐
│  API Client                         │
│                                     │
│  ├─ get_headers()                   │
│  │  └─> Monta headers com token    │
│  │                                  │
│  ├─ get_users(endpoint)             │
│  │  └─> GET /following ou /followers│
│  │                                  │
│  └─ unfollow_user(username)         │
│     └─> POST /unfollow              │
└─────────────────────────────────────┘
```

### 4. Analisador de Dados

```
┌─────────────────────────────────────┐
│  Data Analyzer                      │
│                                     │
│  ├─ Compara listas                  │
│  │  └─> following - followers       │
│  │                                  │
│  ├─ Aplica whitelist                │
│  │  └─> Remove protegidos           │
│  │                                  │
│  └─ Seleciona aleatoriamente        │
│     └─> random.sample(50-60)        │
└─────────────────────────────────────┘
```

### 5. Gerenciador de Logs

```
┌─────────────────────────────────────┐
│  Log Manager                        │
│                                     │
│  ├─ create_log_folder()             │
│  │  └─> Cria logs/{timestamp}/      │
│  │                                  │
│  ├─ save_not_following_back()       │
│  ├─ save_unfollowed()               │
│  ├─ save_remaining()                │
│  │                                  │
│  └─ rotate_logs()                   │
│     └─> Mantém apenas 3 mais recentes│
└─────────────────────────────────────┘
```

## 🔐 Fluxo de Autenticação

```
┌─────────────────────────────────────────────────────────┐
│                  AUTENTICAÇÃO                            │
└─────────────────────────────────────────────────────────┘

Navegador (Edge)
    │
    ├─> Usuário faz login no Hevy
    │   └─> Hevy retorna token
    │       └─> Salvo em cookie: auth2.0-token
    │
    ▼
Selenium
    │
    ├─> Conecta no navegador via Remote Debugging
    │   └─> driver.get_cookies()
    │       └─> Encontra: auth2.0-token
    │           └─> URL decode
    │               └─> JSON parse
    │                   └─> Extrai: access_token
    │
    ▼
Script Python
    │
    ├─> TOKEN_PURO = access_token
    │   └─> Armazenado em memória (global)
    │       └─> Usado em todas as requisições
    │
    ▼
API Hevy
    │
    └─> Valida token
        ├─> ✅ Válido → Retorna dados
        └─> ❌ Inválido → 401 Error
```

## 📊 Estrutura de Dados

### Following/Followers Response

```json
{
  "data": [
    {
      "username": "usuario1",
      "handle": "usuario1",
      "name": "Nome Completo",
      "avatar": "url_avatar"
    },
    {
      "username": "usuario2",
      ...
    }
  ]
}
```

### Whitelist Structure

```json
{
  "whitelist": [
    "usuario_protegido_1",
    "usuario_protegido_2"
  ]
}
```

### Unfollow Request

```json
{
  "username": "usuario_para_remover"
}
```

## 🔄 Estados do Sistema

```
┌─────────────┐
│   INICIAL   │
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ VERIFICANDO     │
│ NAVEGADOR       │
└──────┬──────────┘
       │
       ├─> Navegador OK
       │   └─> CONECTANDO
       │
       └─> Navegador não encontrado
           └─> ABRINDO NAVEGADOR
               └─> CONECTANDO
       │
       ▼
┌─────────────────┐
│ EXTRAINDO TOKEN │
└──────┬──────────┘
       │
       ├─> Token encontrado
       │   └─> ANALISANDO
       │
       └─> Token não encontrado
           └─> ERRO
       │
       ▼
┌─────────────────┐
│ ANALISANDO      │
│ SEGUIDORES      │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ FAZENDO         │
│ UNFOLLOW        │
└──────┬──────────┘
       │
       ▼
┌─────────────────┐
│ SALVANDO LOGS   │
└──────┬──────────┘
       │
       ▼
┌─────────────┐
│  CONCLUÍDO  │
└─────────────┘
```

## 🛡️ Camadas de Segurança

```
┌─────────────────────────────────────────────────────────┐
│  CAMADA 1: Whitelist                                     │
│  └─> Protege usuários específicos                       │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  CAMADA 2: Limite de Unfollows                          │
│  └─> Máximo 50-60 por execução                          │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  CAMADA 3: Seleção Aleatória                            │
│  └─> Evita padrões detectáveis                          │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  CAMADA 4: Token em Memória                             │
│  └─> Nunca salvo em arquivo                             │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  CAMADA 5: Logs Locais                                   │
│  └─> Dados não enviados para servidores externos        │
└─────────────────────────────────────────────────────────┘
```

## 🔧 Tecnologias Utilizadas

```
┌─────────────────────────────────────────────────────────┐
│  Python 3.13+                                            │
│  ├─ requests (HTTP client)                              │
│  ├─ selenium (Browser automation)                       │
│  ├─ json (Data parsing)                                 │
│  ├─ random (Randomização)                               │
│  ├─ time (Delays)                                       │
│  ├─ socket (Port checking)                              │
│  └─ subprocess (Process management)                     │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  Microsoft Edge / Chrome                                 │
│  └─ Remote Debugging Protocol (CDP)                     │
└─────────────────────────────────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  Hevy API                                                │
│  ├─ GET /following/{username}                           │
│  ├─ GET /followers/{username}                           │
│  └─ POST /unfollow                                      │
└─────────────────────────────────────────────────────────┘
```

---

**Arquitetura projetada para ser:**
- ✅ Modular
- ✅ Escalável
- ✅ Manutenível
- ✅ Segura
- ✅ Eficiente
