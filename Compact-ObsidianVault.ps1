param([switch] $Force)

$ErrorActionPreference = 'Stop'
$vault = [Environment]::GetEnvironmentVariable('OBSIDIAN_VAULT', 'User')
if ($vault -notin @('D:\AI\Obsidian', 'O:\Vault')) {
    throw 'OBSIDIAN_VAULT must point to the configured local vault.'
}
$root = Get-Item -LiteralPath $vault
if ($root.Attributes -band [IO.FileAttributes]::ReparsePoint) {
    throw 'The vault root is a reparse point.'
}
if ($vault -eq 'O:\Vault') {
    $volume = Get-Volume -DriveLetter O
    if ($volume.FileSystemLabel -ne 'ObsidianVault' -or $volume.Size -gt 25000000000) {
        throw 'O: is not the capped Obsidian volume.'
    }
    $nearLimit = $volume.SizeRemaining -le 1000000000
} else {
    $bytes = (Get-ChildItem -LiteralPath $vault -Recurse -Force -File -Attributes !ReparsePoint |
        Measure-Object Length -Sum).Sum
    $nearLimit = $bytes -ge 25000000000
}
if (-not ($Force -or $nearLimit)) { return }

# Process each directory separately so compact.exe cannot follow a junction.
$dirs = [Collections.Generic.Queue[IO.DirectoryInfo]]::new()
$dirs.Enqueue($root)
while ($dirs.Count) {
    $directory = $dirs.Dequeue()
    $output = & compact.exe /C /A /Q $directory.FullName
    if ($LASTEXITCODE) { throw ($output -join [Environment]::NewLine) }
    foreach ($item in Get-ChildItem -LiteralPath $directory.FullName -Force -Attributes !ReparsePoint) {
        if ($item.PSIsContainer) {
            $dirs.Enqueue($item)
        } elseif (-not ($item.Attributes -band [IO.FileAttributes]::Compressed)) {
            $output = & compact.exe /C /A /Q $item.FullName
            if ($LASTEXITCODE) { throw ($output -join [Environment]::NewLine) }
        }
    }
}
