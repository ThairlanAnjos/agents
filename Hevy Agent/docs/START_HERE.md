# 🚀 INÍCIO RÁPIDO - Hevy Agent

Você está perdido? Vem comigo! 👇

---

## ⏱️ Setup (5 minutos, primeira vez)

### Passo 1️⃣ - Instalar Extensão Chrome
```
1. Abra: chrome://extensions
2. Ative: "Modo do desenvolvedor" (canto superior direito)
3. Clique: "Carregar extensão não empacotada"
4. Selecione: extensions/chrome-extension
```

### Passo 2️⃣ - Registrar Native Host (Admin)
```
1. Procure por: "Prompt de Comando" (Windows)
2. Clique com direito: "Executar como administrador"
3. Navegue: cd "d:\Pessoal\05 - Others\Projetos\Hevy Agent"
4. Execute: services\setup-native-host.bat
5. Aguarde: ✅ confirmação aparecerá
```

### Passo 3️⃣ - Iniciar Serviço
```
1. Execute: services\start-hevy-service.bat
2. Uma janela abre
3. Pode deixar em background (não feche!)
4. Pronto! ✅
```

---

## 📅 Todos os Dias - Usar

1. Clique no ícone 🏋️ (extensão Chrome, canto superior direito)
2. Popup mostra status
3. Se estiver 🔴 offline, clique "Iniciar Serviços"
4. Aguarde 3-5 segundos
5. Dashboard abre no navegador automático
6. Pronto! Use normalmente ✅

---

## 🗂️ Arquivos Importantes

| Arquivo | Onde | O Quê |
|---------|------|-------|
| **start-hevy-service.bat** | `services/` | 🚀 **PRINCIPAL** - Execute pra iniciar |
| **setup-native-host.bat** | `services/` | ⚙️ Setup (admin) - Execute 1x |
| **extensions/chrome-extension** | `extensions/` | 🔌 Extensão Chrome |
| **PROJECT_STRUCTURE.md** | `./` | 📋 Mapa completo do projeto |
| **guides/QUICK-START-EXTENSION.md** | `./` | 📖 Documentação extensa |

---

## ❓ Perguntas Frequentes

### "A extensão não funciona!"
```
1. Feche o Chrome
2. Execute: services\setup-native-host.bat (admin)
3. Reabra Chrome
```

### "Dashboard não abre!"
```
1. Verifique: start-hevy-service.bat está rodando
2. Se não, execute de novo
3. Aguarde 5 segundos
```

### "Preciso usar sem a extensão?"
```
1. Execute o backend: services\start-hevy-service.bat
2. Inicie o dashboard Next.js (se já não estiver rodando): npm run dev (dentro da pasta dashboard)
3. Acesse: http://localhost:3005 no navegador
```

### "Quero ver os logs?"
```
1. Abra: services\hevy-service.py direto (mostra output)
2. Ou procure em: logs/
```

---

## 📂 Estrutura (Simplificada)

```
Hevy Agent/
├── 🔌 extensions/chrome-extension/  ← Seu launcher visual
├── 📦 services/                    ← Scripts de inicialização
├── 🛠️ utils/                       ← Testes e utilitários
├── 📚 docs/                        ← Documentação
├── 💻 scripts/                     ← Código principal (não mexa!)
└── ... (config, data, logs, output, templates)
```

---

## ✅ Checklist Pós-Setup

- [ ] Extensão instalada (`extensions/chrome-extension`)
- [ ] Native Host registrado (`setup-native-host.bat`)
- [ ] Serviço rodando (`start-hevy-service.bat`)
- [ ] Clique no ícone 🏋️ = Popup aparece
- [ ] Botão "Iniciar" funciona
- [ ] Dashboard abre no navegador

---

## 🎯 Próximos Passos

1. **Faça o setup acima** ⬆️
2. **Leia**: `PROJECT_STRUCTURE.md`
3. **Leia**: `QUICK-START-EXTENSION.md`
4. **Aproveite!** 🎉

---

**Pronto?** Vá para o [Setup Rápido](#-setup-5-minutos-primeira-vez) acima!

**Dúvidas?** Veja [Perguntas Frequentes](#-perguntas-frequentes)
