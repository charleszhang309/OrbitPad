from pathlib import Path
from importlib import metadata
import sys,shutil
root=Path(__file__).resolve().parent
folder=root/'dist/OrbitPad'
licenses=folder/'notices'
licenses.mkdir(exist_ok=True)
for name in ['pycaw','comtypes','pystray','psutil','hidapi','six','Pillow','pyinstaller','packaging']:
    dist=metadata.distribution(name)
    for rel in dist.files:
        if rel.name.lower().startswith(('license','copying','notice')):
            shutil.copyfile(dist.locate_file(rel),licenses/(name+'-'+rel.name))
for file in ['LICENSE.txt','LICENSE']:
    if (Path(sys.base_prefix)/file).exists():shutil.copyfile(Path(sys.base_prefix)/file,licenses/'Python.txt')
for file in ['README.md','README.zh-CN.md','LICENSE','CONTRIBUTING.md','CHANGELOG.md']:
    if (root/file).exists():shutil.copyfile(root/file,folder/file)
assets=root/'development'/'source'
shutil.copyfile(assets/'LICENSE-Lucide.txt',licenses/'Lucide.txt')
shutil.copyfile(root/'docs'/'third-party.md',licenses/'third-party.md')
# Build directories can survive a previous release.
(folder/'docs'/'MAC-AGENT.md').unlink(missing_ok=True)
for doc in ['hardware.md','third-party.md']:
    path=root/'docs'/doc
    if path.exists():
        (folder/'docs').mkdir(exist_ok=True)
        shutil.copy2(path,folder/'docs'/doc)
for path in (root/'docs'/'images').glob('v0[456]-*'):
    (folder/'docs'/'images').mkdir(parents=True,exist_ok=True)
    shutil.copy2(path,folder/'docs'/'images'/path.name)
# Both of pystray's standard v3 license texts also accompany Qt and PySide.
for origin,name in [('pystray-COPYING.LGPL','LGPL-3.0.txt'),('pystray-COPYING','GPL-3.0.txt')]:
    shutil.copyfile(licenses/origin,licenses/name)
shutil.make_archive(str(root/'dist/OrbitPad-windows-x64'),'zip',folder.parent,folder.name)
