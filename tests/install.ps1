[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Bundle,
    [Parameter(Mandatory)][string]$Previous,
    [string]$Installer
)
$ErrorActionPreference = 'Stop'
if (!$Installer) { $Installer = Join-Path $PSScriptRoot '..\scripts\install.ps1' }
# Isolated install roots. Never point the update test at a host scan path.
$originalUser = $env:LOCALAPPDATA
$originalSystem = $env:CommonProgramFiles
$build = (Resolve-Path -LiteralPath "$PSScriptRoot\..\build").Path
$work = Join-Path $build ('install-check-' + [guid]::NewGuid().ToString('N'))

function Assert-WhiskyAndCigarsBundle([string]$Expected,[string]$Actual) {
    $expectedFiles = Get-ChildItem -LiteralPath $Expected -Recurse -File
    $actualFiles = Get-ChildItem -LiteralPath $Actual -Recurse -File
    if ($expectedFiles.Count -ne $actualFiles.Count) { throw 'Bundle file count mismatch' }
    foreach ($item in $expectedFiles) {
        $other = $Actual + $item.FullName.Substring($Expected.Length)
        if ((Get-FileHash -LiteralPath $item.FullName).Hash -ne (Get-FileHash -LiteralPath $other).Hash) {
            throw "Hash mismatch at $other"
        }
    }
}

try {
    $env:LOCALAPPDATA = Join-Path $work 'Local'
    $env:CommonProgramFiles = Join-Path $work 'System'
    $target = Join-Path $env:LOCALAPPDATA 'Programs\Common\VST3\whisky-and-cigars.vst3'
    $new = (Resolve-Path -LiteralPath $Bundle).Path
    $old = (Resolve-Path -LiteralPath $Previous).Path
    $oldName = Split-Path -Leaf $old
    $oldTarget = Join-Path (Split-Path -Parent $target) $oldName
    # Moving from x64 to the combined bundle can keep exactly the same x64 DLL.
    # The integrity checks below must then distinguish the two directory trees.
    if ($old -eq $new) {
        throw 'Two separate bundles required'
    }
    & $Installer -Bundle $old
    Assert-WhiskyAndCigarsBundle $old $oldTarget
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Whisky and Cigars exists*') { throw }; $refused=$true }
    if (!$refused) { throw 'Overwrote bundle without explicit update' }
    Assert-WhiskyAndCigarsBundle $old $oldTarget
    & $Installer -Bundle $new -Update
    Assert-WhiskyAndCigarsBundle $new $target
    $copies = @(Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\whisky-and-cigars\Backups" -Directory)
    if ($copies.Count -ne 1) { throw 'Expected one backup' }
    $backup = Join-Path $copies[0].FullName $oldName
    Assert-WhiskyAndCigarsBundle $old $backup
    & $Installer -Bundle $backup -Update
    Assert-WhiskyAndCigarsBundle $old $oldTarget
    Assert-WhiskyAndCigarsBundle $old $backup
    $quarantine = Join-Path $work 'uninstalled'
    [IO.Directory]::Move($oldTarget,$quarantine)
    if ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $oldTarget)) { throw 'Still installed' }
    Assert-WhiskyAndCigarsBundle $old $quarantine
    & $Installer -Bundle $new -AllUsers
    Assert-WhiskyAndCigarsBundle $new (Join-Path $env:CommonProgramFiles 'VST3\whisky-and-cigars.vst3')
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Duplicate plug-in*') { throw }; $refused=$true }
    if (!$refused) { throw 'Duplicate scan paths permitted' }
    Write-Output 'New install, update guard, rollback, removal, system install and duplicate guard passed'
} finally {
    $env:LOCALAPPDATA = $originalUser
    $env:CommonProgramFiles = $originalSystem
}
