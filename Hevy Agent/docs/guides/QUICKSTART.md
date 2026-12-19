# ⚡ Quick Start - Hevy Agent

Guia rápido para começar em 5 minutos!

## 🚀 Instalação Rápida

### Windows

```bash
# 1. Clone o repositório
git clone https://github.com/seu-usuario/hevy-agent.git
cd "Hevy Agent"

# 2. Setup Inicial (Native Host)
# Execute como administrador
services\setup-native-host.bat

# 3. Pronto! Agora inicie o serviço:
services\start-hevy-service.bat
```

### Manual (Desenvolvedores)

```bash
# 1. Crie ambiente virtual
python -m venv .venv

# 2. Ative o ambiente
.venv\Scripts\activate

# 3. Instale dependências
pip install -r requirements.txt

# 4. Execute scripts diretamente
python scripts/followers_manager.py
# ou
python scripts/workout_follower.py
```

## 📋 Primeira Execução

### O que vai acontecer:

1. **Serviço Inicia** - O backend Flask e o dashboard são carregados.
2. **Extensão Conecta** - A extensão do Chrome detecta o servidor.
3. **Login** - Se não estiver logado no Hevy.com, faça login.
4. **Token extraído** - A extensão pesca o token e envia para o agente.
5. **Ações** - Você pode usar o Dashboard ou scripts Python.
6. **Logs salvos** - Relatórios em `logs/`.

### Exemplo de saída:

```
============================================================
🏋️  HEVY FOLLOWERS MANAGER
============================================================

👤 Perfil: seu_usuario

🔧 Verificando Edge com remote debugging...
✅ Edge já está rodando!

🔐 Iniciando extração automática do token...
✅ Token extraído com sucesso!

📊 ANALISANDO PERFIL
Encontrados: 106 seguindo | 123 seguidores

--- 🚨 NÃO TE SEGUEM DE VOLTA (15) ---

--- 👋 UNFOLLOW AUTOMÁTICO ---
Vou deixar de seguir 15 usuários...

[1/15] Unfollowing @usuario1... ✅
[2/15] Unfollowing @usuario2... ✅
...

✅ Unfollowed: 15/15

--- 💾 SALVANDO LOGS ---
✅ Processo concluído!
```

## ⚙️ Configuração Básica

### 1. Proteger Usuários (Whitelist)

Edite `whitelist.json`:

```json
{
  "whitelist": [
    "melhor_amigo",
    "familia",
    "pessoa_importante"
  ]
}
```

### 2. Ajustar Quantidade de Unfollows

Edite `scripts/followers_manager.py` (linhas 27-29):

```python
AUTO_UNFOLLOW = True   # True = remove | False = apenas analisa
MIN_UNFOLLOW = 50      # Mínimo por execução
MAX_UNFOLLOW = 60      # Máximo por execução
```

### 3. Apenas Analisar (Sem Remover)

```python
AUTO_UNFOLLOW = False  # Apenas mostra quem não te segue
```

## 📊 Onde Ver Resultados

### Relatório Principal
```
not_following_back.md
```
Sempre atualizado com a lista completa.

### Histórico Detalhado
```
logs/
├── 2026-01-11_15-51-31/
│   ├── Not Following back.md          # Lista completa
│   ├── Unfollowed.md                  # Quem foi removido
│   └── Not Following back before.md   # Quem falta remover
```

### Log do Follow por Workout
```
logs/[data]/Followed from workout [data].md
```
Gerado ao executar `python scripts/workout_follower.py`.

## 🔧 Comandos Úteis

```bash
# Executar o script
python scripts/followers_manager.py
python scripts/workout_follower.py

# Apenas analisar (sem remover)
# Edite AUTO_UNFOLLOW = False no script

# Ver logs
cd logs
dir  # Windows
ls   # Mac/Linux

# Atualizar dependências
pip install -r requirements.txt --upgrade
```

## ❓ Problemas Comuns

### "Python não encontrado"
```bash
# Instale Python 3.13+ de:
https://www.python.org/downloads/
```

### "Erro: invalid session id"
```bash
# Feche todos os navegadores e execute novamente
python scripts/followers_manager.py
```

### "Token não encontrado"
```bash
# Faça login no Hevy quando o navegador abrir
# O script aguardará automaticamente
```

### "Nenhum usuário disponível"
```bash
# Todos estão na whitelist!
# Edite whitelist.json para remover alguns
```

## 📚 Próximos Passos

1. ✅ **Leia o README completo** - [README.md](README.md)
2. ✅ **Veja perguntas frequentes** - [docs/FAQ.md](docs/FAQ.md)
3. ✅ **Entenda a estrutura** - [docs/ESTRUTURA.md](docs/ESTRUTURA.md)
4. ✅ **Aprenda a criar automações** - [docs/GUIA-AUTOMACAO-NAVEGADOR.md](docs/GUIA-AUTOMACAO-NAVEGADOR.md)

## 🎯 Uso Recomendado

### Frequência
- ✅ **1-2 vezes por dia** - Seguro e eficiente
- ⚠️ **3-5 vezes por dia** - Moderado
- ❌ **Mais de 5 vezes** - Pode chamar atenção

### Melhores Práticas
1. Mantenha whitelist atualizada
2. Monitore logs regularmente
3. Execute em horários variados
4. Não remova mais de 100 por dia

## 🆘 Precisa de Ajuda?

- 📖 [Documentação Completa](README.md)
- ❓ [FAQ](docs/FAQ.md)
- 🐛 [Reportar Bug](https://github.com/seu-usuario/hevy-followers-manager/issues)
- 💬 [Discussões](https://github.com/seu-usuario/hevy-followers-manager/discussions)

---

**Pronto para começar?** Execute `python scripts/followers_manager.py` ou `python scripts/workout_follower.py` e veja a mágica acontecer! ✨
