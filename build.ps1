$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$src = 'development/source'
python development/tests/test_release_docs.py
if ($LASTEXITCODE) { throw 'Synchronize release notes and both READMEs before packaging.' }
# Some Python distributions load an additional trust policy at SSLContext creation.
$policy = python -c "import ssl,pathlib; ssl.create_default_context(); print(pathlib.Path(ssl.__file__).with_name('codex-rejected-cas.pem'))"
if ($LASTEXITCODE) { throw 'Build environment TLS initialization failed.' }
$tlsData = @()
if (Test-Path -LiteralPath $policy -PathType Leaf) { $tlsData = @('--add-data', "$policy;.") }
python -m PyInstaller @tlsData --clean --noconfirm --noupx --windowed --onedir --name OrbitPad --icon "$src/kine.ico" --add-data "$src/kine.ico;." --add-data "$src/kine-adobe.json;." --add-data "$src/kine-office.json;." --add-data "$src/via-demo.json;." --add-data "$src/lucide.json;." --add-data "$src/glyphs.dat;." --hidden-import pystray._win32 --exclude-module pytest --exclude-module numpy "$src/pad_center.py"
if ($LASTEXITCODE) { throw 'Build failed' }
$probe = Start-Process -FilePath "$PSScriptRoot/dist/OrbitPad/OrbitPad.exe" -ArgumentList '--check-https' -WindowStyle Hidden -PassThru -Wait
if ($probe.ExitCode -ne 0) { throw 'Packaged HTTPS initialization failed.' }
python package_release.py
if ($LASTEXITCODE) { throw 'Packaging failed' }
