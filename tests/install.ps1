[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Bundle,
    [Parameter(Mandatory)][string]$Previous,
    [string]$Installer = "$PSScriptRoot\..\scripts\install.ps1"
)
$ErrorActionPreference = 'Stop'
# Isolated install roots. Never point the update test at a host scan path.
$originalUser = $env:LOCALAPPDATA
$originalSystem = $env:CommonProgramFiles
$build = (Resolve-Path -LiteralPath "$PSScriptRoot\..\build").Path
$work = Join-Path $build ('install-check-' + [guid]::NewGuid().ToString('N'))

function Assert-RaspBundle([string]$Expected,[string]$Actual) {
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
    $target = Join-Path $env:LOCALAPPDATA 'Programs\Common\VST3\Rasp.vst3'
    $new = (Resolve-Path -LiteralPath $Bundle).Path
    $old = (Resolve-Path -LiteralPath $Previous).Path
    # Moving from x64 to the combined bundle can keep exactly the same x64 DLL.
    # The integrity checks below must then distinguish the two directory trees.
    if ($old -eq $new) {
        throw 'Two separate bundles required'
    }
    & $Installer -Bundle $old
    Assert-RaspBundle $old $target
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Rasp exists*') { throw }; $refused=$true }
    if (!$refused) { throw 'Overwrote bundle without explicit update' }
    Assert-RaspBundle $old $target
    & $Installer -Bundle $new -Update
    Assert-RaspBundle $new $target
    $copies = @(Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\Rasp\Backups" -Directory)
    if ($copies.Count -ne 1) { throw 'Expected one backup' }
    $backup = Join-Path $copies[0].FullName 'Rasp.vst3'
    Assert-RaspBundle $old $backup
    & $Installer -Bundle $backup -Update
    Assert-RaspBundle $old $target
    Assert-RaspBundle $old $backup
    $quarantine = Join-Path $work 'uninstalled'
    [IO.Directory]::Move($target,$quarantine)
    if (Test-Path -LiteralPath $target) { throw 'Still installed' }
    Assert-RaspBundle $old $quarantine
    & $Installer -Bundle $new -AllUsers
    Assert-RaspBundle $new (Join-Path $env:CommonProgramFiles 'VST3\Rasp.vst3')
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Duplicate plug-in*') { throw }; $refused=$true }
    if (!$refused) { throw 'Duplicate scan paths permitted' }
    Write-Output 'New install, update guard, rollback, removal, system install and duplicate guard passed'
} finally {
    $env:LOCALAPPDATA = $originalUser
    $env:CommonProgramFiles = $originalSystem
}
