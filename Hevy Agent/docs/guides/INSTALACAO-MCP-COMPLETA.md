# 🚀 Instalação Completa dos MCPs

## 🎯 **MCPs que vamos instalar:**

1. **🏋️ Hevy MCP** - Acesso aos seus dados de treino
2. **🌐 Chrome DevTools MCP** - Controle do Chrome para testar a extensão

---

## 📦 **1. Instalação via NPX (Recomendado)**

### **Teste rápido:**
```bash
# Testa o Hevy MCP
npx -y hevy-mcp

# Testa o Chrome DevTools MCP  
npx -y chrome-devtools-mcp@latest
```

---

## ⚙️ **2. Configuração no Kiro**

### **Passo a passo:**
1. **Abra o Kiro**
2. **Vá em Settings** → **Configure MCP** 
3. **Clique em "Open Workspace MCP Config"** ou **"Open User MCP Config"**
4. **Cole a configuração** do arquivo `mcp-config-completo.json`
5. **Salve o arquivo**
6. **Reinicie o Kiro**

### **Configuração completa:**
```json
{
  "mcpServers": {
    "hevy-mcp": {
      "command": "npx",
      "args": ["-y", "hevy-mcp"],
      "env": {
        "HEVY_API_KEY": "80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5"
      }
    },
    "chrome-devtools": {
      "command": "npx",
      "args": ["-y", "chrome-devtools-mcp@latest"]
    }
  }
}
```

---

## 🧪 **3. Teste dos MCPs**

### **Comandos para testar no Kiro:**

#### **🏋️ Teste do Hevy MCP:**
```
Mostre meus últimos 3 treinos do Hevy
```

#### **🌐 Teste do Chrome DevTools MCP:**
```
Abra o Chrome e navegue para https://hevy.com
```

#### **🎯 Teste combinado (Extensão + Chrome):**
```
1. Abra o Chrome e vá para hevy.com
2. Tire um screenshot da página
3. Mostre meus dados do Hevy
```

---

## 🔧 **4. Configurações Avançadas**

### **Chrome DevTools com opções:**
```json
{
  "chrome-devtools": {
    "command": "npx",
    "args": [
      "-y", 
      "chrome-devtools-mcp@latest",
      "--headless=false",
      "--viewport=1920x1080"
    ]
  }
}
```

### **Hevy MCP com debug:**
```json
{
  "hevy-mcp": {
    "command": "npx",
    "args": ["-y", "hevy-mcp"],
    "env": {
      "HEVY_API_KEY": "80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5",
      "DEBUG": "*"
    }
  }
}
```

---

## 🎯 **5. Casos de Uso Poderosos**

### **🧪 Testar sua extensão automaticamente:**
```
1. Abra o Chrome e navegue para hevy.com
2. Aguarde a página carregar
3. Tire um screenshot
4. Clique com botão direito em um usuário
5. Tire outro screenshot do menu contextual
6. Verifique se os indicadores visuais aparecem
```

### **📊 Análise completa:**
```
1. Mostre meus dados do Hevy (workouts, rotinas)
2. Abra o hevy.com no Chrome
3. Teste a extensão visualmente
4. Compare os dados da API com o que aparece no site
```

### **🔍 Debug da extensão:**
```
1. Abra hevy.com no Chrome
2. Abra o console do DevTools
3. Verifique os logs da extensão
4. Teste as funcionalidades passo a passo
```

---

## ⚠️ **6. Troubleshooting**

### **Se o Hevy MCP não conectar:**
```bash
# Verifica se a API key está correta
curl -H "api-key: 80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5" \
     https://api.hevyapp.com/v1/workouts/count
```

### **Se o Chrome DevTools não funcionar:**
```bash
# Verifica se o Node.js está atualizado
node --version  # Deve ser v20+

# Testa instalação
npx -y chrome-devtools-mcp@latest --help
```

### **Se o Kiro não reconhecer:**
1. **Verifique** se o arquivo JSON está válido
2. **Reinicie** o Kiro completamente
3. **Verifique** os logs do MCP no Kiro
4. **Teste** cada MCP individualmente

---

## 🎉 **7. Comandos de Exemplo**

### **Workflow completo de teste:**
```
Vou testar minha extensão do Hevy:

1. Mostre meus últimos treinos do Hevy
2. Abra o Chrome e navegue para hevy.com  
3. Aguarde carregar e tire um screenshot
4. Simule um clique direito em um perfil de usuário
5. Verifique se o menu contextual da extensão aparece
6. Tire outro screenshot
7. Analise se os indicadores visuais estão funcionando
```

---

## 🚀 **Próximos Passos:**

1. **📥 Instale** os MCPs no Kiro
2. **🧪 Teste** cada um individualmente  
3. **🎯 Use** comandos combinados
4. **🔧 Debug** sua extensão automaticamente
5. **📊 Analise** dados reais vs. interface

**Agora você tem controle total do Chrome + acesso aos dados do Hevy!** 🎯