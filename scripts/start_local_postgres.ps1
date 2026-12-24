param(
    [int]$Port = 5432
)

$ErrorActionPreference = "Stop"
$baseDir = Join-Path $env:LOCALAPPDATA "FactoryFlowOS"
$postgresExe = Join-Path $baseDir "pgsql17\pgsql\bin\postgres.exe"
$dataDir = Join-Path $baseDir "pgdata17"

if (-not (Test-Path $postgresExe)) {
    throw "PostgreSQL binary not found at $postgresExe. Run scripts/setup_local_postgres.ps1 first."
}

& $postgresExe -D $dataDir -p $Port -h 127.0.0.1
