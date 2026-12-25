$projectRoot = Split-Path -Parent $PSScriptRoot
$env:NEO4J_HOME = Join-Path $projectRoot 'runtime/neo4j-community-2026.10.1'
$env:NEO4J_CONF = Join-Path $PSScriptRoot 'neo4j-conf'
$importDirectory = Join-Path $env:NEO4J_HOME 'import'
New-Item -ItemType Directory -Path $importDirectory -Force | Out-Null
foreach ($name in @('project01_entities.csv','project01_aliases.csv','project01_evidence.csv','project01_cleanup.csv')) {
    $source = Join-Path $projectRoot ('neo4j/data/' + $name)
    if (Test-Path -LiteralPath $source) {
        Copy-Item -LiteralPath $source -Destination (Join-Path $importDirectory $name) -Force
    }
}
& (Join-Path $env:NEO4J_HOME 'bin/neo4j.bat') console
