# 🏋️ Hevy Agent

> Automação inteligente e Dashboard para Hevy usando Remote Debugging

[![Python](https://img.shields.io/badge/Python-3.13+-blue.svg)](https://www.python.org/)
[![Next.js](https://img.shields.io/badge/Next.js-15+-black.svg)](https://nextjs.org/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## 📋 Sobre o Projeto

O **Hevy Agent** é uma suíte completa de ferramentas para usuários do Hevy. Ele inclui automações para gerenciamento de seguidores, exportação/importação de treinos e um Dashboard moderno para visualização de dados.

### ✨ Características Principais

- 🔍 **Gerenciador de Seguidores** - Identifica quem não te segue de volta e realiza unfollow automático.
- 🤖 **Dashboard Premium** - Interface web moderna em Next.js para gerenciar sua conta.
- 👥 **Follow por Workout** - Segue usuários que interagiram com postagens de treino.
- 📊 **Gestão de Treinos** - Importe e exporte seus treinos em formato JSON.
- 🔌 **Extensão Chrome** - Launcher rápido para acessar todas as funcionalidades.
- 🛡️ **Whitelist** - Protege seus amigos e usuários importantes.

## 🚀 Início Rápido

Para um guia detalhado, veja [docs/START_HERE.md](docs/START_HERE.md).

### Uso dos Scripts

```bash
# Gerenciador de Seguidores
python scripts/followers_manager.py

# Extrator de Treinos (Exportar dados)
python scripts/workouts_manager.py

# Criador de Treinos (Importar dados)
python scripts/workout_creator.py

# Seguir pessoas de um workout
python scripts/workout_follower.py
```

## 📁 Estrutura do Projeto

```
Hevy Agent/
├── 🔌 extensions/chrome-extension/  # Extensão do navegador
├── 💻 dashboard/                    # Interface Web (Next.js)
├── 📦 services/                     # Backend e inicializadores
├── 💻 scripts/                      # Scripts de automação Python
├── 📚 docs/                         # Documentação completa
├── 📁 data/                         # Dados de treinos e perfis
└── 📁 logs/                         # Histórico de execuções
```


## 🏋️ Gerenciamento de Treinos

### Seguir Pessoas de um Workout (`scripts/workout_follower.py`)
Segue automaticamente os usuários de uma postagem de treino do Hevy.
1. Execute `python scripts/workout_follower.py`.
2. Cole o link do workout quando solicitado.
3. O script coleta autor/curtidas/comentários (quando disponíveis) e segue quem você ainda não segue.
4. Um log é salvo em `logs/[timestamp]/Followed from workout [timestamp].md`.

### Exportar Treinos (`scripts/workouts_manager.py`)
Busca seus históricos de treino na API e salva em um arquivo JSON local.
- Oferece menu para escolher o período (Este ano, últimos meses, etc).
- Salva em `meus_treinos_hevy.json`.

### Importar Treinos (`scripts/workout_creator.py`)
Lê arquivos JSON da pasta `data/workouts_input` e cria os treinos no Hevy.
1. Crie um arquivo JSON na pasta `data/workouts_input` seguindo o modelo:
   ```json
   {
     "workout": {
       "title": "Meu Treino Importado",
       "start_time": "2026-02-08T10:00:00Z",
       "end_time": "2026-02-08T11:00:00Z",
       "is_private": true,
       "exercises": [...]
     }
   }
   ```
2. Execute `python scripts/workout_creator.py`.
3. Se sucesso, o arquivo será movido para `data/workouts_processed`.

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

Edite `scripts/followers_manager.py` para ajustar:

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
