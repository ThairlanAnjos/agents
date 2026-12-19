# 📜 Histórico do Projeto - Hevy Agent

Registro de funcionalidades, arquitetura e evolução do agente de automação para Hevy.com.

---

## 🚀 Visão Geral
O **Hevy Agent** evoluiu de um conjunto de scripts Python para uma solução híbrida que inclui uma **Extensão para Google Chrome**, permitindo automação em tempo real, gerenciamento de seguidores e proteção de perfis favoritos.

## 🛠️ Funcionalidades Implementadas

### 1. Gerenciamento de Seguidores (Scripts Python)
- **`followers_manager.py`**: Analisa reciprocidade e realiza unfollow automático com limites randômicos (50-60 usuários/dia).
- **Whitelist & Blacklist**: Arquivos JSON para proteger usuários amigos ou banir perfis indesejados.
- **Extração de Token**: Automação via Selenium para extrair tokens de autenticação do Edge/Chrome em modo debug.

### 2. Extensão para Chrome (`chrome-extension/`)
- **Manifest V3**: Arquitetura moderna de extensões.
- **Autenticação Automática**: Captura o token de acesso (`Bearer`) e o username diretamente do site oficial.
- **Análise de Reciprocidade**: Popup para listar quem não te segue de volta com botão de Unfollow individual.
- **Frozen List**: Histórico persistente de todos os usuários que sofreram unfollow (via extensão ou manual).
- **Interface Nativa**: Injeção de botões de ação ("Whitelist" e "Blacklist") diretamente no perfil do usuário no Hevy.com, seguindo o design do site.
- **Gestão de Listas Exclusivas**: 
    - **Exclusividade Mútua**: Adicionar à Whitelist remove automaticamente da Blacklist (e vice-versa).
    - **Comportamento Toggle**: Botões alternam entre Adicionar/Remover com um único clique.
    - **Confirmações Obrigatórias**: Todas as ações (adicionar, remover ou mover entre listas) exigem confirmação explícita via diálogo nativo.
- **Proteção de Whitelist**: Alerta de confirmação caso o usuário tente dar unfollow em alguém protegido.
- **Tagging de Blacklist**: Identificação visual sutil (texto riscado e cor vermelha) para usuários bloqueados em qualquer página do site, sincronizada em tempo real.

### 3. Automação de Treinos
- **`workout_template.py`**: Gera prompts para IAs (ChatGPT/Claude) criarem treinos em JSON compatíveis com o Hevy.
- **`workout_creator.py`**: Upload automático de treinos via API oficial do Hevy.
- **`workouts_manager.py`**: Gestão e listagem de treinos existentes. Agora permite exportar treinos por períodos específicos (última semana, último mês, este ano, etc.) com salvamento automático em arquivos JSON descritivos.

---

## 📂 Estrutura de Arquivos Relevantes

### Configuração
- `config/whitelist.json`: Lista global de usuários protegidos.
- `config/blacklist.json`: Lista global de usuários bloqueados.

### Extensão
- `chrome-extension/manifest.json`: Configurações da extensão.
- `chrome-extension/content.js`: Injeção de botões, tagging e monitoramento de cliques.
- `chrome-extension/background.js`: Chamadas de API e gerenciamento do storage local.
- `chrome-extension/popup.html/js`: Interface de análise e Frozen List.

---

## 🎨 Decisões de Design (UI/UX)
- **Integração Nativa**: Botões no site usam o estilo "pílula" (pill-shaped), fontes nativas do sistema, caixa alta e cores semitransparentes para um visual profissional e integrado.
- **Layout de Ações**:
    - **Container**: Ocupa 100% da largura da div pai para garantir continuidade visual.
    - **Alinhamento**: Alinhado à esquerda (`flex-start`) para seguir o fluxo natural de leitura das informações do perfil.
    - **Bordas**: Removida a borda inferior; borda superior configurada com a cor `#eeeeee1a` para uma separação sutil e elegante.
- **Feedback Visual**: Cores sugestivas (Verde para Whitelist, Vermelho para Blacklist) e efeitos de elevação (`translateY`) no hover.
- **Segurança**: Uso de `setInterval` e `MutationObserver` para lidar com a navegação SPA (Single Page Application) do Hevy, garantindo que as ferramentas apareçam mesmo após rolagem infinita.

---
*Última atualização: 28 de Março de 2026*
