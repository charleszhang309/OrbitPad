$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$src = 'development/source'
python development/tests/test_release_docs.py
if ($LASTEXITCODE) { throw 'Synchronize release notes and both READMEs before packaging.' }
python -m PyInstaller --clean --noconfirm --noupx --windowed --onedir --name OrbitPad --icon "$src/kine.ico" --add-data "$src/kine.ico;." --add-data "$src/kine-adobe.json;." --add-data "$src/kine-office.json;." --add-data "$src/via-demo.json;." --add-data "$src/lucide.json;." --add-data "$src/glyphs.dat;." --hidden-import pystray._win32 --exclude-module pytest --exclude-module numpy "$src/pad_center.py"
if ($LASTEXITCODE) { throw 'Build failed' }
python package_release.py
if ($LASTEXITCODE) { throw 'Packaging failed' }
