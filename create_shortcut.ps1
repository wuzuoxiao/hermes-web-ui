$ws = New-Object -ComObject WScript.Shell
$s = $ws.CreateShortcut([Environment]::GetFolderPath('Desktop') + '\Hermes Web UI (E drive).lnk')
$s.TargetPath = 'E:\hermes-web-ui\Hermes Web UI.bat'
$s.WorkingDirectory = 'E:\hermes-web-ui'
$s.Description = 'Hermes Agent Web UI'
$s.Save()
Write-Output 'OK'
