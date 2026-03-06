# Ativa o venv e sobe o servidor (evita esquecer de ativar = ModuleNotFoundError)
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot
& "$projectRoot\.venv\Scripts\Activate.ps1"
python app.py
