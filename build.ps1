# Build ThumbForge : PyInstaller one-dir + installateur Inno Setup.
# Usage: .\build.ps1 [-SkipInstaller]
param([switch]$SkipInstaller)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$venvPy = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path $venvPy) {
    $python = $venvPy
} elseif (Test-Path '..\disk-cleaner\.venv\Scripts\python.exe') {
    $python = (Resolve-Path '..\disk-cleaner\.venv\Scripts\python.exe').Path
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $python = (Get-Command python).Source
} else {
    throw 'Python introuvable (ni .venv local, ni python dans le PATH)'
}

$pyiArgs = @(
    '--noconfirm', '--clean', '--windowed',
    '--name', 'ThumbForge',
    '--icon', 'assets\icon.ico',
    '--add-data', 'assets;assets',
    '--exclude-module', 'PySide6.QtWebEngineCore',
    '--exclude-module', 'PySide6.QtWebEngineWidgets',
    '--exclude-module', 'PySide6.QtPdf',
    '--exclude-module', 'PySide6.QtQml',
    '--exclude-module', 'PySide6.QtQuick',
    '--exclude-module', 'PySide6.QtQuick3D',
    '--exclude-module', 'PySide6.QtMultimedia',
    '--exclude-module', 'PySide6.Qt3DCore'
)

Remove-Item (Join-Path $root 'ThumbForge.spec') -ErrorAction SilentlyContinue
Remove-Item (Join-Path $root 'dist\ThumbForge') -Recurse -Force -ErrorAction SilentlyContinue

& $python -m PyInstaller @pyiArgs main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller a echoue (code $LASTEXITCODE)" }

$exe = Join-Path $root 'dist\ThumbForge\ThumbForge.exe'
if ($SkipInstaller) {
    Write-Host "OK -> $exe (installateur Inno ignore)"
    exit 0
}

$iscc = Join-Path $env:LOCALAPPDATA 'Programs\Inno Setup 6\ISCC.exe'
if (-not (Test-Path $iscc)) {
    $iscc = (Get-ChildItem 'C:\Program Files (x86)\Inno Setup*\ISCC.exe' -ErrorAction SilentlyContinue | Select-Object -First 1).FullName
}
if (-not $iscc -or -not (Test-Path $iscc)) { throw 'ISCC.exe introuvable (Inno Setup 6)' }
& $iscc 'installer.iss'
if ($LASTEXITCODE -ne 0) { throw "ISCC a echoue (code $LASTEXITCODE)" }

$version = (Select-String -Path 'installer.iss' -Pattern '#define MyAppVersion "([^"]+)"').Matches[0].Groups[1].Value
$setup = Join-Path $root "installer\ThumbForge-Setup-$version.exe"
Write-Host "OK -> $setup"
