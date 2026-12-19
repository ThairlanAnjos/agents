# Changelog

Todas as mudanças notáveis neste projeto serão documentadas neste arquivo.

O formato é baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.0.0/),
e este projeto adere ao [Semantic Versioning](https://semver.org/lang/pt-BR/).

## [1.0.0] - 2026-01-11

### Adicionado
- ✨ Extração automática de token via Remote Debugging
- ✨ Detecção inteligente do navegador padrão do Windows
- ✨ Verificação automática se o navegador já está rodando
- ✨ Sistema de whitelist para proteger usuários específicos
- ✨ Unfollow automático com limite configurável (50-60 por execução)
- ✨ Logs detalhados com rotação automática (mantém últimas 3 execuções)
- ✨ Relatório principal sempre atualizado (not_following_back.md)
- ✨ Script BAT para abrir navegador com remote debugging
- 📚 Guia completo de automação web para outros sites
- 📚 README profissional com badges e documentação completa

### Funcionalidades
- 🔍 Análise de seguidores (following vs followers)
- 🤖 Unfollow automático inteligente
- 🛡️ Sistema de proteção via whitelist
- 📊 Geração de 3 tipos de relatórios por execução
- 🔐 Extração segura de token do navegador
- ⚡ Reutilização de sessão do navegador (não precisa fazer login)

### Técnico
- Python 3.13+
- Selenium 4.39.0
- Requests 2.32.5
- Suporte para Edge, Chrome e Firefox
- Remote Debugging Protocol
- API Hevy (api.hevyapp.com)

## [Unreleased]

### Adicionado
- ✨ Novo script `workout-followers.py` para seguir usuários de uma postagem/workout do Hevy
- 📚 Documentação atualizada com uso do novo script (README, QUICKSTART, ESTRUTURA)

### Planejado
- [ ] Interface gráfica (GUI)
- [ ] Agendamento automático (cron/task scheduler)
- [ ] Estatísticas e gráficos
- [ ] Exportação para CSV/Excel
- [ ] Modo dry-run (simular sem executar)
- [ ] Notificações (email/telegram)
- [ ] Multi-conta
- [ ] Backup automático de dados

---

**Legenda:**
- ✨ Novo recurso
- 🐛 Correção de bug
- 🔧 Melhoria
- 📚 Documentação
- 🔐 Segurança
- ⚡ Performance
