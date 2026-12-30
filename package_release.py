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
for file in ['README.md','LICENSE']:
    if (root/file).exists():shutil.copyfile(root/file,folder/file)
shutil.make_archive(str(root/'dist/OrbitPad-windows-x64'),'zip',folder.parent,folder.name)
