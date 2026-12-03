param([string]$Version = "0.1.0")
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$Version = $Version.TrimStart("v")

Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
Push-Location frontend
npm ci
npx nuxi generate
Pop-Location

python -m pip install -r requirements.txt -r installer/requirements-build.txt
python -m PyInstaller --noconfirm --clean --distpath dist --workpath build/pyinstaller installer/legend_guess.spec

$Iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe"
if (-not (Test-Path $Iscc)) { $Iscc = "ISCC.exe" }
& $Iscc "/DAppVersion=$Version" installer\LegendGuess.iss
Write-Host "Built dist\LegendGuess-Setup-$Version.exe"
