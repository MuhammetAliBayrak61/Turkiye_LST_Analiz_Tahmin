param([Parameter(Mandatory)][string]$InputFile,[Parameter(Mandatory)][string]$RecipientCertificate,
      [Parameter(Mandatory)][string]$OutputFile,[string]$OpenSSL='openssl')
$ErrorActionPreference='Stop'
$source=(Resolve-Path -LiteralPath $InputFile).Path
$cert=(Resolve-Path -LiteralPath $RecipientCertificate).Path
$destination=[IO.Path]::GetFullPath($OutputFile)
if ((Test-Path -LiteralPath $destination) -or (Test-Path -LiteralPath ($destination+'.sha256'))) {
    throw 'Destination already exists.'
}
$temp=$destination+'.'+[Guid]::NewGuid().ToString('N')+'.partial'
try {
    & $OpenSSL cms -encrypt -binary -aes-256-gcm -outform DER -in $source -out $temp $cert
    if ($LASTEXITCODE -ne 0) { throw 'CMS encryption failed.' }
    $hash=(Get-FileHash -Algorithm SHA256 -LiteralPath $temp).Hash
    [IO.File]::Move($temp,$destination)
    [IO.File]::WriteAllText($destination+'.sha256',$hash+'  '+[IO.Path]::GetFileName($destination)+[Environment]::NewLine)
    Write-Output ('Encrypted backup SHA-256 '+$hash)
} finally {
    if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp }
}
