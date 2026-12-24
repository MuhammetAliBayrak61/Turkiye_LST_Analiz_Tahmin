$ErrorActionPreference='Stop'
$project=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$databaseSecret=(Resolve-Path (Join-Path $project '..\platform-update-v7\temp\compose-validation\db-password-test-only.txt')).Path
$readerSecret=(Resolve-Path (Join-Path $project '..\v8-staging-private\api-reader.secret')).Path
$eeDirectory=(Resolve-Path (Join-Path $env:USERPROFILE '.config\earthengine')).Path
$backupDirectory=(Resolve-Path (Join-Path $project '..\lst-v8-backup-20261212')).Path
$env:LST_V7_STAGING_DB_PASSWORD_FILE=$databaseSecret
$env:LST_V8_STAGING_API_PASSWORD_FILE=$readerSecret
$env:LST_EE_CREDENTIALS_DIR=$eeDirectory
$env:LST_V7_BACKUP_DIR=$backupDirectory
$env:LST_V7_AIRFLOW_SCHEDULE='0 6 * * *'
$env:LST_V7_MODIS_SOURCE='public_stac'
Push-Location $project
try {
    & docker compose -f deploy/compose.v7-staging.yaml -f deploy/compose.v8-scheduled-staging.yaml up -d --build api airflow
    if($LASTEXITCODE){throw 'Staging Compose failed.'}
    $deadline=[DateTime]::UtcNow.AddMinutes(2)
    do {
        try {
            $health=Invoke-RestMethod -NoProxy 'http://127.0.0.1:5277/health' -TimeoutSec 4
            $status=Invoke-RestMethod -NoProxy 'http://127.0.0.1:5277/api/platform-status' -TimeoutSec 4
            if($health.status -eq 'ready' -and $status.active_release_id){break}
        } catch {}
        Start-Sleep -Seconds 2
    } while([DateTime]::UtcNow -lt $deadline)
    if(-not $status.active_release_id){throw 'Staging API did not become ready.'}
    & docker exec turkiye-lst-v7-staging-airflow-1 sh -c 'test "$LST_AIRFLOW_SCHEDULE" = "0 6 * * *" && test "$LST_MODIS_SOURCE" = public_stac'
    if($LASTEXITCODE){throw 'Staging daily schedule/source check failed.'}
    [pscustomobject]@{status=$health.status;active_release=$status.active_release_id;next_task='Airflow schedule 06:00 UTC, staging only';last_candidate_date=$status.update_pipeline.last_successful_candidate.last_observation_date}
} finally { Pop-Location }
