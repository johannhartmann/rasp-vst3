[CmdletBinding()]
param(
    [string]$Bundle = "$PSScriptRoot\..\build\win\bin\whisky-and-cigars.vst3",
    [switch]$Update,
    [switch]$AllUsers
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Bundle).Path
$name = Split-Path -Leaf $source
# All three names have the same VST3 class ID. Allow an old backup for rollback.
$names = @('whisky-and-cigars.vst3','throat-riot.vst3','Rasp.vst3')
if ($name -notin $names) { throw 'Expected whisky-and-cigars.vst3 bundle' }
$platform = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
$arch = switch ($platform) {
    'X64' { 'x86_64-win' }
    'Arm64' { 'arm64-win' }
    default { throw "Unsupported architecture $platform" }
}
$module = "Contents\$arch\$name"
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
$installed = $null
foreach ($candidate in $names) {
    if (Test-Path -LiteralPath "$other\$candidate") { throw "Duplicate plug-in at $other" }
    if (Test-Path -LiteralPath "$root\$candidate") {
        if ($installed) { throw "Duplicate plug-in at $root" }
        $installed = Join-Path $root $candidate
    }
}
if ($installed) {
    if ($source -eq $installed) { throw 'Source is the installed bundle' }
    if (!$Update) { throw 'Whisky and Cigars exists. Close hosts and use -Update to back up and replace it.' }
    if ((Get-Item -LiteralPath $installed).Attributes -band [IO.FileAttributes]::ReparsePoint) {
        throw 'Will not update a junction'
    }
    if (!(Test-Path -LiteralPath "$installed\Contents\Resources\DPF-LICENSE.txt" -PathType Leaf)) {
        throw 'Unrecognized installed bundle'
    }
}
# Stage on the target volume. Directory renames fail instead of silently
# copying across volumes, and never merge into an existing installation.
New-Item -ItemType Directory -Force -Path $root | Out-Null
$root = (Resolve-Path -LiteralPath $root).Path
$target = Join-Path $root $name
$stage = Join-Path (Split-Path -Parent $root) ('whisky-and-cigars-stage-' + [guid]::NewGuid().ToString('N'))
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
if ($installed) {
    $backup = Join-Path $env:LOCALAPPDATA ('whisky-and-cigars\Backups\' + (Get-Date -Format yyyyMMdd-HHmmss-fffffff))
    New-Item -ItemType Directory -Path $backup | Out-Null
    $previous = Join-Path (Resolve-Path -LiteralPath $backup).Path (Split-Path -Leaf $installed)
    [IO.Directory]::Move($installed,$previous)
    Write-Output "Backup $previous"
}
try {
    [IO.Directory]::Move($stage,$target)
} catch {
    if ($installed -and !(Test-Path -LiteralPath $installed)) {
        [IO.Directory]::Move($previous,$installed)
    }
    throw
}
Write-Output "Verified $target\$module"
