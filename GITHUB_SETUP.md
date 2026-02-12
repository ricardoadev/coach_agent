# Comandos para conectar ao GitHub

## Passo 1: Criar repositório no GitHub
1. Acesse: https://github.com/new
2. Nome: `coah_agent` (ou outro de sua preferência)
3. Descrição: "Agente de IA para análise pós-treino de corrida"
4. Escolha Público ou Privado
5. **NÃO** marque "Add a README file"
6. Clique em "Create repository"

## Passo 2: Conectar repositório local ao GitHub

Após criar o repositório, execute os comandos abaixo substituindo `SEU_USUARIO` pelo seu usuário do GitHub:

```bash
# Conectar ao repositório remoto
git remote add origin https://github.com/SEU_USUARIO/coah_agent.git

# Renomear branch para main (padrão do GitHub)
git branch -M main

# Enviar código para o GitHub
git push -u origin main
```

## Exemplo completo (substitua SEU_USUARIO):
```bash
git remote add origin https://github.com/SEU_USUARIO/coah_agent.git
git branch -M main
git push -u origin main
```

## Verificar se está conectado:
```bash
git remote -v
```

## Para futuras atualizações:
```bash
git add .
git commit -m "Descrição das mudanças"
git push
```
