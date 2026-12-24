param([string]$PrivateDirectory = (Join-Path $env:LOCALAPPDATA 'TurkiyeLST\staging'))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$private = [IO.Path]::GetFullPath($PrivateDirectory)
if ($private.StartsWith($root + '\',[StringComparison]::OrdinalIgnoreCase) -or $private -eq $root) { throw 'Choose a private directory outside the extracted project.' }
function ExistingSecret($service,$target) {
    $value = docker inspect --format ('{{range .Mounts}}{{if eq .Destination "'+$target+'"}}{{.Source}}{{end}}{{end}}') ("turkiye-lst-v7-staging-"+$service+"-1") 2>$null
    if ($value -and (Test-Path -LiteralPath $value -PathType Leaf)) { return $value }
}
docker info --format '{{.ServerVersion}}' | Out-Null
if ($LASTEXITCODE) { throw 'Start Docker Desktop (Linux containers) first.' }
$existing = docker volume ls --format '{{.Name}}' | Where-Object { $_ -eq 'turkiye-lst-v7-staging_v7stagingdata' }
foreach ($spec in @(
    @{var='LST_V7_STAGING_DB_PASSWORD_FILE';service='db';target='/run/secrets/staging_db_password';file='database.secret'},
    @{var='LST_V8_STAGING_API_PASSWORD_FILE';service='api';target='/run/secrets/staging_api_password';file='reader.secret'})) {
    $value = [Environment]::GetEnvironmentVariable($spec.var)
    if (!$value -and $existing) { $value = ExistingSecret $spec.service $spec.target }
    if (!$value) { $value = Join-Path $private $spec.file }
    if (!(Test-Path -LiteralPath $value -PathType Leaf)) {
        if ($existing) { throw ("Existing staging volume found. Set "+$spec.var+" to its existing secret file.") }
        & (Join-Path $PSScriptRoot 'init-staging-reader.ps1') -Path $value
    }
    [Environment]::SetEnvironmentVariable($spec.var,(Resolve-Path -LiteralPath $value).Path)
}
if (!$env:LST_EE_CREDENTIALS_DIR) { $env:LST_EE_CREDENTIALS_DIR = Join-Path $private 'public-source' }
if (!$env:LST_V7_BACKUP_DIR) { $env:LST_V7_BACKUP_DIR = Join-Path $private 'backups' }
foreach ($dir in @($env:LST_EE_CREDENTIALS_DIR,$env:LST_V7_BACKUP_DIR)) { [IO.Directory]::CreateDirectory($dir) | Out-Null }
Push-Location $root
try {
    $compose = @('compose','-f','deploy/compose.v7-staging.yaml','-f','deploy/compose.v8-scheduled-staging.yaml','-f','deploy/compose.v10-staging.yaml','--profile','v10')
    & docker @compose up -d --build api airflow staging-publisher
    if ($LASTEXITCODE) {throw 'Local staging startup failed. Inspect docker compose ps -a.'}
    Write-Output 'Atlas http://127.0.0.1:5277/  Airflow http://127.0.0.1:8087/'
} finally { Pop-Location }
