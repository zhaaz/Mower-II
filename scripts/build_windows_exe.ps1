<#
.SYNOPSIS
Erzeugt die portable Windows-EXE von Mower Operator.

.DESCRIPTION
Verwendet die virtuelle Projektumgebung und bindet die Standardkonfiguration
ein. Die beschreibbare Laufzeitstruktur wird beim ersten Programmstart neben
der EXE unter data/ angelegt.
#>

[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$pythonExe = Join-Path $projectRoot ".venv\Scripts\python.exe"
$entryPoint = Join-Path $projectRoot "App\mower_operator_app.py"
$activeConfig = Join-Path $projectRoot "data\config\mower_config.json"
$configTemplate = Join-Path $projectRoot "config\mower_config.example.json"

if (-not (Test-Path -LiteralPath $pythonExe)) {
    throw "Projekt-Python nicht gefunden: $pythonExe"
}

if (-not (Test-Path -LiteralPath $configTemplate)) {
    throw "Standardkonfiguration nicht gefunden: $configTemplate"
}

if (-not (Test-Path -LiteralPath $activeConfig)) {
    throw "Aktuelle Laufzeitkonfiguration nicht gefunden: $activeConfig"
}

$pyInstallerArgs = @(
    "-m", "PyInstaller",
    "--noconfirm",
    "--clean",
    "--onefile",
    "--windowed",
    "--name", "MowerOperator",
    "--add-data", "data\config\mower_config.json;config",
    "--add-data", "config\mower_config.example.json;config",
    $entryPoint
)

Push-Location $projectRoot
try {
    & $pythonExe @pyInstallerArgs
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller wurde mit Exitcode $LASTEXITCODE beendet."
    }

    $exePath = Join-Path $projectRoot "dist\MowerOperator.exe"
    if (-not (Test-Path -LiteralPath $exePath)) {
        throw "Build abgeschlossen, aber EXE nicht gefunden: $exePath"
    }

    $exe = Get-Item -LiteralPath $exePath
    $distConfigDir = Join-Path $projectRoot "dist\data\config"
    New-Item -ItemType Directory -Path $distConfigDir -Force | Out-Null
    Copy-Item -LiteralPath $activeConfig -Destination (
        Join-Path $distConfigDir "mower_config.json"
    ) -Force

    Write-Host ("EXE erstellt: {0} ({1:N1} MB)" -f $exe.FullName, ($exe.Length / 1MB))
    Write-Host "Aktuelle Config kopiert: $distConfigDir\mower_config.json"
}
finally {
    Pop-Location
}
