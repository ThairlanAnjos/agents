# -----------------------------------------------------------------
# HEVY AGENT - Setup da Extensao (executar uma unica vez)
#
# O que este script faz:
#   1. Pede o ID da extensao instalada no Chrome/Edge
#   2. Gera o manifest do Native Host com os caminhos corretos
#   3. Registra o Native Host no Windows Registry
#
# Apos rodar, a extensao podera iniciar os servicos sozinha.
# -----------------------------------------------------------------

$ErrorActionPreference = "Stop"

# Caminhos
$projectRoot   = Split-Path -Parent $PSScriptRoot
$servicesDir   = Join-Path $projectRoot "services"
$manifestPath  = Join-Path $servicesDir "com.hevy_agent.launcher.json"
$wrapperPath   = Join-Path $servicesDir "hevy_native_host_wrapper.bat"
$pythonExe     = Join-Path $projectRoot ".venv\Scripts\python.exe"

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  HEVY AGENT - Setup da Extensao" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# --- Validacoes ---

if (-not (Test-Path $pythonExe)) {
    Write-Host "[ERRO] Python nao encontrado em: $pythonExe" -ForegroundColor Red
    Write-Host "       Execute: python -m venv .venv" -ForegroundColor Yellow
    Read-Host "Pressione Enter para sair"
    exit 1
}

if (-not (Test-Path $wrapperPath)) {
    Write-Host "[ERRO] Wrapper nao encontrado: $wrapperPath" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}

Write-Host "[OK] Python encontrado: $pythonExe" -ForegroundColor Green
Write-Host "[OK] Wrapper encontrado: $wrapperPath" -ForegroundColor Green
Write-Host ""

# --- Pedir ID da Extensao ---

Write-Host "Para encontrar o ID da extensao:" -ForegroundColor Yellow
Write-Host "  1. Abra chrome://extensions (ou edge://extensions)" -ForegroundColor Gray
Write-Host "  2. Ative 'Modo de desenvolvedor'" -ForegroundColor Gray
Write-Host "  3. Encontre 'Hevy Agent' e copie o ID" -ForegroundColor Gray
Write-Host "     (algo como: abcdefghijklmnopqrstuvwxyz123456)" -ForegroundColor Gray
Write-Host ""

$extensionId = Read-Host "Cole o ID da extensao aqui"

if ([string]::IsNullOrWhiteSpace($extensionId)) {
    Write-Host "[ERRO] ID nao pode ser vazio!" -ForegroundColor Red
    Read-Host "Pressione Enter para sair"
    exit 1
}

$extensionId = $extensionId.Trim().ToLower()

Write-Host ""
Write-Host "[OK] ID da extensao: $extensionId" -ForegroundColor Green

# --- Gerar Manifest do Native Host ---

$wrapperPathEscaped = $wrapperPath -replace '\\', '\\\\'

$manifestContent = @"
{
  "name": "com.hevy_agent.launcher",
  "description": "Hevy Agent - Inicia servicos locais via extensao do navegador",
  "path": "$wrapperPathEscaped",
  "type": "stdio",
  "allowed_origins": [
    "chrome-extension://$extensionId/"
  ]
}
"@

# Salvar com encoding UTF-8 sem BOM
$utf8NoBom = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllText($manifestPath, $manifestContent, $utf8NoBom)

Write-Host "[OK] Manifest gerado: $manifestPath" -ForegroundColor Green

# --- Registrar no Windows Registry ---

$nativeHostName = "com.hevy_agent.launcher"
$registryPaths = @(
    "HKCU:\Software\Google\Chrome\NativeMessagingHosts\$nativeHostName",
    "HKCU:\Software\Microsoft\Edge\NativeMessagingHosts\$nativeHostName"
)

foreach ($regPath in $registryPaths) {
    $parentPath = Split-Path $regPath -Parent
    if (-not (Test-Path $parentPath)) {
        New-Item -Path $parentPath -Force | Out-Null
    }
    if (-not (Test-Path $regPath)) {
        New-Item -Path $regPath -Force | Out-Null
    }
    Set-ItemProperty -Path $regPath -Name "(Default)" -Value $manifestPath

    if ($regPath -match "Chrome") {
        Write-Host "[OK] Registrado no Chrome" -ForegroundColor Green
    } else {
        Write-Host "[OK] Registrado no Edge" -ForegroundColor Green
    }
}

# --- Resultado ---

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "  Setup concluido com sucesso!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Proximos passos:" -ForegroundColor Yellow
Write-Host "  1. Feche e reabra o navegador completamente" -ForegroundColor Gray
Write-Host "  2. Clique no icone do Hevy Agent na barra de extensoes" -ForegroundColor Gray
Write-Host "  3. Clique em 'Iniciar Servicos'" -ForegroundColor Gray
Write-Host ""
Write-Host "Dica: Se mudou algo na extensao, recarregue-a em" -ForegroundColor Yellow
Write-Host "      chrome://extensions e rode este script de novo." -ForegroundColor Yellow
Write-Host ""

Read-Host "Pressione Enter para sair"
