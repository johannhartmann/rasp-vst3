[CmdletBinding()]
param(
    [string]$Bundle = "$PSScriptRoot\..\build\win\bin\Rasp.vst3",
    [switch]$Update,
    [switch]$AllUsers
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Bundle).Path
if ((Split-Path -Leaf $source) -ne 'Rasp.vst3') { throw 'Expected Rasp.vst3 bundle' }
$platform = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
$arch = switch ($platform) {
    'X64' { 'x86_64-win' }
    'Arm64' { 'arm64-win' }
    default { throw "Unsupported architecture $platform" }
}
$module = "Contents\$arch\Rasp.vst3"
if (!(Test-Path -LiteralPath "$source\$module" -PathType Leaf)) { throw "Missing $module" }
$resources = Join-Path $source 'Contents\Resources'
if (!(Test-Path -LiteralPath "$resources\DPF-LICENSE.txt" -PathType Leaf)) { throw 'Missing DPF license' }
# 0.2.0 shipped only DPF-LICENSE.txt. Allow that original layout for rollback.
if (!(Test-Path -LiteralPath "$resources\LICENSE.txt" -PathType Leaf)) {
    $legacy = @(Get-ChildItem -LiteralPath $resources -Force)
    if ($legacy.Count -ne 1 -or $legacy[0].Name -ne 'DPF-LICENSE.txt') { throw 'Missing license' }
}
$userRoot = Join-Path $env:LOCALAPPDATA 'Programs\Common\VST3'
$systemRoot = Join-Path $env:CommonProgramFiles 'VST3'
$root = if ($AllUsers) { $systemRoot } else { $userRoot }
$other = if ($AllUsers) { $userRoot } else { $systemRoot }
if (Test-Path -LiteralPath "$other\Rasp.vst3") { throw "Duplicate plug-in at $other" }
$target = Join-Path $root 'Rasp.vst3'
if ($source -eq $target) { throw 'Source is the installed bundle' }
$exists = Test-Path -LiteralPath $target
if ($exists) {
    if (!$Update) { throw 'Rasp exists. Close hosts and use -Update to back up and replace it.' }
    if ((Get-Item -LiteralPath $target).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Will not update a junction'
    }
    if (!(Test-Path -LiteralPath $target -PathType Container)) { throw 'Expected an installed bundle directory' }
}
# Stage on the target volume. Directory renames fail instead of silently
# copying across volumes, and never merge into an existing installation.
New-Item -ItemType Directory -Force -Path $root | Out-Null
$root = (Resolve-Path -LiteralPath $root).Path
$target = Join-Path $root 'Rasp.vst3'
$stage = Join-Path (Split-Path -Parent $root) ('Rasp-stage-' + [guid]::NewGuid().ToString('N'))
if ($stage.StartsWith($source+'\',[StringComparison]::OrdinalIgnoreCase)) { throw 'Invalid source directory' }
$files = Get-ChildItem -LiteralPath $source -Force -Recurse
foreach ($file in $files) {
    if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Linked file $file" }
}
Copy-Item -LiteralPath $source -Destination $stage -Force -Recurse
foreach ($file in $files) {
    if ($file.PSIsContainer) { continue }
    $staged = $stage + $file.FullName.Substring($source.Length)
    if ((Get-FileHash -LiteralPath $staged).Hash -ne (Get-FileHash -LiteralPath $file.FullName).Hash) {
        throw "Copy failed at $staged"
    }
}
if ($exists) {
    $backup = Join-Path $env:LOCALAPPDATA ('Rasp\Backups\' + (Get-Date -Format yyyyMMdd-HHmmss-fffffff))
    New-Item -ItemType Directory -Path $backup | Out-Null
    $previous = Join-Path (Resolve-Path -LiteralPath $backup).Path 'Rasp.vst3'
    [IO.Directory]::Move($target,$previous)
    Write-Output "Backup $previous"
}
try {
    [IO.Directory]::Move($stage,$target)
} catch {
    if ($exists -and !(Test-Path -LiteralPath $target)) {
        [IO.Directory]::Move($previous,$target)
    }
    throw
}
Write-Output "Verified $target\$module"
