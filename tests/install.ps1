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

function Assert-ThroatRiotBundle([string]$Expected,[string]$Actual) {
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
    $target = Join-Path $env:LOCALAPPDATA 'Programs\Common\VST3\throat-riot.vst3'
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
    Assert-ThroatRiotBundle $old $oldTarget
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Throat Riot exists*') { throw }; $refused=$true }
    if (!$refused) { throw 'Overwrote bundle without explicit update' }
    Assert-ThroatRiotBundle $old $oldTarget
    & $Installer -Bundle $new -Update
    Assert-ThroatRiotBundle $new $target
    $copies = @(Get-ChildItem -LiteralPath "$env:LOCALAPPDATA\throat-riot\Backups" -Directory)
    if ($copies.Count -ne 1) { throw 'Expected one backup' }
    $backup = Join-Path $copies[0].FullName $oldName
    Assert-ThroatRiotBundle $old $backup
    & $Installer -Bundle $backup -Update
    Assert-ThroatRiotBundle $old $oldTarget
    Assert-ThroatRiotBundle $old $backup
    $quarantine = Join-Path $work 'uninstalled'
    [IO.Directory]::Move($oldTarget,$quarantine)
    if ((Test-Path -LiteralPath $target) -or (Test-Path -LiteralPath $oldTarget)) { throw 'Still installed' }
    Assert-ThroatRiotBundle $old $quarantine
    & $Installer -Bundle $new -AllUsers
    Assert-ThroatRiotBundle $new (Join-Path $env:CommonProgramFiles 'VST3\throat-riot.vst3')
    $refused = $false
    try { & $Installer -Bundle $new } catch { if ($_ -notlike '*Duplicate plug-in*') { throw }; $refused=$true }
    if (!$refused) { throw 'Duplicate scan paths permitted' }
    Write-Output 'New install, update guard, rollback, removal, system install and duplicate guard passed'
} finally {
    $env:LOCALAPPDATA = $originalUser
    $env:CommonProgramFiles = $originalSystem
}
