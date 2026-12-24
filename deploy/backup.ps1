param(
    [string]$ComposeFile = "deploy/compose.internet.example.yaml",
    [string]$BackupDirectory = $env:LST_BACKUP_DIR
)
$ErrorActionPreference = "Stop"
if ([string]::IsNullOrWhiteSpace($BackupDirectory)) { throw "LST_BACKUP_DIR must point to a writable directory." }
$BackupDirectory = [System.IO.Path]::GetFullPath($BackupDirectory)
New-Item -ItemType Directory -Path $BackupDirectory -Force | Out-Null
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$stamp = [DateTime]::UtcNow.ToString("yyyyMMdd'T'HHmmss'Z'")
$name = "lst-$stamp.dump"
$partial = "$name.partial"
if (Test-Path -LiteralPath (Join-Path $BackupDirectory $name)) { throw "Backup already exists; refusing to overwrite it." }
if (Test-Path -LiteralPath (Join-Path $BackupDirectory $partial)) { throw "Partial backup already exists; inspect it before retrying." }
Push-Location $repoRoot
try {
    & docker compose -f $ComposeFile exec -T db pg_dump -U lst -d lst -Fc --file="/backups/$partial"
    if ($LASTEXITCODE -ne 0) { throw "pg_dump failed with exit code $LASTEXITCODE." }
} finally { Pop-Location }
$partialPath = Join-Path $BackupDirectory $partial
if (-not (Test-Path -LiteralPath $partialPath) -or (Get-Item -LiteralPath $partialPath).Length -eq 0) {
    throw "The backup file is missing or empty; the partial artifact is preserved for inspection."
}
Move-Item -LiteralPath $partialPath -Destination (Join-Path $BackupDirectory $name)
Get-Item -LiteralPath (Join-Path $BackupDirectory $name) | Select-Object FullName,Length,LastWriteTimeUtc
