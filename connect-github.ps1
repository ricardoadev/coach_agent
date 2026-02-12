# Script para conectar repositório local ao GitHub
# Execute após criar o repositório no GitHub

param(
    [Parameter(Mandatory=$true)]
    [string]$GitHubUser,
    
    [Parameter(Mandatory=$false)]
    [string]$RepoName = "coah_agent"
)

Write-Host "Conectando ao GitHub..." -ForegroundColor Green
Write-Host "Usuário: $GitHubUser" -ForegroundColor Cyan
Write-Host "Repositório: $RepoName" -ForegroundColor Cyan
Write-Host ""

# Verificar se já existe remote
$existingRemote = git remote get-url origin 2>$null
if ($existingRemote) {
    Write-Host "Já existe um remote 'origin': $existingRemote" -ForegroundColor Yellow
    $overwrite = Read-Host "Deseja substituir? (s/N)"
    if ($overwrite -ne "s") {
        Write-Host "Operação cancelada." -ForegroundColor Red
        exit
    }
    git remote remove origin
}

# Adicionar remote
Write-Host "Adicionando remote..." -ForegroundColor Yellow
git remote add origin "https://github.com/$GitHubUser/$RepoName.git"

# Renomear branch para main
Write-Host "Renomeando branch para main..." -ForegroundColor Yellow
git branch -M main

# Push
Write-Host "Enviando código para o GitHub..." -ForegroundColor Yellow
git push -u origin main

if ($LASTEXITCODE -eq 0) {
    Write-Host ""
    Write-Host "✓ Sucesso! Repositório conectado ao GitHub." -ForegroundColor Green
    Write-Host "Acesse: https://github.com/$GitHubUser/$RepoName" -ForegroundColor Cyan
} else {
    Write-Host ""
    Write-Host "✗ Erro ao enviar código. Verifique:" -ForegroundColor Red
    Write-Host "  1. O repositório foi criado no GitHub?" -ForegroundColor Yellow
    Write-Host "  2. Você tem permissão para fazer push?" -ForegroundColor Yellow
    Write-Host "  3. Você está autenticado no GitHub?" -ForegroundColor Yellow
}
