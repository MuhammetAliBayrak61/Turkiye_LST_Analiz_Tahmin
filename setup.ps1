[CmdletBinding()]
param(
    [string]$PythonExecutable
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

function Test-Python312 {
    param(
        [string]$Executable,
        [string[]]$PrefixArguments = @()
    )

    if ([string]::IsNullOrWhiteSpace($Executable) -or -not (Test-Path -LiteralPath $Executable)) {
        return $false
    }

    $null = & $Executable @PrefixArguments -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" 2>$null
    return $LASTEXITCODE -eq 0
}

$pythonPrefixArguments = @()
if (-not $PythonExecutable) {
    $launcher = Get-Command py.exe -ErrorAction SilentlyContinue
    if ($launcher) {
        $launcherArguments = @("-3.12")
        if (Test-Python312 -Executable $launcher.Source -PrefixArguments $launcherArguments) {
            $PythonExecutable = $launcher.Source
            $pythonPrefixArguments = $launcherArguments
        }
    }
}

if (-not $PythonExecutable) {
    $candidates = @()
    if ($env:CONDA_PREFIX) { $candidates += Join-Path $env:CONDA_PREFIX "python.exe" }
    if ($env:USERPROFILE) {
        $candidates += Join-Path $env:USERPROFILE "anaconda3\python.exe"
        $candidates += Join-Path $env:USERPROFILE "miniconda3\python.exe"
        $candidates += Join-Path $env:USERPROFILE "AppData\Local\Programs\Python\Python312\python.exe"
    }
    if ($env:ProgramFiles) { $candidates += Join-Path $env:ProgramFiles "Python312\python.exe" }
    $pathPython = Get-Command python.exe -ErrorAction SilentlyContinue
    if ($pathPython) { $candidates += $pathPython.Source }

    foreach ($candidate in ($candidates | Select-Object -Unique)) {
        if (Test-Python312 -Executable $candidate) {
            $PythonExecutable = $candidate
            break
        }
    }
}

if (-not $PythonExecutable -or -not (Test-Python312 -Executable $PythonExecutable -PrefixArguments $pythonPrefixArguments)) {
    throw "Python 3.12 bulunamadı. Python 3.12 yükleyin veya -PythonExecutable ile python.exe yolunu verin."
}

if ($pythonPrefixArguments.Count -gt 0) {
    & $PythonExecutable @pythonPrefixArguments -m venv .venv
} else {
    & $PythonExecutable -m venv .venv
}
if ($LASTEXITCODE -ne 0) { throw "Python 3.12 ortamı oluşturulamadı." }

& .\.venv\Scripts\python -m pip install --upgrade 'pip==26.2'
if ($LASTEXITCODE -ne 0) { throw "Güvenli pip sürümü kurulamadı." }

& .\.venv\Scripts\python -m pip install -r requirements-dev.txt
if ($LASTEXITCODE -ne 0) { throw "Bağımlılıklar kurulamadı." }

$env:KERAS_BACKEND = "jax"
$LogDir = Join-Path "results/local-validation" (Get-Date -Format "yyyyMMdd-HHmmss")
New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
& .\.venv\Scripts\python scripts/check_environment.py --report "$LogDir/environment.json"
if ($LASTEXITCODE -ne 0) { throw "Sürüm kontrolü başarısız." }

$TestProcess = Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\python.exe" -ArgumentList @("-m", "pytest", "tests", "-v") -Wait -PassThru -NoNewWindow -RedirectStandardOutput "$LogDir/tests.stdout.txt" -RedirectStandardError "$LogDir/tests.stderr.txt"
Get-Content "$LogDir/tests.stdout.txt", "$LogDir/tests.stderr.txt"
if ($TestProcess.ExitCode -ne 0) { throw "Testler başarısız. Kayıt: $LogDir" }
Write-Host "Kurulum ve test kaydı: $LogDir"
