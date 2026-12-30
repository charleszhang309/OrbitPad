"""Offline demo. Render the same localized Windows wheel and Qt editor that ship in OrbitPad.

Uses in-memory fixtures only. Never enumerates the user's apps, opens hardware,
sends input, patches labels or reads the user's OrbitPad configuration.
"""
from pathlib import Path
import os,sys,math,io
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent/'source'))
from PySide6.QtCore import Qt,QPointF,QRectF,QEvent
from PySide6.QtGui import QPainter,QLinearGradient,QColor,QImage,QPen,QRadialGradient
from PySide6.QtWidgets import QApplication
import pad_profiles as pf
import pad_wheel
import studio_schema as model
import studio_words as words
from studio_canvas import point
from studio_window import Studio
from studio_ui import font,draw_icon
OUT=Path(__file__).resolve().parents[1]/'docs/images'

def fixture(lang):
    c=model.migrate(pf.first_run(),fresh=True)
    c.update(language=lang,animations=False,compact=True)
    c['theme']['scale']=110
    c['theme']['color']='#88dfd1'
    return pf.validate(c)

def render_control(app,lang):
    c=fixture(lang)
    c['macros']['example']=dict(name='Copy & search' if lang=='en' else '复制并查找',app='',steps=[
        dict(type='builtin',value='OD:copy'),dict(type='delay',value=220),
        dict(type='key',value='Ctrl+F'),dict(type='delay',value=250),dict(type='builtin',value='OD:paste')])
    w=Studio(c,scan=False,foreground='codex')
    w.setAttribute(Qt.WA_DontShowOnScreen)
    w.resize(1216,798)
    w.show()
    def snap(page):
        app.processEvents();app.processEvents()
        assert w.grab().save(str(OUT/f'v04-{page}.{lang}.png'))
    w.set_slot('2')
    snap('design')
    w.go('macros')
    snap('macros')
    w.cfg['mouse_release']=True
    w.cfg['palette']='light'
    w.draft.base.update(mouse_release=True,palette='light')
    w.go('settings','mouse')
    snap('mouse')
    w.draft.discard()
    w.close()
    w.deleteLater()
    app.sendPostedEvents(None,QEvent.DeferredDelete)

def frame(c,index,key,lang,pos):
    canvas=QImage(1180,502,QImage.Format_RGB32)
    p=QPainter(canvas)
    p.setRenderHints(QPainter.Antialiasing|QPainter.TextAntialiasing|QPainter.SmoothPixmapTransform)
    g=QLinearGradient(0,0,1180,480)
    g.setColorAt(0,QColor('#10151d'));g.setColorAt(1,QColor('#182534'))
    p.fillRect(canvas.rect(),g)
    cxy=QPointF(880,251)
    soft=QRadialGradient(cxy,470)
    soft.setColorAt(0,QColor(110,211,193,79));soft.setColorAt(1,QColor(100,170,234,0))
    p.fillRect(canvas.rect(),soft)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor('#2e4154'))
    for x in range(470,1180,21):
        for y in range(10,502,21):p.drawEllipse(QPointF(x,y),.92,.92)
    p.setBrush(Qt.NoBrush);p.setPen(QPen(QColor('#32475b'),1))
    for r in (249,282,354):p.drawEllipse(cxy,r,r)
    def label(x,y,text,sz,tint='#f0f4f9',bold=False):
        p.setFont(font(sz,bold));p.setPen(QColor(tint))
        p.drawText(QRectF(x,y-50,555,100),Qt.AlignVCenter|Qt.AlignLeft,text)
    p.setPen(Qt.NoPen);p.setBrush(QColor('#86e1cf'))
    for i,h in enumerate([19,34,24,14]):p.drawRoundedRect(QRectF(64+i*10,73-h/2,5.5,h),3,3)
    label(115,73,'OrbitPad',27,bold=True)
    en=lang=='en'
    label(59,166,'Hold. Aim. Release.' if en else '按住，指向，松手。',51,'#f0f4fb',True)
    label(60,232,'Get back to work.' if en else '让操作触手可及。',51,'#89e2d1',True)
    label(64,308,'A shortcut wheel for the app in focus.' if en else '跟随当前应用切换的快捷圆盘。',22,'#aab9ce')
    for i,(label_text,slug) in enumerate([('Codex','terminal'),('Browser' if en else '浏览器','globe'),('VS Code','code-xml')]):
        x=63+i*154
        chosen=index==[0,2,3][i]
        col='#8be3d1' if chosen else '#a9bace'
        p.setBrush(QColor('#1e3b3e' if chosen else '#1b2431'))
        p.setPen(QPen(QColor('#467870' if chosen else '#354253'),1))
        p.drawRoundedRect(QRectF(x,381,142,47),11,11)
        draw_icon(p,slug,x+25,404,col,20)
        label(x+45,404,label_text,17,col,chosen)
    dial=pad_wheel.paint(dict(c,_hover=key,_mouse=True,_release=True),index,key,'OrbitPad',ready=False)
    img=QImage(dial.tobytes(),dial.width,dial.height,QImage.Format_RGBA8888).copy()
    p.drawImage(QRectF(658,29,444,444),img)
    angle=pf.RING.index(key)*45
    ptr=point(cxy,angle,195)
    p.translate(ptr);p.rotate(angle)
    p.setPen(QPen(QColor('#101822'),2))
    p.setBrush(QColor('#edf8ff'))
    from PySide6.QtGui import QPolygonF
    p.drawPolygon(QPolygonF([QPointF(0,-9),QPointF(9,13),QPointF(0,9),QPointF(-9,13)]))
    p.end()
    if pos==0:canvas.save(str(OUT/f'v04-hero.{lang}.png'))
    rgb=canvas.convertToFormat(QImage.Format_RGB888)
    return Image.frombytes('RGB',(1180,502),rgb.constBits().tobytes())

def main():
    app=QApplication([]);app.setStyle('Fusion')
    OUT.mkdir(parents=True,exist_ok=True)
    for lang in ['en','zh']:
        words.language(lang)
        render_control(app,lang)
        c=fixture(lang)
        order=[(i,k) for i,keys in [(0,'923'),(2,'789'),(3,'842')] for k in keys]
        frames=[frame(c,i,k,lang,pos) for pos,(i,k) in enumerate(order)]
        frames[0].save(OUT/f'v04-demo.{lang}.gif',save_all=True,append_images=frames[1:],
                       duration=[1280,740,900]*3,loop=0,optimize=True)
if __name__=='__main__':main()
