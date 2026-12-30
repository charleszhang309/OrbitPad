# Contributing

For bugs, include the OrbitPad version, Windows build, app, keyboard layout, connection mode, steps and expected result. Remove private paths, project names, serial numbers, tokens and chat text. Do not attach firmware or personal configuration dumps.

## Windows development

Follow the Python setup in README. Use a normal Windows desktop session for the Tk tests. From the repository root in PowerShell:

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
New-Item -ItemType Directory simulation -Force | Out-Null
python -m unittest discover -s development/tests -p "test_*.py" -v
python -m pip install pyinstaller==6.22.3
.\build.ps1
```

The resulting ZIP is in dist. The build replaces the previous dist/OrbitPad build. The main application entry point is development/source/pad_center.py. Use development/render_demo.py to regenerate the sample animation. The optional Lightroom simulator additionally requires lupa and a Lua 5.1 runtime supplied by that package.

UI ideas are inspired by [Kando menu themes](https://github.com/kando-menu/menu-themes), [Glisse](https://github.com/0kzh/glisse) and the NekoDrop settings layout. OrbitPad draws its own interface. Dependency notices ship with the Windows distribution.
