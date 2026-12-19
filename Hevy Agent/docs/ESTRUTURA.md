# 📁 Estrutura do Projeto - Hevy Agent

## Visão Geral

O projeto foi reorganizado para uma estrutura modular, separando as funcionalidades de automação, interface web, extensão e serviços de backend.

```
Hevy Agent/
├── 🔌 extensions/              # Extensões de navegador
│   └── chrome-extension/       # Launcher visual do Hevy Agent
│
├── 💻 dashboard/               # Interface Web moderna (Next.js)
│   ├── src/app/                # Páginas e rotas
│   ├── src/components/         # Componentes React
│   └── public/                 # Assets estáticos
│
├── 📦 services/                # Backend e inicializadores
│   ├── api.py                  # API FastAPI (porta 7432)
│   ├── hevy_service.py         # Serviço principal (Streamlit opcional)
│   └── setup-native-host.bat   # Registro do host nativo para a extensão
│
├── 💻 scripts/                 # Automações Python (Core)
│   ├── followers_manager.py    # Gerenciador de seguidores
│   ├── workout_follower.py     # Segue usuários de um workout
│   ├── workouts_manager.py     # Exportação de treinos
│   └── workout_creator.py      # Importação de treinos
│
├── 📚 docs/                    # Documentação técnica e guias
│   ├── guides/                 # Guias detalhados
│   ├── research/               # Pesquisas e investigações
│   ├── design/                 # Sistema de design e indicadores
│   └── PROJECT_STRUCTURE.md    # Mapa completo do projeto
│
├── 📁 config/                  # Arquivos de configuração e settings
├── 📁 data/                    # Banco de dados local (JSONs) e perfil de navegador
├── 📁 logs/                    # Histórico de execuções e erros
├── 📁 output/                  # Relatórios gerados (JSON, HTML)
├── 📁 templates/               # Templates para relatórios e emails
├── 🛠️ utils/                   # Scripts de diagnóstico e utilitários
│
├── 📄 Hevy Agent.bat           # 🚀 Launcher principal (Dashboard + API)
├── 📄 requirements.txt         # Dependências globais Python
└── 📄 README.md                # 📚 Documentação de entrada
```

## 📄 Descrição das Pastas Principais

### 🔌 `extensions/chrome-extension`
Contém a extensão do Chrome que serve como ponto de entrada visual. Permite iniciar serviços e abrir o Dashboard com um clique. Comunica-se com o PC via Native Messaging.

### 💻 `dashboard`
Frontend construído com **Next.js 15** e **Tailwind CSS**. Oferece uma visão consolidada dos seus treinos, seguidores e configurações. Rodando por padrão na porta **3005**.

### 📦 `services`
Contém o backend em **FastAPI** que serve os dados para o Dashboard e processa as solicitações da extensão. Também contém scripts de "ponte" para comunicação entre o navegador e o sistema local.

### 💻 `scripts`
O "coração" das automações. Aqui estão os scripts que interagem diretamente com a API do Hevy ou via Selenium para realizar as tarefas de gerenciamento.

### 📁 `data`
Armazena dados persistentes como:
- `frozen_list.json`: Usuários que você não quer deixar de seguir.
- `hunter_interactions.json`: Log de interações do Hunter Engine.
- `browser_profile/`: Perfil isolado do navegador para manter o login.

### 📁 `config`
Centraliza configurações como `settings.json`, `avatars.json`, e as listas de `blacklist` e `hunterlist`.

## 📊 Fluxo de Comunicação

```
[ Extensão Chrome ] <--> [ Native Host ] <--> [ Backend API ]
                                                   ^
                                                   |
                                            [ Scripts/Core ]
                                                   |
                                            [ Dashboard Web ]
```

## 🛠️ Comandos de Inicialização

| Tarefa | Comando / Arquivo |
|--------|-------------------|
| **Iniciar Tudo** | `Hevy Agent.bat` |
| **Registrar Extensão** | `services/setup-native-host.bat` (Admin) |
| **Rodar Scripts** | `python scripts/[nome_do_script].py` |
| **Dashboard Dev** | `cd dashboard && npm run dev` |

---

**Nota:** Esta estrutura foi atualizada na versão 4.0 para suportar a arquitetura de Agente Híbrido.
