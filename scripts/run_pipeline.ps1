param(
  [string]$Config = "config.example.yaml",
  [int]$Limit = 1
)

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

$LogDir = Join-Path $ProjectRoot "logs"
New-Item -ItemType Directory -Force -Path $LogDir | Out-Null
$Stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$LogPath = Join-Path $LogDir "run-$Stamp.log"

python run.py run -c $Config -n $Limit *>&1 | Tee-Object -FilePath $LogPath
