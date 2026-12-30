"""Refresh the host's monochrome Lucide masks after updating lucide.json."""
from pathlib import Path
import json,zipfile
from PySide6.QtCore import Qt,QByteArray,QBuffer,QIODevice
from PySide6.QtGui import QImage,QPainter
from PySide6.QtSvg import QSvgRenderer
from studio_ui import ALIASES

def build(folder):
    svg=json.loads((folder/'lucide.json').read_text('utf8'))
    with zipfile.ZipFile(folder/'glyphs.dat','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,xml in svg.items():
            image=QImage(72,72,QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            painter=QPainter(image);painter.setRenderHint(QPainter.Antialiasing)
            renderer=QSvgRenderer(xml.replace('currentColor','#ffffff').replace('stroke-width="2"','stroke-width="1.75"').encode())
            renderer.render(painter);painter.end()
            arr=QByteArray()
            stream=QBuffer(arr);stream.open(QIODevice.WriteOnly)
            image.save(stream,'PNG');stream.close()
            z.writestr(zipfile.ZipInfo(name),bytes(arr))
        z.writestr(zipfile.ZipInfo('aliases.json'),json.dumps(ALIASES))

if __name__=='__main__':build(Path(__file__).parent)
