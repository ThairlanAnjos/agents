# 🤖 Hevy Agent - Memorando de Desenvolvimento

Este documento registra o progresso da migração dos scripts Python para a extensão do navegador e as regras de negócio implementadas.

## ✅ O que já foi feito (Concluído)

### 1. Interface e Identidade
- **Dashboard Profissional:** Uma página dedicada organizada por abas (Limpeza, Social, Frozen, Atividade, Config).
- **Popup Minimalista:** Interface limpa apenas com status de login e botão para abrir o Dashboard.
- **Identidade Visual:** Integração do logo SVG oficial no ícone da barra, popup e dashboard.
- **Efeitos Visuais:** Efeito de neve caindo e barra azul moderna para usuários na "geladeira".

### 2. Gestão de Seguidores (Baseado no `followers_manager.py`)
- **Analisador de Reciprocidade:** Identifica quem você segue mas não te segue de volta.
- **Bulk Unfollow:** Remoção em massa com limite de segurança (máx 50) e delay aleatório (2-5s) para evitar banimento.
- **Snapshot Sync:** Sincronização automática em background (a cada 30 min) para detectar unfollows feitos pelo celular e adicioná-los à Frozen List.

### 3. Regras de Listas (A "Constituição" do Agent)
- **Frozen List (Geladeira):** Trava de 90 dias para não seguir de volta quem foi removido.
- **Whitelist (Proteção):** Usuários protegidos nunca entram na Frozen List e são pulados no Bulk Unfollow.
- **Blacklist (Banimento):** Unfollow automático imediato + Bloqueio total de tentativa de seguir de volta.
- **Regra Máxima:** Se um usuário entra na Whitelist ou Blacklist, ele é **automaticamente removido** da Frozen List.

### 4. Inteligência Social (Baseado no `likes_follower_api.py`)
- **Super Fans:** Analisador que minera os últimos 15 treinos e ranqueia os usuários que mais te dão suporte com curtidas.

### 5. Monitoramento e Logs
- **Aba de Atividade:** Registro detalhado de todas as ações tomadas pelo Agent (Login, Unfollow, Listas).
- **Histórico de Stats:** Monitoramento diário da contagem de seguidores e seguindo.

---

## 🛠️ Detalhes Técnicos (Para Referência)
- **Sniffer de Rede:** A extensão captura o token `Authorization` "no voo" usando `chrome.webRequest`.
- **APIs Utilizadas:**
  - `api.hevyapp.com/v1/workouts`: Para buscar treinos.
  - `api.hevyapp.com/workout_likes/[id]`: Para minerar curtidas.
  - `api.hevyapp.com/follow/[username]`: `DELETE` para unfollow real.
  - `api.hevyapp.com/users/current`: Para identificação de perfil.

---

## ⏳ O que falta fazer (Próximos Passos)

### 1. Criador de Treinos (Baseado no `workout_creator.py` e `workout_template.py`)
- Criar aba **"Treinos"** no Dashboard.
- **Assistente de IA:** Gerador de prompt formatado para pedir treinos ao ChatGPT/Claude.
- Funcionalidade para importar treinos via JSON e salvar direto na conta.

### 2. Radar de Crescimento (Baseado no `workout_followers.py` e `likes_follower_api.py`)
- **Radar de Atletas:** Filtrar usuários públicos por força (ex: quem faz Supino > 100kg).
- **Auto-Follow de Fãs:** Botão para seguir de volta seus Super Fans automaticamente.
- **Prospecção Inteligente:** Seguir pessoas que curtem posts de atletas similares.

### 3. Exportador e Analista de Dados
- Exportar histórico de treinos para CSV/JSON.
- Gráfico de volume de treino semanal direto no Dashboard.

---
**Última atualização:** 05 de Abril de 2026
**Status:** Versão 1.0 (Estável)
