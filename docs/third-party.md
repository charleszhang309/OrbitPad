# Notices and source code

OrbitPad's own source is available under the [MIT license](https://github.com/charleszhang309/OrbitPad/blob/main/LICENSE). The Windows build includes third-party libraries under their respective licenses.

* **Qt for Python (PySide6 Essentials, Shiboken6) and Qt 6.11.1** are used under LGPLv3. These are dynamically loaded, unmodified libraries from the PySide6 binary wheels. See the [Qt for Python notices](https://doc.qt.io/qtforpython-6/licenses.html), [Qt component notices](https://doc.qt.io/qt-6/licenses-used-in-qt.html) and [PySide6 project](https://pypi.org/project/PySide6-Essentials/6.11.1/). Source is available from the [Qt 6.11.1 source archive](https://download.qt.io/archive/qt/6.11/6.11.1/single/) and the [Qt for Python source tree](https://code.qt.io/cgit/pyside/pyside-setup.git/?h=v6.11.1). License copies are in `notices/LGPL-3.0.txt` and `notices/GPL-3.0.txt` inside the Windows package. You can replace the libraries with compatible modified versions. OrbitPad imposes no restriction on modifying those libraries or debugging such modifications.
* **Lucide** icons are bundled as SVG paths and rendered masks from `lucide-static@0.552.0`. See [the Lucide license](https://lucide.dev/license) and the included `Lucide.txt` for full attribution.
* Python, Pillow, comtypes, pycaw, pystray, hidapi, six, psutil, packaging and PyInstaller notices are bundled in the Windows package.

OrbitPad is an independent project. The listed apps and hardware are identified for compatibility. Their publishers do not sponsor this project.
