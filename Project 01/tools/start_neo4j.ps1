$projectRoot = Split-Path -Parent $PSScriptRoot
$env:NEO4J_HOME = Join-Path $projectRoot 'runtime/neo4j-community-2026.10.1'
$env:NEO4J_CONF = Join-Path $PSScriptRoot 'neo4j-conf'
& (Join-Path $env:NEO4J_HOME 'bin/neo4j.bat') console
