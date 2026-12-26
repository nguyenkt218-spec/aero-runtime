$ErrorActionPreference = 'Stop'
$root = $PSScriptRoot
$python = Join-Path $root '.venv-build\Scripts\python.exe'

if (-not (Test-Path -LiteralPath $python)) {
    py -3 -m venv (Join-Path $root '.venv-build')
    if ($LASTEXITCODE -ne 0) { throw 'Không tạo được môi trường Python build. Hãy cài Python 3.10 trở lên.' }
}

& $python -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { throw 'Không cập nhật được pip.' }
& $python -m pip install -r (Join-Path $root 'requirements-build.txt')
if ($LASTEXITCODE -ne 0) { throw 'Không cài được thư viện build.' }

$releaseDir = Join-Path $root 'outputs\release'
$workDir = Join-Path $root 'work\pyinstaller'
New-Item -ItemType Directory -Force -Path $releaseDir, $workDir | Out-Null
& $python -m PyInstaller --noconfirm --clean --windowed --name AERO --paths (Join-Path $root 'src') --distpath $releaseDir --workpath $workDir (Join-Path $root 'main.py')
if ($LASTEXITCODE -ne 0) { throw 'PyInstaller không tạo được ứng dụng.' }

$zipPath = Join-Path $root 'outputs\AERO-Windows-x64.zip'
if (Test-Path -LiteralPath $zipPath) { Remove-Item -LiteralPath $zipPath -Force }
Compress-Archive -Path (Join-Path $releaseDir 'AERO\*') -DestinationPath $zipPath
Write-Host "Bản Windows đã tạo: $zipPath"
