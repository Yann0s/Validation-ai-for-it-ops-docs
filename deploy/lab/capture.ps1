# Capture d'écran du lab — déclenchée par le raccourci Ctrl+Alt+C
# Écrit un PNG horodaté dans C:\Lab\captures et copie l'image dans le presse-papiers.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

$dir = 'C:\Lab\captures'
if (-not (Test-Path $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }

$b = [System.Windows.Forms.SystemInformation]::VirtualScreen
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.CopyFromScreen($b.Left, $b.Top, 0, 0, $b.Size)

$name = Join-Path $dir ('capture-' + (Get-Date -Format 'yyyyMMdd-HHmmss') + '.png')
$bmp.Save($name, [System.Drawing.Imaging.ImageFormat]::Png)

try { [System.Windows.Forms.Clipboard]::SetImage($bmp) } catch { }

$g.Dispose()
$bmp.Dispose()

# Petit retour visuel : bulle dans la zone de notification, sans bloquer
try {
    $n = New-Object -ComObject Wscript.Shell
    $null = $n.Popup("Capture enregistree : $name", 2, "Capture ecran", 0)
} catch { }

Write-Host "OK $name"
