$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$icon = "src/pratigo/assets/app_icon/pratigo_mini_logo.ico"
$main = "src/pratigo/main.py"

python -m PyInstaller --noconfirm --windowed --onefile `
  --name "Pratigo" `
  --icon $icon `
  --add-data "src/pratigo/assets;pratigo/assets" `
  --add-data "src/pratigo/data;pratigo/data" `
  --add-data "src/pratigo/database/pratigo.db;pratigo/database" `
  $main
