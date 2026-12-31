# Release Velopack : build PyInstaller + vpk pack/upload vers GitHub Releases.
# Exemples :
#   .\release.ps1 -NoUpload                              # pack local seulement -> .\Releases
#   $env:VPK_TOKEN = "ghp_..." ; .\release.ps1 -Repo sambonou21/thumbforge
param(
    [string]$Repo = "sambonou21/thumbforge",
    [string]$Version = "",
    [string]$Token = $env:VPK_TOKEN,
    [switch]$NoUpload
)
$ErrorActionPreference = 'Continue'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

if (-not $NoUpload -and -not $Token) {
    try {
        $filled = "protocol=https`nhost=github.com`n`n" | git credential fill 2>$null
        $line = $filled | Where-Object { $_ -match '^password=' } | Select-Object -First 1
        if ($line) { $Token = $line.Substring(9).Trim() }
    } catch { }
}

if (-not $Version) {
    $match = Select-String -Path 'main.py' -Pattern '^APP_VERSION\s*=\s*"([^"]+)"' | Select-Object -First 1
    if (-not $match) { throw 'APP_VERSION introuvable dans main.py' }
    $Version = $match.Matches[0].Groups[1].Value
}
if ($Version -notmatch '^\d+\.\d+\.\d+$') {
    throw "Version semver2 attendue (ex. 1.0.0), recue : $Version"
}
if (-not (Get-Command vpk -ErrorAction SilentlyContinue)) {
    throw 'vpk introuvable. Lance : dotnet tool install -g vpk --version 1.2.161 (puis ajoute %USERPROFILE%\.dotnet\tools au PATH)'
}
if (-not $NoUpload -and (-not $Repo -or -not $Token)) {
    throw '-Repo owner/repo et -Token (ou $env:VPK_TOKEN) requis (ou -NoUpload pour packer en local seulement)'
}

& (Join-Path $root 'build.ps1') -SkipInstaller
if ($LASTEXITCODE -ne 0) { throw 'build.ps1 -SkipInstaller a echoue' }

$repoUrl = if ($Repo) { "https://github.com/$Repo" } else { '' }

if (-not $NoUpload) {
    & vpk download github --repoUrl $repoUrl --token $Token
    if ($LASTEXITCODE -ne 0) {
        Write-Warning 'vpk download a echoue (normal pour la toute premiere release) : pack continue sans delta.'
    }
}

& vpk pack `
    --packId 'SWBS.ThumbForge' `
    --packVersion $Version `
    --packDir 'dist\ThumbForge' `
    --mainExe 'ThumbForge.exe' `
    --packTitle 'ThumbForge' `
    --packAuthors 'Sam Web Business Services (SWBS)' `
    --icon 'assets\icon.ico' `
    --outputDir 'Releases'
if ($LASTEXITCODE -ne 0) { throw "vpk pack a echoue (code $LASTEXITCODE)" }

if (-not $NoUpload) {
    & vpk upload github `
        --repoUrl $repoUrl `
        --token $Token `
        --outputDir 'Releases' `
        --publish `
        --releaseName "ThumbForge $Version" `
        --tag "v$Version"
    if ($LASTEXITCODE -ne 0) { throw "vpk upload a echoue (code $LASTEXITCODE)" }
    Write-Host "Release $Version publiee sur $repoUrl"
} else {
    Write-Host "Pack local OK -> $(Join-Path $root 'Releases')"
}
