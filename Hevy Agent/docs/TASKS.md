# Hevy Agent - Task List 🏋🏽‍♂️

## 🚀 Próximos Passos (Prioridade Máxima)

- [x] **Resolver Identificação da Extensão:** A extensão agora injeta um script para pescar o token/username e envia para o `/session` no servidor local.
- [ ] **Validar Sincronização Híbrida:** Garantir que o Python leia a chave `hevy_agent_sync` criada pela extensão.
- [ ] **Teste de Stress da Metralhadora:** Rodar a lógica completa com a Whitelist real vinda do Dashboard.

## ✅ Concluído Hoje

- [x] **Migração para Playwright:** O Selenium foi totalmente removido e o Agente agora usa um perfil isolado.
- [x] **Motor de Regras Inteligente:** Implementação de Whitelist, Blacklist e Frozen List (90 dias).
- [x] **Redesign Editorial do Dashboard:** Interface simplificada inspirada no design system do Thairlan (Petrona + Instrument Serif).
- [x] **Mapeamento do LocalStorage:** Identificação das chaves `ACCOUNT_LOCAL_STORAGE_KEY`, `FOLLOW_COUNTS_STORAGE_KEY`, etc.
- [x] **Organização de Pastas:** Limpeza da raiz e reestruturação em `config/`, `data/`, `logs/` e `scripts/`.

## 🛠️ Manutenção Futura
- [ ] Implementar Gerador de Treinos via IA usando `CUSTOM_EXERCISES_LOCAL_STORAGE_KEY`.
- [ ] Adicionar exportação de logs para o formato Bitwarden Secrets Manager conforme preferência do usuário.

## 🚀 Roadmap de Implementações Futuras

### 🏷️ Sistema de "Tags"
- **Objetivo**: Guiar o tom e o conteúdo dos comentários automáticos via IA.
- **Funcionamento**: Permitir rotular perfis da Hunterlist com tags como:
  - `Geral`: Comentários padrão, elogios simples de treino.
  - `Provocador`: Comentários que desafiam o usuário ou instigam conversas.
  - `Especialista`: Comentários com termos técnicos ou dicas de execução.
- **Impacto**: Aumentar a taxa de engajamento real e evitar que o bot pareça "robótico" demais em perfis específicos.

### 📊 Painel de Métricas Avançado
- **Objetivo**: Visualizar o crescimento real de seguidores ganhos vs. interações feitas.
- **Impacto**: Validar a eficiência do "Hunter Engine".

### 📸 Galeria de Execuções
- **Objetivo**: Ver os treinos reais que o Agente comentou ultimamente com as fotos capturadas.
- **Impacto**: Feedback visual do "trabalho de campo" do Agente.

### 🌐 Servidor Pessoal (VPS) & Sincronização Dinâmica
- **Objetivo**: Hospedar o Hevy Agent em um servidor pessoal ou VPS 24/7 com execução 100% automatizada das tarefas de engajamento e limpeza.
- **Funcionamento**:
  - Tornar a URL/porta do servidor configurável nas extensões do Chrome ([content.js](file:///D:/Pessoal/05%20-%20Others/Projetos/Agents/Hevy%20Agent/extensions/chrome-extension/content.js) e [background.js](file:///D:/Pessoal/05%20-%20Others/Projetos/Agents/Hevy%20Agent/extensions/chrome-extension/background.js)).
  - A extensão local do usuário envia o token atualizado para o servidor na nuvem sempre que ele navega no Hevy.com.
  - O servidor executa as automações agendadas em background (via cron jobs) usando o token ativo sem precisar de Playwright ou senha na nuvem.
- **Impacto**: Automação contínua e estável com zero intervenção manual e sem expor a senha no servidor.
