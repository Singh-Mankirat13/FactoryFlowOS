<#
.SYNOPSIS
    Installs and starts a user-space PostgreSQL 17 + pgvector instance outside the Git repo
    for Windows environments without Docker or administrator privileges.
#>
param(
    [int]$Port = 5432,
    [string]$DbName = "factoryflow_os",
    [string]$DbUser = "factoryflow",
    [string]$DbPassword = "factoryflow_dev_password"
)

$ErrorActionPreference = "Stop"

$baseDir = Join-Path $env:LOCALAPPDATA "FactoryFlowOS"
$pgsqlRoot = Join-Path $baseDir "pgsql17"
$pgsqlDir = Join-Path $pgsqlRoot "pgsql"
$dataDir = Join-Path $baseDir "pgdata17"
$logFile = Join-Path $baseDir "postgres.log"
$dlDir = Join-Path $baseDir "downloads"

New-Item -ItemType Directory -Force -Path $baseDir, $dlDir | Out-Null

$pgZip = Join-Path $dlDir "postgresql-17.9-1-windows-x64-binaries.zip"
$pgUrl = "https://get.enterprisedb.com/postgresql/postgresql-17.9-1-windows-x64-binaries.zip"

$vecZip = Join-Path $dlDir "vector.v0.8.6-pg17.zip"
$vecUrl = "https://github.com/andreiramani/pgvector_pgsql_windows/releases/download/0.8.6_17/vector.v0.8.6-pg17.zip"

if (-not (Test-Path (Join-Path $pgsqlDir "bin\pg_ctl.exe"))) {
    $needsDownload = -not (Test-Path $pgZip)
    if (-not $needsDownload) {
        try {
            Add-Type -AssemblyName System.IO.Compression.FileSystem
            $zipTest = [System.IO.Compression.ZipFile]::OpenRead($pgZip)
            $zipTest.Dispose()
        } catch {
            $needsDownload = $true
        }
    }
    if ($needsDownload) {
        Remove-Item $pgZip -ErrorAction SilentlyContinue
        Write-Host "Downloading PostgreSQL 17.9 Windows x64 binaries..."
        & curl.exe -L --fail --retry 3 --silent --show-error -o $pgZip $pgUrl
        if ($LASTEXITCODE -ne 0) { throw "Failed to download PostgreSQL binaries" }
    }
    Write-Host "Extracting PostgreSQL 17.9 to $pgsqlRoot..."
    New-Item -ItemType Directory -Force -Path $pgsqlRoot | Out-Null
    & tar.exe -xf $pgZip -C $pgsqlRoot
    if ($LASTEXITCODE -ne 0) {
        Expand-Archive -Path $pgZip -DestinationPath $pgsqlRoot -Force
    }
}

if (-not (Test-Path (Join-Path $pgsqlDir "lib\vector.dll"))) {
    if (-not (Test-Path $vecZip) -or ((Get-Item $vecZip).Length -lt 10KB)) {
        Remove-Item $vecZip -ErrorAction SilentlyContinue
        Write-Host "Downloading pgvector 0.8.6 for PostgreSQL 17..."
        & curl.exe -L --fail --retry 3 --silent --show-error -o $vecZip $vecUrl
        if ($LASTEXITCODE -ne 0) { throw "Failed to download pgvector binaries" }
    }
    $vecExtract = Join-Path $dlDir "pgvector_extract"
    if (Test-Path $vecExtract) { Remove-Item -Recurse -Force $vecExtract }
    Expand-Archive -Path $vecZip -DestinationPath $vecExtract -Force

    $dll = Get-ChildItem -Path $vecExtract -Recurse -Filter "vector.dll" | Select-Object -First 1
    if (-not $dll) { throw "vector.dll not found inside $vecZip" }
    Copy-Item $dll.FullName (Join-Path $pgsqlDir "lib\vector.dll") -Force

    $extFiles = Get-ChildItem -Path $vecExtract -Recurse -Include "vector.control","vector--*.sql"
    foreach ($f in $extFiles) {
        Copy-Item $f.FullName (Join-Path $pgsqlDir "share\extension\$($f.Name)") -Force
    }
    Write-Host "Installed pgvector DLL and extension files."
}

$binDir = Join-Path $pgsqlDir "bin"
$pgCtl = Join-Path $binDir "pg_ctl.exe"
$initdb = Join-Path $binDir "initdb.exe"
$psql = Join-Path $binDir "psql.exe"

if (-not (Test-Path (Join-Path $dataDir "PG_VERSION"))) {
    Write-Host "Initializing PostgreSQL cluster at $dataDir..."
    $pwFile = Join-Path $dlDir "superpw.txt"
    [System.IO.File]::WriteAllText($pwFile, "$DbPassword`n")
    try {
        & $initdb -D $dataDir -U postgres --auth=scram-sha-256 --encoding=UTF8 --locale=C --pwfile=$pwFile
        if ($LASTEXITCODE -ne 0) { throw "initdb failed" }
    } finally {
        Remove-Item $pwFile -ErrorAction SilentlyContinue
    }
}

$env:PGPASSWORD = $DbPassword

# Check if already running
$statusOut = & $pgCtl -D $dataDir status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Starting PostgreSQL 17 on 127.0.0.1:$Port..."
    & $pgCtl -D $dataDir -l $logFile -o "-p $Port -h 127.0.0.1" start
    if ($LASTEXITCODE -ne 0) { throw "pg_ctl start failed. See $logFile" }
} else {
    Write-Host "PostgreSQL 17 cluster is already running."
}

# Create role and database idempotently
$roleExists = & $psql -h 127.0.0.1 -p $Port -U postgres -d postgres -tAc "SELECT 1 FROM pg_roles WHERE rolname='$DbUser';"
if ($roleExists -ne "1") {
    & $psql -h 127.0.0.1 -p $Port -U postgres -d postgres -c "CREATE ROLE $DbUser WITH LOGIN PASSWORD '$DbPassword' SUPERUSER;"
}

$dbExists = & $psql -h 127.0.0.1 -p $Port -U postgres -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname='$DbName';"
if ($dbExists -ne "1") {
    & $psql -h 127.0.0.1 -p $Port -U postgres -d postgres -c "CREATE DATABASE $DbName OWNER $DbUser;"
}

& $psql -h 127.0.0.1 -p $Port -U $DbUser -d $DbName -c "CREATE EXTENSION IF NOT EXISTS vector;"
$vecVer = & $psql -h 127.0.0.1 -p $Port -U $DbUser -d $DbName -tAc "SELECT extversion FROM pg_extension WHERE extname='vector';"
Write-Host "PostgreSQL 17 ready on 127.0.0.1:$Port | DB=$DbName | User=$DbUser | pgvector=$vecVer"
