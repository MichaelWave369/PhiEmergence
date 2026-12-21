$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try { python -m phiemergence.observatory @args; exit $LASTEXITCODE } finally { Pop-Location }
