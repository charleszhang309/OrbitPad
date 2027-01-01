# Contributing

For bugs, include the OrbitPad version, Windows build, app, keyboard layout, connection mode, steps and expected result. Remove private paths, project names, serial numbers, tokens and chat text. Do not attach firmware or personal configuration dumps.

## Windows development

Keep GitHub About short and bilingual. Revise it only when the product’s purpose or platform support changes significantly. Keep version history in GitHub Releases and CHANGELOG.md.

For each Windows or macOS release, review both READMEs for current features, examples, screenshots, platform support and download links. Update the in-app version and release notes. Run python development/tests/test_release_docs.py before packaging and verify published downloads afterward.

Follow the Python setup in README. Use a Windows desktop session for Tk. Run Qt interaction tests offscreen. Keep device writes and live input out of automated tests. In PowerShell, start at the repository root.

```powershell
$env:Path = "$PWD\.venv\Scripts;$env:Path"
New-Item -ItemType Directory simulation -Force | Out-Null
$env:QT_QPA_PLATFORM = "offscreen"
python -m unittest discover -s development/tests -p "test_*.py" -v
Remove-Item Env:QT_QPA_PLATFORM
python -m pip install pyinstaller==6.22.3
.\build.ps1
```

The resulting ZIP is in dist. The build replaces the previous dist/OrbitPad build. The main application entry point is development/source/pad_center.py. Run `python development/render_demo.py` in a Windows desktop session to regenerate both localized examples from fixtures. Screenshots must exclude personal configuration, recent documents and desktop contents. Add translations for control labels, descriptions and errors in the studio_*_en.py catalogs. Test the English and Chinese views with the keyboard switch on and off. The optional Lightroom simulator additionally requires lupa and a Lua 5.1 runtime supplied by that package.

UI ideas are inspired by [Kando menu themes](https://github.com/kando-menu/menu-themes), [Glisse](https://github.com/0kzh/glisse) and the NekoDrop settings layout. OrbitPad draws its own interface. Dependency notices ship with the Windows distribution.
