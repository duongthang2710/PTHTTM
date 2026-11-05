$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$runtimeRoot = Join-Path $projectRoot 'runtime'
New-Item -ItemType Directory -Path $runtimeRoot -Force | Out-Null
$archive = Join-Path $runtimeRoot 'neo4j-community-2026.10.1-windows.zip'
if (-not (Test-Path -LiteralPath $archive)) {
    Invoke-WebRequest -Uri 'https://dist.neo4j.org/neo4j-community-2026.10.1-windows.zip' -OutFile $archive
}
if (-not (Test-Path -LiteralPath (Join-Path $runtimeRoot 'neo4j-community-2026.10.1'))) {
    Expand-Archive -LiteralPath $archive -DestinationPath $runtimeRoot
}
Write-Output 'Neo4j portable prepared under runtime. Start using tools/start_neo4j.ps1. Binds only localhost on 17474/17687, no service installed.'
