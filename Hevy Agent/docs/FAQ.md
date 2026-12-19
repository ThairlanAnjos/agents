# 🏋️ Hevy Followers Manager

> Automação inteligente para gerenciamento de seguidores no Hevy usando Remote Debugging

[![Python](https://img.shields.io/badge/Python-3.13+-blue.svg)](https://www.python.org/)
[![Selenium](https://img.shields.io/badge/Selenium-4.39+-green.svg)](https://www.selenium.dev/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📋 Sobre o Projeto

Sistema automatizado que analisa e gerencia seus seguidores na rede social **Hevy**, identificando usuários que você segue mas não te seguem de volta e realizando unfollow automático de forma inteligente e segura.

### ✨ Características Principais

- 🔍 **Análise Automática** - Identifica quem não te segue de volta
- 🤖 **Unfollow Inteligente** - Remove 50-60 usuários por execução
- 🛡️ **Whitelist** - Protege usuários específicos de serem removidos
- 🔐 **Remote Debugging** - Usa seu navegador já logado (sem precisar fazer login toda vez)
- 📊 **Logs Detalhados** - Histórico completo com rotação automática
- ⚡ **Zero Configuração** - Extrai token automaticamente do navegador

## 🚀 Quick Start

### Pré-requisitos

- Python 3.13+
- Microsoft Edge (ou Chrome/Firefox)
- Conta no Hevy

### Instalação

```bash
# Clone o repositório
git clone https://github.com/seu-usuario/hevy-followers-manager.git
cd hevy-followers-manager

# Instale as dependências
pip install -r requirements.txt
```

### Uso Básico

```bash
# Execute o script
python folowers-manager.py
```

O script irá:
1. ✅ Abrir o Edge com remote debugging (se necessário)
2. ✅ Extrair o token automaticamente
3. ✅ Analisar seus seguidores
4. ✅ Fazer unfollow automático (respeitando whitelist)
5. ✅ Salvar logs detalhados

## 📁 Estrutura do Projeto

```
hevy-followers-manager/
├── 📄 folowers-manager.py          # Script principal
├── 📄 abrir-edge-debug.bat         # Abre navegador com remote debugging
├── 📄 whitelist.json               # Lista de usuários protegidos
├── 📄 requirements.txt             # Dependências Python
├── 📄 .gitignore                   # Arquivos ignorados pelo Git
├── 📄 LICENSE                      # Licença MIT
│
├── 📁 logs/                        # Histórico de execuções (max 3)
│   ├── 2026-01-11_15-51-31/
│   │   ├── Not Following back.md
│   │   ├── Unfollowed.md
│   │   └── Not Following back before execution.md
│   └── ...
│
├── 📁 docs/                        # Documentação
│   └── GUIA-AUTOMACAO-NAVEGADOR.md
│
└── 📄 not_following_back.md        # Relatório principal (sempre atualizado)
```

## ⚙️ Configuração

### Whitelist

Edite `whitelist.json` para proteger usuários específicos:

```json
{
  "whitelist": [
    "alessiopierucci",
    "seu_amigo",
    "outro_usuario"
  ]
}
```

### Parâmetros de Unfollow

Edite `folowers-manager.py` para ajustar:

```python
AUTO_UNFOLLOW = True      # True = unfollow automático | False = apenas análise
MIN_UNFOLLOW = 50         # Mínimo de unfollows por execução
MAX_UNFOLLOW = 60         # Máximo de unfollows por execução
```

## 🔧 Como Funciona

### 1. Remote Debugging

O script usa **Remote Debugging** para conectar no seu navegador já aberto:

```
Edge com Remote Debugging (porta 9222)
    ↓
Selenium conecta
    ↓
Extrai token dos cookies
    ↓
Usa token para API do Hevy
```

**Vantagens:**
- ✅ Não precisa fazer login toda vez
- ✅ Usa sua sessão ativa
- ✅ Mantém cookies e configurações
- ✅ Mais rápido e confiável

### 2. Extração de Token

O script busca o token automaticamente em:

1. **localStorage** - Chaves comuns (auth_token, token, etc)
2. **sessionStorage** - Tokens de sessão
3. **Cookies** - Cookie `auth2.0-token` (decodifica JSON)
4. **Busca completa** - Varre todos os storages

### 3. Análise de Seguidores

```python
following = get_users("following")    # Quem você segue
followers = get_users("followers")    # Quem te segue

not_following_back = following - followers  # Diferença
```

### 4. Unfollow Inteligente

```python
# Remove usuários da whitelist
safe_users = not_following_back - whitelist

# Seleciona aleatoriamente 50-60
to_unfollow = random.sample(safe_users, random.randint(50, 60))

# Faz unfollow
for user in to_unfollow:
    unfollow_user(user)
```

## 📊 Exemplo de Execução

```
============================================================
🏋️  HEVY FOLLOWERS MANAGER
============================================================

👤 Perfil: thairlananjos

🔧 Verificando Edge com remote debugging...
✅ Edge já está rodando com remote debugging!

🔐 Iniciando extração automática do token...
🌐 Conectando no seu Edge (porta 9222)...
✅ Conectado no seu Edge!
✅ Já está logado!
✅ Access token extraído do cookie!

============================================================
📊 ANALISANDO PERFIL: thairlananjos
============================================================

Buscando following...
Buscando followers...
Encontrados: 106 seguindo | 123 seguidores

--- 🚨 NÃO TE SEGUEM DE VOLTA (1) ---

https://hevy.com/user/alessiopierucci
🛡️  Protegidos: alessiopierucci

⚠️  Nenhum usuário disponível (todos na whitelist)

--- 💾 SALVANDO LOGS ---

✅ Salvo: Not Following back 2026-01-11_15-51-31.md
✅ Salvo: Unfollowed 2026-01-11_15-51-31.md
✅ Salvo: Not Following back before execution 2026-01-11_15-51-31.md
✅ Arquivo principal salvo: not_following_back.md

✅ Processo concluído!
```

## 🛡️ Segurança

- 🔒 Token nunca é salvo em arquivo
- 🔒 Extração automática a cada execução
- 🔒 Whitelist protege usuários importantes
- 🔒 Logs locais (não enviados para nenhum servidor)

## 📚 Documentação Adicional

- [Guia de Automação Web](docs/GUIA-AUTOMACAO-NAVEGADOR.md) - Como criar automações similares para outros sites

## 🤝 Contribuindo

Contribuições são bem-vindas! Sinta-se livre para:

1. Fork o projeto
2. Criar uma branch (`git checkout -b feature/MinhaFeature`)
3. Commit suas mudanças (`git commit -m 'Adiciona MinhaFeature'`)
4. Push para a branch (`git push origin feature/MinhaFeature`)
5. Abrir um Pull Request

## 📝 Licença

Este projeto está sob a licença MIT. Veja o arquivo [LICENSE](LICENSE) para mais detalhes.

## ⚠️ Disclaimer

Este projeto é apenas para fins educacionais. Use por sua conta e risco. O autor não se responsabiliza por qualquer uso indevido ou violação dos termos de serviço do Hevy.

## 🙏 Agradecimentos

- [Selenium](https://www.selenium.dev/) - Framework de automação web
- [Hevy](https://hevy.com/) - Plataforma de fitness

---

**Desenvolvido com ❤️ para a comunidade Hevy**
