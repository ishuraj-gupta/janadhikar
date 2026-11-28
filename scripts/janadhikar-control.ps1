param(
    [ValidateSet("toggle", "on", "off", "status")]
    [string]$Mode = "toggle"
)

$ErrorActionPreference = "Stop"
$RootDir = Split-Path -Parent $PSScriptRoot
$RuntimeDir = Join-Path $RootDir ".runtime"
$PidFile = Join-Path $RuntimeDir "pids.json"
$BackendDir = Join-Path $RootDir "backend"
$FrontendDir = Join-Path $RootDir "frontend"
$BackendPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $RuntimeDir)) {
    New-Item -ItemType Directory -Path $RuntimeDir -Force | Out-Null
}

function Get-ListeningPortPids([int]$Port) {
    try {
        $conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
        if ($conns) {
            return @($conns | Select-Object -ExpandProperty OwningProcess -Unique)
        }
    } catch {}
    return @()
}

function Get-JanAdhikarRunningState {
    $backendPids = Get-ListeningPortPids 8000
    $frontendPids = Get-ListeningPortPids 3000
    $isRunning = ($backendPids.Count -gt 0) -or ($frontendPids.Count -gt 0)
    return @{
        IsRunning = $isRunning
        BackendPids = $backendPids
        FrontendPids = $frontendPids
    }
}

function Stop-JanAdhikar {
    Write-Host "[JanAdhikar] Stopping website services..." -ForegroundColor Yellow

    if (Test-Path $PidFile) {
        try {
            $saved = Get-Content $PidFile -Raw | ConvertFrom-Json
            foreach ($p in @($saved.backendPid, $saved.frontendPid)) {
                if ($p) {
                    & taskkill /PID $p /T /F 2>$null | Out-Null
                }
            }
        } catch {}
        Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    }

    foreach ($port in @(8000, 3000)) {
        foreach ($procId in (Get-ListeningPortPids $port)) {
            if ($procId -gt 0) {
                & taskkill /PID $procId /T /F 2>$null | Out-Null
            }
        }
    }

    Write-Host "[JanAdhikar] OFF - Backend (8000) and Frontend (3000) stopped." -ForegroundColor Red
}

function Start-JanAdhikar {
    if (-not (Test-Path $BackendPython)) {
        throw "Python virtual environment not found at $BackendPython. Run setup first."
    }
    if (-not (Test-Path (Join-Path $FrontendDir ".next"))) {
        Write-Host "[JanAdhikar] Building frontend production bundle..." -ForegroundColor Cyan
        Push-Location $FrontendDir
        npm run build
        Pop-Location
    }

    Write-Host "[JanAdhikar] Starting FastAPI backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
    $backendOut = Join-Path $RuntimeDir "backend.log"
    $backendErr = Join-Path $RuntimeDir "backend.err.log"
    $backendProc = Start-Process -FilePath $BackendPython `
        -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" `
        -WorkingDirectory $BackendDir `
        -WindowStyle Hidden `
        -RedirectStandardOutput $backendOut `
        -RedirectStandardError $backendErr `
        -PassThru

    Write-Host "[JanAdhikar] Starting Next.js frontend on http://localhost:3000 ..." -ForegroundColor Cyan
    $frontendOut = Join-Path $RuntimeDir "frontend.log"
    $frontendErr = Join-Path $RuntimeDir "frontend.err.log"
    $frontendProc = Start-Process -FilePath "cmd.exe" `
        -ArgumentList "/c", "npm run start" `
        -WorkingDirectory $FrontendDir `
        -WindowStyle Hidden `
        -RedirectStandardOutput $frontendOut `
        -RedirectStandardError $frontendErr `
        -PassThru

    @{
        backendPid = $backendProc.Id
        frontendPid = $frontendProc.Id
        startedAt = (Get-Date).ToString("o")
    } | ConvertTo-Json | Set-Content -Path $PidFile -Encoding UTF8

    # Wait briefly for ports to become ready (up to 15 seconds)
    for ($i = 0; $i -lt 30; $i++) {
        $st = Get-JanAdhikarRunningState
        if ($st.BackendPids.Count -gt 0 -and $st.FrontendPids.Count -gt 0) {
            break
        }
        Start-Sleep -Milliseconds 500
    }

    $final = Get-JanAdhikarRunningState
    if ($final.BackendPids.Count -gt 0 -and $final.FrontendPids.Count -gt 0) {
        Write-Host "[JanAdhikar] ON - Website is live at http://localhost:3000 (API: http://127.0.0.1:8000)" -ForegroundColor Green
    } else {
        Write-Host "[JanAdhikar] Started processes, check .runtime/*.log if a port is still initializing." -ForegroundColor Yellow
    }
}

$state = Get-JanAdhikarRunningState

switch ($Mode) {
    "status" {
        if ($state.IsRunning) {
            Write-Host "[JanAdhikar] Status: ON (Backend PIDs: $($state.BackendPids -join ','); Frontend PIDs: $($state.FrontendPids -join ','))" -ForegroundColor Green
        } else {
            Write-Host "[JanAdhikar] Status: OFF" -ForegroundColor Yellow
        }
    }
    "on" {
        if ($state.IsRunning) {
            Write-Host "[JanAdhikar] Already ON at http://localhost:3000" -ForegroundColor Green
        } else {
            Start-JanAdhikar
        }
    }
    "off" {
        if (-not $state.IsRunning) {
            Write-Host "[JanAdhikar] Already OFF." -ForegroundColor Yellow
        } else {
            Stop-JanAdhikar
        }
    }
    "toggle" {
        if ($state.IsRunning) {
            Stop-JanAdhikar
        } else {
            Start-JanAdhikar
        }
    }
}
