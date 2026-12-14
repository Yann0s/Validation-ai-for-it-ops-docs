# Cree (ou met a jour) le raccourci de capture sur le Bureau de l'utilisateur courant,
# avec la combinaison Ctrl+Alt+C.
$ws = New-Object -ComObject WScript.Shell
$lnk = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Capture ecran.lnk'
$s = $ws.CreateShortcut($lnk)
$s.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$s.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File C:\Lab\capture.ps1'
$s.WorkingDirectory = 'C:\Lab'
$s.Hotkey = 'Ctrl+Alt+C'
$s.Description = 'Capture ecran vers C:\Lab\captures'
$s.IconLocation = (Join-Path $env:SystemRoot 'System32\imageres.dll') + ',68'
$s.Save()

"raccourci : $lnk"
"existe    : " + (Test-Path $lnk)
"touches   : " + $s.Hotkey
"cible     : " + $s.TargetPath
