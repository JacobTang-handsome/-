param(
    [switch]$SkipMigrate,
    [switch]$SkipFrontend,
    [switch]$SkipBackend,
    [switch]$SkipScheduler,
    [switch]$SkipRanking
)

$ErrorActionPreference = 'Stop'

$projectRoot = Split-Path -Parent $PSScriptRoot
$backendDir = Join-Path $projectRoot 'backend'
$frontendDir = $projectRoot

function Write-Step($message) {
    Write-Host ""
    Write-Host "==> $message" -ForegroundColor Cyan
}

function Get-PostgresService {
    Get-Service | Where-Object {
        $_.Name -like 'postgresql*' -or $_.DisplayName -like 'PostgreSQL Server*'
    } | Sort-Object Name | Select-Object -First 1
}

function Ensure-PostgresRunning {
    $service = Get-PostgresService
    if (-not $service) {
        Write-Warning 'PostgreSQL service was not found. Please start it manually.'
        return
    }

    if ($service.Status -ne 'Running') {
        Write-Step "Starting database service $($service.Name)"
        Start-Service -Name $service.Name
        Start-Sleep -Seconds 2
    } else {
        Write-Host "Database service is already running: $($service.Name)" -ForegroundColor Green
    }
}

function Test-PortReady {
    param(
        [string]$HostName,
        [int]$Port
    )

    $result = Test-NetConnection -ComputerName $HostName -Port $Port -WarningAction SilentlyContinue
    return [bool]$result.TcpTestSucceeded
}

function Start-NewPowerShell {
    param(
        [string]$Title,
        [string]$WorkingDirectory,
        [string]$Command
    )

    $escapedCwd = $WorkingDirectory.Replace("'", "''")
    $escapedCommand = $Command.Replace("'", "''")
    $fullCommand = "Set-Location '$escapedCwd'; `$Host.UI.RawUI.WindowTitle = '$Title'; $escapedCommand"
    Start-Process powershell -ArgumentList '-NoExit', '-Command', $fullCommand | Out-Null
}

Write-Step 'Preparing development environment'

Ensure-PostgresRunning

if (-not (Test-PortReady -HostName '127.0.0.1' -Port 5432)) {
    throw 'PostgreSQL port 5432 is not reachable. Please start the database first.'
}

Write-Host 'Database port 5432 is available.' -ForegroundColor Green

if (-not $SkipMigrate) {
    Write-Step 'Running Django migrate'
    Push-Location $backendDir
    try {
        python manage.py migrate
    } finally {
        Pop-Location
    }
} else {
    Write-Host 'Skip migrate.' -ForegroundColor Yellow
}

if (-not $SkipBackend) {
    Write-Step 'Starting Django backend'
    Start-NewPowerShell `
        -Title 'my-tutor-app backend' `
        -WorkingDirectory $backendDir `
        -Command 'python manage.py runserver 0.0.0.0:8000'
} else {
    Write-Host 'Skip backend.' -ForegroundColor Yellow
}

if (-not $SkipScheduler) {
    Write-Step 'Starting order timeout processor'
    Start-NewPowerShell `
        -Title 'my-tutor-app order scheduler' `
        -WorkingDirectory $backendDir `
        -Command 'python manage.py process_order_timeouts --loop --interval 60'
} else {
    Write-Host 'Skip scheduler.' -ForegroundColor Yellow
}

if (-not $SkipRanking) {
    Write-Step 'Starting teacher score processor'
    Start-NewPowerShell `
        -Title 'my-tutor-app teacher ranking' `
        -WorkingDirectory $backendDir `
        -Command 'python manage.py process_teacher_score_jobs --loop --interval 30'
} else {
    Write-Host 'Skip ranking.' -ForegroundColor Yellow
}

if (-not $SkipFrontend) {
    Write-Step 'Starting mp-weixin build'
    Start-NewPowerShell `
        -Title 'my-tutor-app mp-weixin' `
        -WorkingDirectory $frontendDir `
        -Command 'npm run dev:mp-weixin'
} else {
    Write-Host 'Skip frontend.' -ForegroundColor Yellow
}

Write-Step 'Done'
Write-Host 'Backend URL: http://127.0.0.1:8000' -ForegroundColor Green
Write-Host 'WeChat Mini Program output: dist\dev\mp-weixin' -ForegroundColor Green
Write-Host 'Reload the latest compiled output in WeChat DevTools if needed.' -ForegroundColor Green
