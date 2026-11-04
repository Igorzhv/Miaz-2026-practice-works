param([string]$Base = "http://localhost:8000")
Set-Location (Join-Path $PSScriptRoot "..")
python scripts/smoke_test.py $Base
exit $LASTEXITCODE
