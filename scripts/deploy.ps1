[CmdletBinding()]
param(
    [ValidatePattern('^[A-Za-z]$')]
    [string]$DriveLetter
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$firmwareRoot = Join-Path $projectRoot 'firmware'

if (-not $DriveLetter) {
    $circuitPy = Get-Volume | Where-Object { $_.FileSystemLabel -eq 'CIRCUITPY' } | Select-Object -First 1
    if (-not $circuitPy) {
        throw 'No CIRCUITPY volume is mounted. Connect the MEMENTO with a data-capable USB cable and retry.'
    }
    $DriveLetter = $circuitPy.DriveLetter
}

$targetRoot = "$DriveLetter`:\"
if (-not (Test-Path $targetRoot)) {
    throw "Drive $DriveLetter`: is unavailable."
}

# Preserve the prior entry-point before changing the device.  The backup is ignored by Git.
$existingCode = Join-Path $targetRoot 'code.py'
if (Test-Path $existingCode) {
    $stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
    $backupDir = Join-Path $projectRoot "device-backups\$stamp"
    New-Item -ItemType Directory -Path $backupDir -Force | Out-Null
    Copy-Item -LiteralPath $existingCode -Destination (Join-Path $backupDir 'code.py') -Force
    $existingBoot = Join-Path $targetRoot 'boot.py'
    if (Test-Path $existingBoot) {
        Copy-Item -LiteralPath $existingBoot -Destination (Join-Path $backupDir 'boot.py') -Force
    }
    Write-Host "Backed up existing entry-point to $backupDir"
}

$deviceLib = Join-Path $targetRoot 'lib'
if (-not (Test-Path $deviceLib)) {
    New-Item -ItemType Directory -Path $deviceLib | Out-Null
}
if (-not (Test-Path (Join-Path $deviceLib 'adafruit_pycamera'))) {
    Write-Warning 'adafruit_pycamera was not found on the device. Install the official MEMENTO starter bundle before booting RE:MEM.'
}

# Copy support code first; code.py is intentionally last because saving it triggers CircuitPython reload.
$sourcePackage = Join-Path $firmwareRoot 'remem'
$targetPackage = Join-Path $deviceLib 'remem'
New-Item -ItemType Directory -Path $targetPackage -Force | Out-Null
$stalePycache = Join-Path $targetPackage '__pycache__'
if (Test-Path $stalePycache) {
    Remove-Item -LiteralPath $stalePycache -Recurse -Force
}
Get-ChildItem -Path $sourcePackage -Recurse -File |
    Where-Object {
        $_.Extension -notin @('.pyc', '.pyo') -and
        $_.FullName -notmatch '([\\/])__pycache__([\\/]|$)'
    } |
    ForEach-Object {
        $relativePath = $_.FullName.Substring($sourcePackage.Length).TrimStart('\', '/')
        $destPath = Join-Path $targetPackage $relativePath
        $destDir = Split-Path -Parent $destPath
        if (-not (Test-Path $destDir)) {
            New-Item -ItemType Directory -Path $destDir -Force | Out-Null
        }
        Copy-Item -LiteralPath $_.FullName -Destination $destPath -Force
    }
Copy-Item -LiteralPath (Join-Path $firmwareRoot 'code.py') -Destination $existingCode -Force

Write-Host "RE:MEM deployed to $targetRoot"
Write-Host 'Wait for the device to reload, then check its serial console for startup output.'
