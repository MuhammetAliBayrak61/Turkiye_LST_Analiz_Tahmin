param([Parameter(Mandatory)][string]$AcceptanceReceipt,[Parameter(Mandatory)][string]$EvidenceDirectory,
      [Parameter(Mandatory)][string]$BrowserCache,[Parameter(Mandatory)][string]$LastObserved)
$ErrorActionPreference='Stop'
$project=(Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$report=(Resolve-Path -LiteralPath $AcceptanceReceipt).Path
$cache=(Resolve-Path -LiteralPath $BrowserCache).Path
$out=[IO.Path]::GetFullPath($EvidenceDirectory)
if(Test-Path -LiteralPath $out){throw 'Evidence directory exists.'}
[IO.Directory]::CreateDirectory($out)|Out-Null
$receipt=Get-Content -Raw -LiteralPath $report | ConvertFrom-Json
if($receipt.status -ne 'passed' -or $receipt.production_or_public_access -ne $false){throw 'Verified staging acceptance required.'}
Push-Location $project
try {
 $argsBase=@('compose','-f','deploy/compose.v7-staging.yaml','--profile','acceptance','run','--rm','--no-deps','--entrypoint','/opt/research/bin/python','staging-acceptance','/project/scripts/staging_checked_pointer.py')
 & docker @argsBase --expected $receipt.previous_release --target $receipt.candidate_release
 if($LASTEXITCODE){throw 'Could not switch candidate.'}
 try {
    $env:LST_TEST_URL='http://127.0.0.1:5277'
    $env:LST_SPATIAL_ABCD='1'
    $env:LST_PLATFORM_STATUS='1'
    $env:LST_RECENT_EVALUATION='1'
    $env:LST_RECENT_EVALUATION_LAST_TARGET=$LastObserved
    $env:LST_V8_CANDIDATE='1'
    $env:PLAYWRIGHT_BROWSERS_PATH=$cache
    $env:LST_TEST_REPORT=Join-Path $out 'tests.json'
    $env:LST_TEST_OUTPUT_DIR=Join-Path $out 'runtime'
    $env:LST_VISUAL_DIR=$out
    Push-Location web
    try { & .\node_modules\.bin\playwright.cmd test --workers=1 *> (Join-Path $out 'playwright.log'); $result=$LASTEXITCODE } finally { Pop-Location }
    if($result){throw 'Staging UI tests failed.'}
 }finally{
    & docker @argsBase --expected $receipt.candidate_release --target $receipt.previous_release
    if($LASTEXITCODE){throw 'Compare-and-swap rollback failed.'}
 }
} finally { Pop-Location }
