<#
.SYNOPSIS
Provision the capped vault volume.
.DESCRIPTION
Create and attach the dynamic VHDX and register startup mounting.
.EXAMPLE
.\Install-ObsidianLimit.ps1
.NOTES
Name: Install-ObsidianLimit.ps1
Component: Obsidian
Maintainer: HomeLab
Parameters: None
Execution: Manual
Trigger: Developer
Dependencies: Hyper-V, DiskPart, ScheduledTasks and NTFS
Permissions: Elevated vault owner
Inputs: D:\AI\Obsidian and free drive letter O
Outputs: Vault VHDX, O:\Vault and mount task
Logging: Console
ExitCodes: Errors throw
SideEffects: Creates a disk and changes OBSIDIAN_VAULT
Recovery: Keep the original vault and restore the previous user variable if provisioning fails
#>
#Requires -RunAsAdministrator
$ErrorActionPreference = 'Stop'
$source = 'D:\AI\Obsidian'
$target = 'O:\Vault'
$base = Join-Path $env:ProgramData 'ObsidianVaultStorage'
$image = Join-Path $base 'ObsidianVault.vhdx'
$mount = Join-Path $base 'mount.diskpart'
$size = 23841 * 1MB

if ([Environment]::GetEnvironmentVariable('OBSIDIAN_VAULT', 'User') -ne $source) {
    throw 'Run as the administrator of the Windows account that owns the existing vault.'
}
if (Get-Process -Name Obsidian -ErrorAction SilentlyContinue) {
    throw 'Close Obsidian before migrating its vault.'
}
if (Get-PSDrive -Name O -ErrorAction SilentlyContinue) {
    throw 'Drive O: is already in use.'
}
if ((Test-Path -LiteralPath $base) -or (Get-ScheduledTask -TaskPath '\HomeLab\Applications\Obsidian\' -TaskName 'MountVault' -ErrorAction SilentlyContinue)) {
    throw 'An existing storage setup needs to be inspected before retrying.'
}
if (-not (Test-Path -LiteralPath (Join-Path $source '.obsidian') -PathType Container)) {
    throw 'The existing vault is missing.'
}
if ((Get-Volume -FilePath $env:ProgramData).SizeRemaining -lt $size) {
    throw 'The system drive has insufficient free space for the vault.'
}

New-Item -ItemType Directory -Path $base | Out-Null
& icacls.exe $base /grant '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' /inheritance:r | Out-Null
if ($LASTEXITCODE) { throw 'Could not secure the VHD storage directory.' }
New-VHD -Path $image -Dynamic -SizeBytes $size | Out-Null
# DiskPart's default attachment allows Windows to enforce the NTFS vault ACL.
@("select vdisk file=`"$image`"", 'attach vdisk') | Set-Content -LiteralPath $mount -Encoding ascii
& diskpart.exe /s $mount
if ($LASTEXITCODE) { throw 'Could not attach the capped VHD.' }
$disk = Get-DiskImage -ImagePath $image | Get-Disk
$disk | Initialize-Disk -PartitionStyle GPT
$partition = New-Partition -DiskNumber $disk.Number -DriveLetter O -UseMaximumSize
$volume = $partition | Format-Volume -FileSystem NTFS -AllocationUnitSize 4096 -NewFileSystemLabel 'ObsidianVault' -Confirm:$false
if ($volume.DriveLetter -ne 'O' -or $volume.Size -gt 25000000000) {
    throw 'The new volume did not mount with the expected capacity.'
}
New-Item -ItemType Directory -Path $target | Out-Null
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
& icacls.exe $target /grant "*${sid}:(OI)(CI)M" '*S-1-5-18:(OI)(CI)F' '*S-1-5-32-544:(OI)(CI)F' /inheritance:r | Out-Null
if ($LASTEXITCODE) { throw 'Could not grant the vault owner access.' }
& compact.exe /C /Q $target
if ($LASTEXITCODE) { throw 'Could not enable NTFS compression.' }
& robocopy.exe $source $target /E /XJ /COPY:DAT /DCOPY:DAT /R:1 /W:1
if ($LASTEXITCODE -ge 8) { throw 'Vault copy failed. The source is still available.' }

$action = New-ScheduledTaskAction -Execute 'C:\Windows\System32\diskpart.exe' -Argument "/s `"$mount`""
Register-ScheduledTask -TaskPath '\HomeLab\Applications\Obsidian\' -TaskName 'MountVault' -Description 'Obsidian | Mount vault VHDX with DiskPart at startup as SYSTEM | Task Scheduler history | Retry after checking the image and drive letter' -Action $action -Trigger (New-ScheduledTaskTrigger -AtStartup) `
    -User SYSTEM -RunLevel Highest | Out-Null
[Environment]::SetEnvironmentVariable('OBSIDIAN_VAULT', $target, 'User')
Write-Output "Vault at $target on $($volume.Size) byte NTFS volume. Original retained at $source."
