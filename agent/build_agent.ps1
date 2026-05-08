# build_agent.ps1
# Скрипт сборки sollarix-agent.exe
# Запускать из папки agent/
#
# Требования:
#   - Python 3.11+ (https://python.org/downloads) → при установке включи "Add to PATH"
#   - Или uv (https://docs.astral.sh/uv/getting-started/installation/)

$ErrorActionPreference = "Stop"
$AgentDir = $PSScriptRoot
$DistDir  = Join-Path $AgentDir "dist"

Write-Host "🔨 Sollarix Agent Builder" -ForegroundColor Cyan
Write-Host "=========================" -ForegroundColor Cyan

# ── Ищем Python ──────────────────────────────────────────────
$pythonCmd = $null
foreach ($candidate in @("python3.11", "python3", "python", "py")) {
    try {
        $ver = & $candidate --version 2>&1
        if ($ver -match "Python 3\.(1[1-9]|[2-9]\d)") {
            $pythonCmd = $candidate
            Write-Host "✅ Найден: $ver ($candidate)" -ForegroundColor Green
            break
        }
    } catch { }
}

if (-not $pythonCmd) {
    Write-Host "❌ Python 3.11+ не найден!" -ForegroundColor Red
    Write-Host ""
    Write-Host "Установи Python: https://python.org/downloads" -ForegroundColor Yellow
    Write-Host "Во время установки включи опцию 'Add Python to PATH'" -ForegroundColor Yellow
    exit 1
}

# ── Создаём venv ─────────────────────────────────────────────
$venvDir = Join-Path $AgentDir ".venv-build"
if (-not (Test-Path $venvDir)) {
    Write-Host "📦 Создаём виртуальное окружение..." -ForegroundColor Cyan
    & $pythonCmd -m venv $venvDir
}

$pip = Join-Path $venvDir "Scripts\pip.exe"
$pyinstaller = Join-Path $venvDir "Scripts\pyinstaller.exe"

# ── Устанавливаем зависимости ─────────────────────────────────
Write-Host "📦 Устанавливаем зависимости..." -ForegroundColor Cyan
& $pip install --quiet --upgrade pip
& $pip install --quiet pyinstaller watchdog httpx pyyaml colorlog

# ── Собираем exe ─────────────────────────────────────────────
Write-Host "⚙️  Собираем .exe..." -ForegroundColor Cyan
Set-Location $AgentDir

& $pyinstaller agent.spec --clean --noconfirm

# ── Результат ────────────────────────────────────────────────
$exePath = Join-Path $DistDir "sollarix-agent.exe"
if (Test-Path $exePath) {
    $sizeMB = [math]::Round((Get-Item $exePath).Length / 1MB, 1)
    Write-Host ""
    Write-Host "✅ Готово!" -ForegroundColor Green
    Write-Host "   $exePath ($sizeMB MB)" -ForegroundColor Green
    Write-Host ""
    Write-Host "📋 Распакуй рядом с exe:" -ForegroundColor Cyan
    Write-Host "   config.yaml  (скопируй из config.example.yaml и заполни)" -ForegroundColor White
    Write-Host ""
    Write-Host "🚀 Запуск: sollarix-agent.exe" -ForegroundColor Cyan
    Write-Host "   или:    sollarix-agent.exe C:\path\to\config.yaml" -ForegroundColor Cyan

    # Открываем папку dist
    explorer.exe $DistDir
} else {
    Write-Host "❌ Сборка не удалась. Проверь вывод выше." -ForegroundColor Red
    exit 1
}
