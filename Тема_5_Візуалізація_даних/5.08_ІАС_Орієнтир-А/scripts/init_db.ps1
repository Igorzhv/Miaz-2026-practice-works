# Застосовує db/schema.sql до БД з DATABASE_URL (.env)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
if (Test-Path .env) {
    Get-Content .env | Where-Object { $_ -match '^\s*[^#].*=' } | ForEach-Object {
        $name, $value = $_ -split '=', 2
        Set-Item -Path "Env:$($name.Trim())" -Value $value.Trim()
    }
}
psql $env:DATABASE_URL -v ON_ERROR_STOP=1 -f db/schema.sql
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Write-Host "OK: схему застосовано"
