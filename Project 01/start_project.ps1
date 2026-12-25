param([switch]$Ollama)

$ErrorActionPreference = 'Stop'
$projectRoot = $PSScriptRoot
$pythonPath = Join-Path $projectRoot '.venv\Scripts\python.exe'
$logRoot = Join-Path $projectRoot 'outputs\runtime'
New-Item -ItemType Directory -Path $logRoot -Force | Out-Null

function Test-Endpoint([string]$Uri) {
    try {
        $response = Invoke-WebRequest -Uri $Uri -UseBasicParsing -TimeoutSec 2
        return $response.StatusCode -eq 200
    } catch { return $false }
}

if (-not (Test-Path -LiteralPath $pythonPath)) {
    throw 'Project Python environment is missing. Follow README.md to install dependencies.'
}
$envFile = Join-Path $projectRoot '.env'
$useOllama = $Ollama -or ((Test-Path -LiteralPath $envFile) -and
    [bool](Select-String -LiteralPath $envFile -Pattern '^\s*LLM_BACKEND\s*=\s*ollama\s*$'))
if ($useOllama -and -not (Test-Endpoint 'http://127.0.0.1:11434/api/tags')) {
    $ollamaCommand = Get-Command ollama -ErrorAction SilentlyContinue
    $ollamaPath = if ($ollamaCommand) { $ollamaCommand.Source } else {
        Join-Path $env:LOCALAPPDATA 'Programs\Ollama\ollama.exe'
    }
    if (-not (Test-Path -LiteralPath $ollamaPath)) {
        throw 'Ollama is not installed. See reports/HUONG_DAN_OLLAMA.md.'
    }
    $ollamaProcess = Start-Process -FilePath $ollamaPath -ArgumentList 'serve' `
        -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logRoot 'ollama.stdout.log') `
        -RedirectStandardError (Join-Path $logRoot 'ollama.stderr.log')
    Write-Output "Started Ollama (PID $($ollamaProcess.Id))."
}
if (-not (Test-Endpoint 'http://127.0.0.1:17474/')) {
    $neo4jScript = Join-Path $projectRoot 'tools\start_neo4j.ps1'
    $dbProcess = Start-Process -FilePath 'powershell.exe' -ArgumentList @(
        '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$neo4jScript`""
    ) -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logRoot 'neo4j.stdout.log') `
        -RedirectStandardError (Join-Path $logRoot 'neo4j.stderr.log')
    Write-Output "Started Neo4j launcher (PID $($dbProcess.Id))."
}
if (-not (Test-Endpoint 'http://127.0.0.1:8051/api/health')) {
    $webProcess = Start-Process -FilePath $pythonPath -ArgumentList @('-u', 'run.py', 'serve') `
        -WorkingDirectory $projectRoot -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $logRoot 'web.stdout.log') `
        -RedirectStandardError (Join-Path $logRoot 'web.stderr.log')
    Write-Output "Started web application (PID $($webProcess.Id))."
}
for ($attempt = 0; $attempt -lt 30; $attempt++) {
    $webReady = Test-Endpoint 'http://127.0.0.1:8051/api/health'
    $dbReady = Test-Endpoint 'http://127.0.0.1:17474/'
    $llmReady = (-not $useOllama) -or (Test-Endpoint 'http://127.0.0.1:11434/api/tags')
    if ($webReady -and $dbReady -and $llmReady) {
        Write-Output 'Application: http://127.0.0.1:8051'
        Write-Output 'Neo4j Browser: http://127.0.0.1:17474'
        if ($useOllama) { Write-Output 'Ollama: http://127.0.0.1:11434 (local, no API key).' }
        else { Write-Output 'Choose LLM local - Qwen; no external API key is required.' }
        exit 0
    }
    Start-Sleep -Seconds 1
}
throw "Startup is not ready. Check logs in $logRoot."
