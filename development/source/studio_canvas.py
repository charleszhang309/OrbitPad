"""The interactive wheel in the editor. All hit tests share the paint geometry."""
import base64
import math
from PySide6.QtCore import QByteArray,QBuffer,QIODevice
from studio_ui import *
import studio_schema as model
import pad_catalog as cat
from pad_icons import thumb

DRAG_CODE='application/x-orbitpad-slot'
DRAG_ACTION='application/x-orbitpad-action'

def png_icon(name):
    px=icon(name,'#c7d6ef',64).pixmap(QSize(64,64),1.)
    stream=QByteArray()
    buf=QBuffer(stream);buf.open(QIODevice.WriteOnly)
    px.save(buf,'PNG');buf.close()
    return base64.b64encode(bytes(stream)).decode('ascii')

@lru_cache(128)
def from_png(data):
    if not thumb(data,64):return None
    pix=QPixmap()
    pix.loadFromData(base64.b64decode(data),'PNG')
    return QIcon(pix)

def symbol(cfg,index,key):
    pair,data,*_=model.get_piece(cfg,index,key)
    return (from_png(data) if data else None) or cat.icon_for(*pair)

def point(center,angle,radius):
    r=math.radians(angle)
    return center+QPointF(math.sin(r)*radius,-math.cos(r)*radius)

def tint_alpha(c,alpha):
    v=QColor(c);v.setAlphaF(alpha);return v

def rect_at(xy,r):
    return QRectF(xy.x()-r,xy.y()-r,r*2,r*2)

