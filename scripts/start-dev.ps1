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

function Get-EnvFileValue {
    param(
        [string]$Path,
        [string]$Name
    )

    if (-not (Test-Path $Path)) {
        return $null
    }

    $prefix = "$Name="
    foreach ($line in Get-Content $Path) {
        $trimmed = $line.Trim()
        if (-not $trimmed -or $trimmed.StartsWith('#')) {
            continue
        }
        if ($trimmed.StartsWith($prefix)) {
            return $trimmed.Substring($prefix.Length).Trim()
        }
    }

    return $null
}

function Get-PrimaryLanIPv4 {
    $configs = Get-NetIPConfiguration | Where-Object {
        $_.IPv4Address -and
        $_.NetAdapter.Status -eq 'Up' -and
        $_.IPv4DefaultGateway
    }

    foreach ($config in $configs) {
        foreach ($ip in $config.IPv4Address) {
            if ($ip.IPAddress -match '^(10|172\.(1[6-9]|2\d|3[0-1])|192\.168)\.') {
                return $ip.IPAddress
            }
        }
    }

    return $null
}

function Get-ConfiguredLanBackendUrl {
    $envLocalPath = Join-Path $projectRoot '.env.local'
    $configuredUrl = Get-EnvFileValue -Path $envLocalPath -Name 'VITE_API_BASE_URL'
    if ($configuredUrl) {
        return $configuredUrl.TrimEnd('/')
    }

    $lanIp = Get-PrimaryLanIPv4
    if ($lanIp) {
        return "http://$lanIp`:8000"
    }

    return $null
}

function Wait-HttpReady {
    param(
        [string]$Url,
        [int]$TimeoutSeconds = 30
    )

    $deadline = (Get-Date).AddSeconds($TimeoutSeconds)
    while ((Get-Date) -lt $deadline) {
        try {
            $response = Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 5
            if ($response.StatusCode -ge 200 -and $response.StatusCode -lt 500) {
                return $true
            }
        } catch {
        }

        Start-Sleep -Seconds 1
    }

    return $false
}

function Test-BackendReadiness {
    $healthPath = '/api/health/'
    $localUrl = "http://127.0.0.1:8000$healthPath"
    $lanBackendUrl = Get-ConfiguredLanBackendUrl

    Write-Step 'Waiting for Django health check'

    if (-not (Wait-HttpReady -Url $localUrl -TimeoutSeconds 30)) {
        Write-Warning "Backend health check failed: $localUrl"
        Write-Warning 'Django may still be starting, or the backend window may have crashed.'
        return
    }

    Write-Host "Backend health check passed: $localUrl" -ForegroundColor Green

    if (-not $lanBackendUrl) {
        Write-Warning 'Could not determine a LAN backend URL. Check .env.local if you need phone real-device debugging.'
        return
    }

    $lanHealthUrl = "$lanBackendUrl$healthPath"
    if (Wait-HttpReady -Url $lanHealthUrl -TimeoutSeconds 5) {
        Write-Host "LAN health check passed: $lanHealthUrl" -ForegroundColor Green
        Write-Host 'Phone real-device debugging should work when the phone is on the same Wi-Fi.' -ForegroundColor Green
    } else {
        Write-Warning "LAN health check failed: $lanHealthUrl"
        Write-Warning 'If the backend window is running, this is usually caused by Windows Firewall or a changed local IP address.'
    }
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

if (-not $SkipBackend) {
    Test-BackendReadiness
}

Write-Step 'Done'
Write-Host 'Backend URL: http://127.0.0.1:8000' -ForegroundColor Green
Write-Host "LAN Backend URL: $(Get-ConfiguredLanBackendUrl)" -ForegroundColor Green
Write-Host 'WeChat Mini Program output: dist\dev\mp-weixin' -ForegroundColor Green
Write-Host 'Reload the latest compiled output in WeChat DevTools if needed.' -ForegroundColor Green
