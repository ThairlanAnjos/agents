# 🚀 Configuração Completa - Hevy Agent + API Real

Sua API key: `80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5`

## ✅ **1. Extensão Atualizada**

A extensão agora usa sua **API key real** do Hevy e mostra:
- ✅ **Dados reais** dos seus workouts
- ✅ **Estatísticas reais** (total de treinos, rotinas)
- ✅ **Indicadores visuais** (faixas coloridas)
- ✅ **Gerenciamento de listas** (frozen, whitelist, blacklist)

### **Como testar:**
1. **Recarregue a extensão** em `chrome://extensions/`
2. **Abra o dashboard** da extensão
3. **Clique em "Analisar Dados"**
4. **Veja suas estatísticas reais** do Hevy!

## 🤖 **2. MCP Server do Hevy (Opcional)**

Para usar com assistentes AI (Claude, Cursor, etc.):

### **Instalação:**
```bash
# Instalar o MCP server
npm install -g hevy-mcp

# Ou usar diretamente
npx -y hevy-mcp
```

### **Configuração no Kiro:**
1. Abra as configurações do Kiro
2. Vá em **MCP Servers**
3. Adicione a configuração do arquivo `hevy-mcp-config.json`

### **Configuração no Claude Desktop:**
Adicione no arquivo `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "hevy-mcp": {
      "command": "npx",
      "args": ["-y", "hevy-mcp"],
      "env": {
        "HEVY_API_KEY": "80b5cc3b-0c3b-4e91-8c9c-8b1b4dc36eb5"
      }
    }
  }
}
```

## 🧪 **3. Teste da API Real**

Execute o arquivo `test-real-api.js` no console do background script:

1. **Abra** `chrome://extensions/`
2. **Clique** em "Inspecionar visualizações" → "service worker"
3. **Cole** o conteúdo do arquivo `test-real-api.js`
4. **Pressione** Enter
5. **Veja** seus dados reais do Hevy!

## 📊 **4. O que você pode fazer agora:**

### **Com a Extensão:**
- ✅ **Ver dados reais** dos seus treinos
- ✅ **Gerenciar listas** visualmente no site
- ✅ **Sinalizar usuários** com faixas coloridas
- ✅ **Organizar** frozen list, whitelist, blacklist

### **Com o MCP Server:**
- ✅ **Analisar treinos** via AI
- ✅ **Criar rotinas** automaticamente
- ✅ **Buscar exercícios** por comando
- ✅ **Gerenciar dados** via chat

### **Comandos de exemplo para AI:**
```
"Mostre meus últimos 5 treinos"
"Crie uma rotina de push/pull/legs"
"Quantos treinos fiz este mês?"
"Quais são meus exercícios favoritos?"
```

## 🎯 **5. Próximos Passos Sugeridos:**

1. **Teste a extensão** com dados reais
2. **Configure o MCP** se quiser usar AI
3. **Use scripts Python** para automação de unfollow
4. **Combine tudo** para um workflow completo

## 🔧 **6. Troubleshooting**

### **Se a API não funcionar:**
- Verifique se você tem **Hevy PRO**
- Confirme que a **API key está correta**
- Teste no console com `test-real-api.js`

### **Se a extensão der erro:**
- **Recarregue** a extensão
- **Abra o console** do background script
- **Verifique** os logs de erro

### **Se o MCP não conectar:**
- Verifique se **Node.js** está instalado
- Confirme a **configuração JSON**
- Teste com `npx -y hevy-mcp` no terminal

---

**🎉 Agora você tem acesso completo à API real do Hevy!**

Sua extensão mostra dados reais, você pode usar AI para analisar treinos, e manter o workflow de gerenciamento visual de listas.

**Teste e me diga como está funcionando!** 🚀