class WheelCanvas(QWidget):
    picked=Signal(str)
    swapped=Signal(str,str)
    assigned=Signal(str,str)
    context=Signal(str,QPoint)
    def __init__(self,cfg,index,key='8',interactive=True,grid=True):
        super().__init__()
        self.cfg=cfg;self.i=index;self.key=key
        self.hover='';self.dragging=None;self.grid=grid;self.interactive=interactive
        self.setMinimumSize(300 if interactive else 200,300 if interactive else 200)
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
        self.setMouseTracking(interactive)
        self.setAcceptDrops(interactive)
        self.setAccessibleName(tr('圆盘预览'))
    def geometry_info(self):
        c=QPointF(self.width()/2,self.height()/2)
        return c,max(60,min(265,self.width()/2-19,self.height()/2-15))
    def hit(self,pos):
        c,r=self.geometry_info()
        p=pos-c
        ratio=math.hypot(p.x(),p.y())/r
        if ratio<.415:return '5'
        if ratio>1.04:return ''
        keys=model.wheel_keys(self.cfg,self.i)
        n=len(keys)
        a=math.degrees(math.atan2(p.x(),-p.y()))
        return keys[math.floor(a*n/360+.5)%n]
    def set_hover(self,key):
        if self.hover==key:return
        self.hover=key
        self.setCursor(Qt.PointingHandCursor if key else Qt.ArrowCursor)
        if key:
            name,code=model.slot(self.cfg,self.i,key)
            self.setToolTip(tr(name)+'  ·  '+tr(cat.describe(self.cfg,code)) if code else tr(name))
        else:self.setToolTip('')
        self.update()
    def mousePressEvent(self,e):
        if not self.interactive:return
        k=self.hit(e.position())
        if e.button()==Qt.LeftButton and k:self.dragging=(k,e.pos())
        elif e.button()==Qt.RightButton and k:self.context.emit(k,e.globalPosition().toPoint())
    def mouseMoveEvent(self,e):
        if not self.interactive:return
        self.set_hover(self.hit(e.position()))
        if self.dragging and e.buttons() & Qt.LeftButton:
            k,p=self.dragging
            if (e.pos()-p).manhattanLength()<QApplication.startDragDistance():return
            self.dragging=None
            drag=QDrag(self);data=QMimeData()
            data.setData(DRAG_CODE,k.encode())
            drag.setMimeData(data)
            drag.setPixmap(icon(symbol(self.cfg,self.i,k),'accent',32).pixmap(32))
            drag.setHotSpot(QPoint(16,16))
            drag.exec(Qt.MoveAction)
            self.set_hover('')
    def mouseReleaseEvent(self,e):
        if self.dragging and self.hit(e.position())==self.dragging[0]:
            self.key=self.dragging[0];self.picked.emit(self.key);self.update()
        self.dragging=None
    def leaveEvent(self,event):
        self.set_hover('')
    def dragEnterEvent(self,event):
        m=event.mimeData()
        if (event.source()==self and m.hasFormat(DRAG_CODE)) or (event.source() and m.hasFormat(DRAG_ACTION)):
            event.acceptProposedAction()
    def dragMoveEvent(self,event):
        self.set_hover(self.hit(event.position()))
        if self.hover:event.acceptProposedAction()
        else:event.ignore()
    def dragLeaveEvent(self,event):self.set_hover('')
    def dropEvent(self,event):
        key=self.hit(event.position())
        self.set_hover('')
        if not key or not event.source():return
        m=event.mimeData()
        if event.source()==self and m.hasFormat(DRAG_CODE):
            src=bytes(m.data(DRAG_CODE)).decode()
            if src!=key:self.swapped.emit(src,key)
        elif m.hasFormat(DRAG_ACTION):
            self.assigned.emit(key,bytes(m.data(DRAG_ACTION)).decode())
        else:return
        event.acceptProposedAction()
    def paintEvent(self,event):
        p=QPainter(self)
        p.setRenderHints(QPainter.Antialiasing|QPainter.TextAntialiasing|QPainter.SmoothPixmapTransform)
        try:self.paint(p)
        finally:p.end()
    def paint(self,p):
        c,r=self.geometry_info()
        if self.grid:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(C['canvas']))
            p.drawRoundedRect(QRectF(self.rect()),13,13)
            p.setBrush(QColor(C['dot']))
            for x in range(int(c.x())%19,self.width(),19):
                for y in range(int(c.y())%19,self.height(),19):
                    if (x-c.x())**2+(y-c.y())**2>r*r:p.drawEllipse(QPointF(x,y),.95,.95)
        keys=model.wheel_keys(self.cfg,self.i)
        n=len(keys);arc=360/n
        scale=r/209
        accent=model.accent(self.cfg,self.i)
        colors=model.style(self.cfg,self.i).get('colors',{})
        p.setPen(Qt.NoPen)
        shadow=QRadialGradient(c+QPointF(0,r*.038),r*1.09)
        shadow.setColorAt(.81,QColor('#10151b'));shadow.setColorAt(1,QColor(0,0,0,0))
        p.setBrush(shadow);p.drawEllipse(c,r*1.1,r*1.1)
        grad=QLinearGradient(c.x(),c.y()-r,c.x(),c.y()+r)
        grad.setColorAt(0,QColor('#323e51'));grad.setColorAt(.6,QColor('#171e2c'));grad.setColorAt(1,QColor('#111824'))
        p.setPen(QPen(QColor('#475469'),1));p.setBrush(grad);p.drawEllipse(c,r,r)
        for i,k in enumerate(keys):
            a=i*arc
            chosen=k==self.key;hover=k==self.hover
            tone=colors.get(k,accent)
            if chosen or hover:
                path=QPainterPath()
                path.arcMoveTo(rect_at(c,.93*r),90-a+arc*.48)
                path.arcTo(rect_at(c,.93*r),90-a+arc*.48,-arc*.96)
                path.arcTo(rect_at(c,r*.435),90-a-arc*.46,arc*.92);path.closeSubpath()
                p.setBrush(tint_alpha(tone,.21 if chosen else .105));p.setPen(Qt.NoPen)
                p.drawPath(path)
                p.setPen(QPen(QColor(tone),2.2 if chosen else 1.2,Qt.SolidLine,Qt.RoundCap))
                p.drawArc(rect_at(c,.93*r),round((90-a+arc*.47)*16),round(-arc*.94*16))
            p.setPen(QPen(QColor('#434d60'),.8))
            p.drawLine(point(c,a-arc/2,.46*r),point(c,a-arc/2,.90*r))
            for tick in range(-4,5):
                offset=a+arc*tick/10
                p.setPen(QPen(QColor(tone if chosen else '#95a0b3' if not tick else '#5e6a80'),1 if tick else 1.5))
                p.drawLine(point(c,offset,r*.977),point(c,offset,r*(.946 if not tick else .961)))
            txt,action=model.slot(self.cfg,self.i,k)
            mid=point(c,a,r*(.695 if n<=8 else .715))
            tint=tone if chosen or hover or k in colors else '#c7d6ef' if action else '#7a8a9f'
            draw_icon(p,symbol(self.cfg,self.i,k),mid.x(),mid.y()-scale*12,tint,clamp(round(22*scale),13,28))
            width=r*(.475 if n<=8 else .365 if n==10 else .324)
            label_sz=clamp(round((14 if n<=8 else 12)*scale),10,17)
            if self.cfg.get('keyboard_enabled') and k.isdecimal() and r>180 and n<=8:
                spot=mid+QPointF(22*scale,-12*scale)
                p.setPen(Qt.NoPen);p.setBrush(tint_alpha(tint,.14))
                p.drawRoundedRect(rect_at(spot,8*scale),4,4)
                fit_text(p,k,rect_at(spot,8*scale),tint,clamp(round(10*scale),9,12),True)
            fit_text(p,tr(txt),QRectF(mid.x()-width/2,mid.y()+2*scale,width,25*scale),
                     tone if chosen else '#f1f4fa' if action else '#8292a4',label_sz,bool(chosen))
        p.setPen(QPen(QColor('#3c475c'),1));p.setBrush(QColor('#101520'));p.drawEllipse(c,r*.44,r*.44)
        inner=QRadialGradient(c,r*.41);inner.setColorAt(0,QColor('#151b26'));inner.setColorAt(.8,QColor('#1d2635'));inner.setColorAt(1,QColor('#273346'))
        p.setBrush(inner);p.setPen(QPen(QColor(accent if self.key=='5' or self.hover=='5' else '#47536a'),1.2))
        p.drawEllipse(c,r*.406,r*.406)
        if self.key in keys:
            a=keys.index(self.key)*arc
            p.setPen(QPen(QColor(colors.get(self.key,accent)),2.4,Qt.SolidLine,Qt.RoundCap))
            p.drawArc(rect_at(c,.426*r),round((90-a+arc*.34)*16),round(-arc*.68*16))
        name,code=model.slot(self.cfg,self.i,'5')
        def center(y,h,txt,sz,tint,bold=False):
            fit_text(p,tr(txt),QRectF(c.x()-r*.35,c.y()+y*scale,r*.70,h*scale),tint,
                     clamp(round(sz*scale),10,24),bold)
        center(-49,23,model.title(self.cfg,self.i),13,'#a8bbce',True)
        center(-21,32,name,18,colors.get('5',accent),True)
        center(13,22,cat.describe(self.cfg,code) if code else tr('中心动作'),12,'#cfd9e8')
        if scale>.72:
            p.setPen(Qt.NoPen);p.setBrush(tint_alpha(accent,.15))
            p.drawRoundedRect(QRectF(c.x()-29*scale,c.y()+39*scale,58*scale,4*scale),2,2)
