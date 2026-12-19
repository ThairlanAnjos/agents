# 🤝 Guia de Contribuição

Obrigado por considerar contribuir com o Hevy Followers Manager! 

## 📋 Como Contribuir

### 1. Reportar Bugs

Se encontrou um bug, abra uma [issue](https://github.com/seu-usuario/hevy-followers-manager/issues) com:

- **Título claro** descrevendo o problema
- **Passos para reproduzir** o bug
- **Comportamento esperado** vs **comportamento atual**
- **Screenshots** (se aplicável)
- **Ambiente**: SO, versão do Python, navegador

**Template de Bug Report:**

```markdown
## Descrição
[Descrição clara do bug]

## Passos para Reproduzir
1. Execute o script
2. ...
3. Erro aparece

## Comportamento Esperado
[O que deveria acontecer]

## Comportamento Atual
[O que está acontecendo]

## Ambiente
- SO: Windows 11
- Python: 3.13.7
- Navegador: Edge 143.0
- Selenium: 4.39.0
```

### 2. Sugerir Melhorias

Tem uma ideia? Abra uma [issue](https://github.com/seu-usuario/hevy-followers-manager/issues) com:

- **Título descritivo**
- **Descrição detalhada** da funcionalidade
- **Casos de uso** - por que seria útil?
- **Exemplos** de como funcionaria

### 3. Contribuir com Código

#### Passo a Passo

1. **Fork** o repositório
2. **Clone** seu fork
   ```bash
   git clone https://github.com/seu-usuario/hevy-followers-manager.git
   cd hevy-followers-manager
   ```

3. **Crie uma branch** para sua feature
   ```bash
   git checkout -b feature/minha-feature
   ```

4. **Faça suas alterações**
   - Siga o estilo de código existente
   - Adicione comentários quando necessário
   - Teste suas mudanças

5. **Commit** suas mudanças
   ```bash
   git add .
   git commit -m "feat: adiciona minha feature"
   ```

6. **Push** para seu fork
   ```bash
   git push origin feature/minha-feature
   ```

7. **Abra um Pull Request**
   - Descreva suas mudanças
   - Referencie issues relacionadas
   - Aguarde review

## 📝 Padrões de Código

### Estilo Python

- Siga [PEP 8](https://pep8.org/)
- Use nomes descritivos para variáveis e funções
- Adicione docstrings para funções
- Máximo 100 caracteres por linha

**Exemplo:**

```python
def extract_token_from_browser():
    """
    Conecta no navegador Edge que já está aberto e extrai o token.
    
    Returns:
        bool: True se token foi extraído com sucesso, False caso contrário.
    """
    global TOKEN_PURO
    # ... código
```

### Commits

Use [Conventional Commits](https://www.conventionalcommits.org/):

- `feat:` - Nova funcionalidade
- `fix:` - Correção de bug
- `docs:` - Mudanças na documentação
- `style:` - Formatação, ponto e vírgula, etc
- `refactor:` - Refatoração de código
- `test:` - Adicionar testes
- `chore:` - Manutenção

**Exemplos:**
```bash
feat: adiciona suporte para Firefox
fix: corrige extração de token do Chrome
docs: atualiza README com novos exemplos
refactor: melhora função de unfollow
```

## 🧪 Testes

Antes de submeter um PR:

1. **Teste manualmente** suas mudanças
2. **Verifique** se não quebrou funcionalidades existentes
3. **Teste** em diferentes cenários

## 📚 Documentação

Se adicionar uma nova feature:

- Atualize o `README.md`
- Adicione exemplos de uso
- Atualize o `CHANGELOG.md`
- Adicione comentários no código

## 🔍 Code Review

Todos os PRs passam por review. Esperamos:

- ✅ Código limpo e legível
- ✅ Funcionalidade testada
- ✅ Documentação atualizada
- ✅ Commits bem descritos

## 💡 Ideias de Contribuição

Não sabe por onde começar? Aqui estão algumas ideias:

### Fácil
- [ ] Melhorar mensagens de erro
- [ ] Adicionar mais emojis nos logs
- [ ] Corrigir typos na documentação
- [ ] Adicionar exemplos no README

### Médio
- [ ] Adicionar suporte para Chrome
- [ ] Criar modo dry-run (simular sem executar)
- [ ] Adicionar estatísticas de execução
- [ ] Melhorar tratamento de erros

### Difícil
- [ ] Criar interface gráfica (GUI)
- [ ] Adicionar sistema de agendamento
- [ ] Implementar multi-conta
- [ ] Criar dashboard com gráficos

## 🎯 Prioridades

Atualmente, estamos focados em:

1. 🔧 Melhorar estabilidade
2. 📚 Expandir documentação
3. 🧪 Adicionar testes automatizados
4. 🎨 Criar interface gráfica

## ❓ Dúvidas?

- Abra uma [issue](https://github.com/seu-usuario/hevy-followers-manager/issues)
- Entre em contato via [email]

## 📜 Código de Conduta

Seja respeitoso e profissional. Não toleramos:

- ❌ Linguagem ofensiva
- ❌ Assédio de qualquer tipo
- ❌ Spam ou autopromoção
- ❌ Comportamento não profissional

## 🙏 Agradecimentos

Obrigado por contribuir! Cada contribuição, por menor que seja, é muito apreciada.

---

**Happy Coding!** 🚀
