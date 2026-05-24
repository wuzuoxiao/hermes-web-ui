$ws = New-Object -ComObject WScript.Shell
$desktop = [Environment]::GetFolderPath('Desktop')

$links = @(
    "$desktop\Hermes Agent (CLI).lnk",
    "$desktop\Hermes Web UI.lnk",
    "$desktop\Hermes Web UI (E drive).lnk"
)

foreach ($link in $links) {
    if (Test-Path $link) {
        $s = $ws.CreateShortcut($link)
        Write-Output "=== $link ==="
        Write-Output "Target: $($s.TargetPath)"
        Write-Output "Args: $($s.Arguments)"
        Write-Output "Dir: $($s.WorkingDirectory)"
        Write-Output ""
    }
}
