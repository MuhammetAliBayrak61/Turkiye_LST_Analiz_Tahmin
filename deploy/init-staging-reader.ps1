param([string]$Path = (Join-Path $PSScriptRoot '..\..\v8-staging-private\api-reader.secret'))
$ErrorActionPreference = 'Stop'
$file = [IO.Path]::GetFullPath($Path)
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
if ($file.StartsWith($repo + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Reader secret must be outside the repository.'
}
if (Test-Path -LiteralPath $file) { return }
$dir = [IO.Path]::GetDirectoryName($file)
[IO.Directory]::CreateDirectory($dir) | Out-Null
$acl = New-Object Security.AccessControl.DirectorySecurity
$acl.SetAccessRuleProtection($true,$false)
$who = [Security.Principal.WindowsIdentity]::GetCurrent().User
foreach ($sid in @($who,(New-Object Security.Principal.SecurityIdentifier('S-1-5-18')))) {
    $acl.AddAccessRule((New-Object Security.AccessControl.FileSystemAccessRule($sid,'FullControl','ContainerInherit,ObjectInherit','None','Allow')))
}
$current = Get-Acl -LiteralPath $dir
$allowed = @($who.Value, 'S-1-5-18')
$rules = @($current.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier]))
$expectedRights = [Security.AccessControl.FileSystemRights]::FullControl
$complete = @($rules | Where-Object {
    $_.IdentityReference.Value -in $allowed -and $_.AccessControlType -eq 'Allow' -and
    $_.FileSystemRights -eq $expectedRights -and
    ($_.InheritanceFlags -band [Security.AccessControl.InheritanceFlags]::ObjectInherit)
} | ForEach-Object { $_.IdentityReference.Value } | Sort-Object -Unique)
if (!($current.AreAccessRulesProtected -and $rules.Count -eq 2 -and $complete.Count -eq 2)) {
    Set-Acl -LiteralPath $dir -AclObject $acl
}
$bytes = New-Object byte[] 48
$rng = [Security.Cryptography.RandomNumberGenerator]::Create()
try {
    $rng.GetBytes($bytes)
    $stream = [IO.File]::Open($file,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
    try {
        $encoded = [Text.Encoding]::ASCII.GetBytes([Convert]::ToBase64String($bytes))
        $stream.Write($encoded,0,$encoded.Length)
    } finally { $stream.Dispose() }
} finally { $rng.Dispose() }
Write-Output 'Private staging reader secret created.'
