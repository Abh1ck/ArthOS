# Local only. Keep a persistent demo copy so chats never alter the original fixture.
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
$oldUrl = $env:ARTHOS_DATABASE_URL
$api = $null
try {
    if (-not (Test-Path -LiteralPath 'backend\.env')) {
        throw 'Set ARTHOS_DEMO_LOGIN_SECRET in backend\.env first. See README.md.'
    }
    $python = Join-Path $PSScriptRoot 'backend\.venv\Scripts\python.exe'
    & $python backend\scripts\prepare_demo.py
    if ($LASTEXITCODE -ne 0) { throw 'Unable to prepare local demo database.' }
    $env:ARTHOS_DATABASE_URL = 'sqlite:///./data/workspace.db'
    Push-Location backend
    try {
        & $python -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) { throw 'Workspace migration failed.' }
    } finally { Pop-Location }
    $api = Start-Process -FilePath $python -WorkingDirectory (Join-Path $PSScriptRoot 'backend') -ArgumentList '-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000' -WindowStyle Hidden -PassThru
    for ($attempt = 0; $attempt -lt 30; $attempt++) {
        if ($api.HasExited) { throw 'API exited. Check backend configuration and port 8000.' }
        try {
            $health = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/ready' -TimeoutSec 2
            if ($health.status -eq 'ready') { break }
        } catch { Start-Sleep -Milliseconds 500 }
    }
    if ($health.status -ne 'ready' -or $api.HasExited) { throw 'Backend unavailable.' }
    Set-Location frontend
    npm.cmd run dev -- --host 127.0.0.1 --strictPort
} finally {
    if ($api -and -not $api.HasExited) { Stop-Process -Id $api.Id }
    $env:ARTHOS_DATABASE_URL = $oldUrl
    Pop-Location
}
