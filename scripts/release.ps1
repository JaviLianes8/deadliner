# Build and validate without publishing by default. Run scripts/check.ps1 first.
[CmdletBinding()]
param([switch]$Upload)

$ErrorActionPreference = "Stop"
$root = Split-Path $PSScriptRoot -Parent
$dist = Join-Path ([System.IO.Path]::GetTempPath()) ("deadliner-" + [guid]::NewGuid())
New-Item -ItemType Directory -Path $dist | Out-Null
Push-Location $root
try {
    python -m build --outdir $dist
    if ($LASTEXITCODE -ne 0) { throw "Build failed." }

    $wheels = @(Get-ChildItem -LiteralPath $dist -Filter "*.whl" -File)
    $sdists = @(Get-ChildItem -LiteralPath $dist -Filter "*.tar.gz" -File)
    if ($wheels.Count -ne 1 -or $sdists.Count -ne 1) {
        throw "Expected one freshly built wheel and one source archive."
    }

    $wheel = $wheels[0].FullName
    $sdist = $sdists[0].FullName
    python -m twine check --strict $wheel $sdist
    if ($LASTEXITCODE -ne 0) { throw "Twine validation failed." }

    python scripts/release_check.py $wheel $sdist
    if ($LASTEXITCODE -ne 0) { throw "Exact-version registry preflight failed." }

    if ($Upload) {
        python -m twine upload $wheel $sdist
        if ($LASTEXITCODE -ne 0) { throw "Upload failed." }
    } else {
        Write-Host "Build and preflight passed. Nothing uploaded."
    }
} finally {
    Pop-Location
    Remove-Item -LiteralPath $dist -Recurse -Force
}
