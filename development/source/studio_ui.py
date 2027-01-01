"""Shared native controls for the OrbitPad control center."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import json
import os
from PySide6.QtCore import (Qt, QPoint, QPointF, QRect, QRectF, QSize, QTimer, Signal,
    QEvent, QPropertyAnimation, QEasingCurve, QUrl, QFileInfo, QMimeData, QStandardPaths)
from PySide6.QtGui import (QColor, QPainter, QPen, QBrush, QIcon, QPixmap, QFont, QFontMetrics,
    QKeySequence, QPainterPath, QDrag, QShortcut, QDesktopServices, QCursor, QLinearGradient,
    QRadialGradient, QPalette, QPolygonF, QGuiApplication)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QHBoxLayout, QVBoxLayout, QGridLayout, QLineEdit, QSpinBox, QCheckBox, QComboBox, QDialog,
    QScrollArea, QGraphicsOpacityEffect, QListWidget, QListWidgetItem, QMenu, QPlainTextEdit,
    QFileDialog, QColorDialog, QMessageBox, QInputDialog, QToolButton, QAbstractItemView,
    QSizePolicy, QStackedWidget, QFileIconProvider, QSlider, QButtonGroup, QToolTip, QStyle,
    QLayout, QTabBar, QSplitter, QFormLayout)
import pad_profiles as pf
from studio_words import tr

FONT='Microsoft YaHei UI' if (Path(os.environ.get('WINDIR',r'C:\Windows'))/'Fonts'/'msyh.ttc').is_file() else 'Segoe UI'
DARK=dict(bg='#16181d',side='#111318',panel='#1e2128',raised='#262a33',line='#313642',
          text='#f0f3f8',muted='#a4adbd',dim='#838ea2',accent='#84dfce',accent_bg='#203c3c',
          hover='#2c323c',danger='#ff9695',blue='#94bbff',ink='#102923',canvas='#191c22',
          field='#181b21',dot='#303541',selected='#314645',shadow='#101216')
LIGHT=dict(bg='#f2f4f8',side='#f9fafc',panel='#ffffff',raised='#f2f4f8',line='#dce1e9',
           text='#202932',muted='#58667a',dim='#68778c',accent='#117669',accent_bg='#d6f3ed',
           hover='#e9eef4',danger='#b33544',blue='#315fba',ink='#ffffff',canvas='#f9fbfd',
           field='#f1f4f8',dot='#dce4ed',selected='#cde9e3',shadow='#d6dfe8')
C=DARK.copy()
SVG=json.loads(Path(__file__).with_name('lucide.json').read_text('utf8'))
ALIASES={'apps':'layout-grid','left':'arrow-left','right':'arrow-right','down':'arrow-down',
    'up':'arrow-up','edit':'pencil','undo':'undo-2','redo':'redo-2','cut':'scissors',
    'capture':'scan','list':'list','volume':'volume-2','mute':'volume-x','select':'square-dashed',
    'panel':'panel-left','window':'app-window','windows':'layout-grid','prev':'skip-back',
    'next':'skip-forward','message':'message-square','swap':'arrow-left-right','bolt':'zap',
    'launch':'rocket','grid':'grid-2x2','zoom':'zoom-in','paste':'clipboard-paste',
    'spark':'sparkles','desktop':'monitor','refresh':'refresh-cw','sliders':'sliders-horizontal',
    'trash':'trash-2','palette2':'palette','record':'circle-dot'}

def color(name):
    return C.get(name,name)

@lru_cache(800)
def _icon(name,tint,size):
    px=QPixmap(size*3,size*3)
    px.fill(Qt.transparent)
    path=SVG.get(ALIASES.get(name,name),SVG['circle'])
    svg=QSvgRenderer(path.replace('currentColor',tint).replace('stroke-width="2"','stroke-width="1.75"').encode())
    painter=QPainter(px)
    painter.setRenderHint(QPainter.Antialiasing)
    svg.render(painter)
    painter.end()
    px.setDevicePixelRatio(3)
    return QIcon(px)

def icon(name,tint='muted',size=20):
    if isinstance(name,QIcon):return name
    return _icon(name,color(tint),size)

def draw_icon(painter,name,x,y,tint='text',size=20):
    ic=icon(name,tint,size)
    ic.paint(painter,QRect(round(x-size/2),round(y-size/2),size,size))

def font(size=14,bold=False):
    ft=QFont(FONT);ft.setPixelSize(size)
    if bold:ft.setWeight(QFont.DemiBold)
    return ft

def fit_text(p,text,rect,tint='text',size=14,bold=False,align=Qt.AlignCenter):
    p.setPen(QColor(color(tint)))
    ft=font(size,bold)
    metrics=QFontMetrics(ft)
    p.setFont(ft)
    p.drawText(rect,align,metrics.elidedText(str(text),Qt.ElideRight,int(rect.width())-1))

def set_theme(app,mode):
    light=mode=='light' or (mode=='system' and app.styleHints().colorScheme()==Qt.ColorScheme.Light)
    C.update(LIGHT if light else DARK)
    app.setFont(font())
    pal=app.palette()
    for role,key in [(QPalette.Window,'bg'),(QPalette.Base,'field'),(QPalette.Text,'text'),
                     (QPalette.WindowText,'text'),(QPalette.ButtonText,'text'),(QPalette.Button,'panel'),
                     (QPalette.Highlight,'accent_bg'),(QPalette.HighlightedText,'accent'),
                     (QPalette.PlaceholderText,'dim'),(QPalette.ToolTipBase,'panel'),(QPalette.ToolTipText,'text')]:
        pal.setColor(role,QColor(C[key]))
    app.setPalette(pal)
    app.setStyleSheet("""
QWidget {color:%text; font:14px "Microsoft YaHei UI"; outline:none;}
QMainWindow, QDialog, QWidget#page {background:%bg;}
QWidget#side {background:%side; border-right:1px solid %line;}
QWidget#card, QFrame#card {background:%panel; border:1px solid %line; border-radius:14px;}
QWidget#well {background:%field; border-radius:10px;}
QWidget#popup {background:%panel; border:1px solid %line; border-radius:12px;}
QWidget#separator {background:%line; border:none;}
QLabel {background:transparent; border:none;}
QPushButton { background:%raised; color:%text; border:1px solid %line; border-radius:8px; padding:0 12px;}
QPushButton:hover{background:%hover;border-color:%dim;}
QPushButton:pressed{background:%accent_bg;}
QPushButton:disabled {color:%dim; background:transparent; border-color:%line;}
QPushButton[kind="primary"] {background:%accent;color:%ink; border-color:%accent; font-weight:600;}
QPushButton[kind="primary"]:hover {background:%blue; border-color:%blue;}
QPushButton[kind="primary"]:disabled {background:%raised; border-color:%line; color:%dim;}
QPushButton[kind="ghost"], QPushButton[kind="nav"], QPushButton[kind="flat"] {border:1px solid transparent; background:transparent;color:%muted;}
QPushButton[kind="nav"] {text-align:left;padding-left:12px;padding-right:4px;font-size:14px;}
QPushButton[kind="flat"] {text-align:left;color:%text;}
QPushButton[kind="ghost"]:hover,QPushButton[kind="nav"]:hover,QPushButton[kind="flat"]:hover {background:%raised; color:%text;}
QPushButton[kind="active"], QPushButton[kind="nav"]:checked {background:%accent_bg;color:%accent;border:1px solid transparent;font-weight:600;}
QPushButton[kind="ghost"]:disabled {color:%dim;background:transparent;}
QPushButton[kind="danger"] {color:%danger; border:1px solid %line;}
QPushButton[kind="small"] {background:%raised; border:1px solid %line; color:%muted; font-size:12px; padding:0 8px;}
QPushButton[kind="field"] {text-align:left;background:%field;border-color:%line;}
QPushButton[kind="field"]:hover {border-color:%accent;}
QPushButton:focus, QLineEdit:focus, QComboBox:focus,QSpinBox:focus,QPlainTextEdit:focus {border:1px solid %accent;}
QLineEdit,QSpinBox,QComboBox,QPlainTextEdit {background:%field;border:1px solid %line; border-radius:8px;padding:6px 10px;selection-color:%text;selection-background-color:%selected;}
QLineEdit:disabled,QComboBox:disabled{color:%dim;}
QComboBox{padding:6px 25px 6px 10px;}
QComboBox::drop-down {border:none; width:25px;}
QSpinBox {padding-right:3px;}
QAbstractItemView {background:%panel;color:%text; padding:4px; border:1px solid %line; border-radius:9px; outline:none;}
QAbstractItemView::item{min-height:29px;border-radius:6px; padding:4px 9px;}
QAbstractItemView::item:hover {background:%raised;}
QAbstractItemView::item:selected {background:%accent_bg;color:%accent;}
QMenu {background:transparent;border:none;}
QMenu::item {padding:9px 17px 9px 42px;}
QMenu::separator{height:11px;}
QToolTip {padding:7px 10px;border:1px solid %line;background:%panel;color:%text;}
QScrollArea {background:transparent;border:none;}
QScrollArea > QWidget > QWidget {background:transparent;}
QScrollBar:vertical {background:transparent; width:9px;margin:3px 0;}
QScrollBar::handle:vertical {background:%line;min-height:35px;border-radius:4px;}
QScrollBar::handle:vertical:hover {background:%dim;}
QScrollBar:horizontal {background:transparent; height:8px;}
QScrollBar::handle:horizontal {background:%line;min-width:36px;border-radius:4px;}
QScrollBar::add-line,QScrollBar::sub-line{height:0;width:0;}
QScrollBar::add-page,QScrollBar::sub-page{background:transparent;}
QSplitter::handle {background:transparent;}
QSlider::groove:horizontal {background:%line;height:5px;border-radius:2px;}
QSlider::sub-page:horizontal {background:%accent;border-radius:2px;}
QSlider::handle:horizontal{background:%accent;border:1px solid %accent;width:13px;margin:-5px 0;border-radius:7px;}
""".replace('Microsoft YaHei UI',FONT).replace('%accent_bg',C['accent_bg']).replace('%selected',C['selected']).replace('%text',C['text'])
       .replace('%side',C['side']).replace('%muted',C['muted']).replace('%dim',C['dim'])
       .replace('%field',C['field']).replace('%raised',C['raised']).replace('%danger',C['danger'])
       .replace('%hover',C['hover']).replace('%accent',C['accent']).replace('%blue',C['blue'])
       .replace('%ink',C['ink']).replace('%line',C['line']).replace('%panel',C['panel']).replace('%bg',C['bg']))

def box(horizontal=False,margin=0,gap=10,kind=''):
    w=QWidget()
    if kind:w.setObjectName(kind)
    layout=(QHBoxLayout if horizontal else QVBoxLayout)(w)
    layout.setContentsMargins(*((margin,)*4 if isinstance(margin,int) else margin))
    layout.setSpacing(gap)
    return w
def row(margin=0,gap=8,kind=''):return box(True,margin,gap,kind)
def col(margin=0,gap=10,kind=''):return box(False,margin,gap,kind)
def card(margin=18,gap=12):return col(margin,gap,'card')
def add(w,*items):
    for item in items:
        if item is None:continue
        if isinstance(item,int):w.layout().addStretch(item)
        elif isinstance(item,tuple):w.layout().addWidget(*item)
        else:w.layout().addWidget(item)
    return w
def line(horizontal=True):
    w=QWidget();w.setObjectName('separator')
    (w.setFixedHeight if horizontal else w.setFixedWidth)(1)
    return w
def lab(text,size=14,tint='text',bold=False,wrap=False,translate=True):
    obj=QLabel(tr(text) if translate else text)
    obj.setTextFormat(Qt.PlainText)
    obj.setWordWrap(wrap)
    obj.setStyleSheet(f'color:{color(tint)};font-size:{size}px;font-weight:{600 if bold else 400};')
    if wrap:obj.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Preferred)
    return obj
def muted(text):return lab(text,12,'muted',wrap=True)
def title(text):return lab(text,16,'text',True)
def chip(text,tint='accent',bg='accent_bg'):
    o=lab(text,12,tint,True)
    o.setStyleSheet(o.styleSheet()+f'background:{color(bg)};border-radius:6px;padding:4px 8px;')
    return o
def btn(text='',action=None,symbol=None,kind='',tip='',height=36,width=0):
    button=QPushButton(tr(text).replace('&','&&'))
    button.setAutoDefault(False)
    button.setProperty('kind',kind)
    button.setCursor(Qt.PointingHandCursor)
    if symbol:
        button.setIcon(icon(symbol,'ink' if kind=='primary' else 'accent' if kind=='active' else 'text' if kind not in ('nav','ghost') else 'muted'))
        button.setIconSize(QSize(17,17))
    if not text:
        width=width or height
        button.setStyleSheet('padding:0;')
    if tip:button.setToolTip(tr(tip))
    if height:button.setFixedHeight(height)
    if width:button.setFixedWidth(width)
    if action:button.clicked.connect(lambda checked=False:action())
    return button

def scroll(body):
    a=QScrollArea()
    a.setWidgetResizable(True);a.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    a.setWidget(body);a.setFrameShape(QFrame.NoFrame)
    a.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Expanding)
    return a
def field(value='',placeholder='',callback=None):
    f=QLineEdit(str(value))
    f.setPlaceholderText(tr(placeholder));f.setMinimumHeight(37)
    f.setClearButtonEnabled(True)
    if callback:f.textEdited.connect(callback)
    return f
def find_field(placeholder='搜索',callback=None):
    f=field('',placeholder,callback)
    f.addAction(icon('search'),QLineEdit.LeadingPosition)
    return f
def section(name,hint=None):
    w=col(gap=4)
    return add(w,lab(name,14,'text',True),muted(hint) if hint else None)
def setting(name,control,hint=''):
    return add(row(gap=14),(section(name,hint),1),control)
def menu_origin(anchor,size,bounds,point=None):
    """Use logical coordinates throughout, including monitors left of the primary."""
    if point is not None:
        x,y=point.x(),point.y()
        if x+size.width()>bounds.right()+1:x=point.x()-size.width()
        if y+size.height()>bounds.bottom()+1:y=point.y()-size.height()
    else:
        x=anchor.right()+1-size.width()
        y=anchor.bottom()+1+6
        above=anchor.top()-6-size.height()
        if y+size.height()>bounds.bottom()+1 and above>=bounds.top():y=above
    return QPoint(max(bounds.left(),min(x,bounds.right()+1-size.width())),
                  max(bounds.top(),min(y,bounds.bottom()+1-size.height())))

class ActionMenu(QMenu):
    """Keep native navigation, focus and hit testing with consistent icon gutters."""
    def __init__(self,parent,items):
        super().__init__(parent)
        # QMenu has an alpha buffer but Windows composites its corners as
        # black without a frameless native popup. Keep Qt.Popup semantics.
        self.setWindowFlag(Qt.FramelessWindowHint,True)
        self.setWindowFlag(Qt.NoDropShadowWindowHint,True)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setContentsMargins(6,6,6,6)
        self.setMinimumWidth(184)
        self.entries={}
        for item in items:
            if item is None:
                self.addSeparator()
                continue
            name,fn,*rest=item
            label=tr(name)
            a=self.addAction(label.replace('&','&&'))
            a.setEnabled(bool(fn))
            self.entries[a]=(label,rest[0] if rest else None,fn)
        self.ensurePolished()
    def origin(self,pos=None):
        parent=self.parentWidget()
        rect=QRect(parent.mapToGlobal(QPoint()),parent.size())
        screen=QGuiApplication.screenAt(pos if pos is not None else rect.center()) or parent.screen()
        bounds=screen.availableGeometry().adjusted(5,5,-5,-5)
        return menu_origin(rect,self.sizeHint().expandedTo(self.minimumSize()),bounds,pos)
    def paintEvent(self,ev):
        p=QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setBrush(QColor(C['panel']))
        p.setPen(QPen(QColor(C['line']),1))
        p.drawRoundedRect(QRectF(self.rect()).adjusted(.5,.5,-.5,-.5),10,10)
        for a in self.actions():
            r=self.actionGeometry(a)
            if a.isSeparator():
                p.setPen(QColor(C['line']))
                p.drawLine(16,r.center().y(),self.width()-17,r.center().y())
                continue
            name,symbol,_=self.entries[a]
            active=a==self.activeAction() and a.isEnabled()
            if active:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(C['accent_bg']))
                p.drawRoundedRect(QRectF(r).adjusted(0,1,0,-1),6,6)
            tint='dim' if not a.isEnabled() else 'accent' if active else 'text'
            if symbol:
                draw_icon(p,symbol,26,r.y()+r.height()/2,'muted' if tint=='text' else tint,17)
            fit_text(p,name,QRect(46,r.y(),self.width()-62,r.height()),tint,14,
                     align=Qt.AlignVCenter|Qt.AlignLeft)
        p.end()

def menu_at(parent,items,pos=None):
    menu=ActionMenu(parent,items)
    action=menu.exec(menu.origin(pos))
    callback=menu.entries[action][2] if action in menu.entries else None
    menu.deleteLater()
    if callback:callback()

class Switch(QCheckBox):
    def __init__(self,value,callback=None):
        super().__init__()
        self.setFixedSize(42,24)
        self.setChecked(bool(value));self.setCursor(Qt.PointingHandCursor)
        if callback:self.toggled.connect(callback)
    def hitButton(self,p):return self.rect().contains(p)
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        if not self.isEnabled():p.setOpacity(.4)
        on=self.isChecked()
        p.setPen(Qt.NoPen);p.setBrush(QColor(C['accent'] if on else C['dim']))
        p.drawRoundedRect(QRectF(1,1,40,22),11,11)
        p.setBrush(QColor(C['ink'] if on else C['panel']))
        p.drawEllipse(QPointF(30 if on else 12,12),8,8)
        if self.hasFocus():
            p.setBrush(Qt.NoBrush);p.setPen(QColor(C['blue']));p.drawRoundedRect(QRectF(.5,.5,41,23),12,12)
        p.end()

class Combo(QComboBox):
    def __init__(self,choices,selected=None,callback=None,width=None):
        super().__init__()
        self.setMinimumHeight(37)
        # The list paints rounded corners inside a larger, otherwise opaque
        # native popup. Windows needs alpha enabled before the first show.
        popup=self.view().window()
        popup.setWindowFlag(Qt.FramelessWindowHint,True)
        popup.setWindowFlag(Qt.NoDropShadowWindowHint,True)
        popup.setAttribute(Qt.WA_TranslucentBackground)
        # The native container has a separate frame behind the rounded list.
        popup.setObjectName("comboPopup")
        popup.setStyleSheet("#comboPopup {background:transparent; border:0;}")
        self.setMaxVisibleItems(12)
        self.setSizeAdjustPolicy(self.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(3)
        if width:self.setFixedWidth(width)
        for pair in choices:
            value,name=pair if isinstance(pair,tuple) else (pair,str(pair))
            self.addItem(tr(name),value)
        if self.findData(selected)>=0:self.setCurrentIndex(self.findData(selected))
        self.setCursor(Qt.PointingHandCursor)
        if callback:self.activated.connect(lambda _:callback(self.currentData()))
    def paintEvent(self,event):
        super().paintEvent(event)
        p=QPainter(self)
        p.fillRect(self.width()-25,5,19,self.height()-10,QColor(C['field']))
        draw_icon(p,'chevron-down',self.width()-16,self.height()/2,'muted',15)
        p.end()
    def wheelEvent(self,event):
        if self.view().isVisible():super().wheelEvent(event)
        else:event.ignore()

class IconBox(QWidget):
    def __init__(self,symbol,size=36,tint='accent',bg='accent_bg',glyph=None):
        super().__init__()
        self.setFixedSize(size,size);self.symbol=symbol;self.tint=tint;self.bg=bg;self.glyph=glyph
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        if self.bg:
            p.setBrush(QColor(color(self.bg)));p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(self.rect()),self.width()/4,self.width()/4)
        draw_icon(p,self.symbol,self.width()/2,self.height()/2,self.tint,self.glyph or round(self.width()*.55))
        p.end()

class Choice(QPushButton):
    """Elided value, leading icon, chevron. Opens a searchable list."""
    def __init__(self,name,symbol,action,height=41):
        super().__init__()
        self.title=name;self.symbol=symbol
        self.setProperty('kind','field')
        self.setSizePolicy(QSizePolicy.Expanding,QSizePolicy.Fixed)
        self.setFixedHeight(height);self.setMinimumWidth(98)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(name)
        self.setAccessibleName(name)
        self.clicked.connect(lambda:action(self))
    def paintEvent(self,ev):
        super().paintEvent(ev)
        p=QPainter(self)
        draw_icon(p,self.symbol,22,self.height()/2,'accent',20)
        fit_text(p,self.title,QRect(41,0,self.width()-72,self.height()),align=Qt.AlignVCenter|Qt.AlignLeft)
        draw_icon(p,'chevron-down',self.width()-18,self.height()/2,'muted',16)
        p.end()

class Popup(QDialog):
    def __init__(self,parent,entries,callback,selected=None,placeholder='搜索',extras=(),width=330):
        super().__init__(parent,Qt.Popup|Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedWidth(max(parent.width(),width))
        l=QVBoxLayout(self);l.setContentsMargins(0,0,0,0)
        w=col(10,6,'popup');l.addWidget(w)
        self.entries=entries;self.callback=callback;self.picked=selected
        self.find=find_field(placeholder,self.filter)
        self.list=QListWidget()
        self.list.setStyleSheet('QListWidget{border:0;padding:0;}')
        self.list.setIconSize(QSize(20,20))
        self.list.setCursor(Qt.PointingHandCursor)
        self.list.setAlternatingRowColors(False)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        add(w,self.find,(self.list,1))
        if extras:
            add(w,line())
            for name,symbol,fn in extras:
                add(w,btn(name,lambda f=fn:self.extra(f),symbol,'flat'))
        self.list.itemClicked.connect(self.take)
        self.list.itemActivated.connect(self.take)
        self.find.returnPressed.connect(lambda:self.take(self.list.currentItem() or self.list.item(0)))
        self.find.installEventFilter(self)
        self.filter('')
        self.setFixedHeight(91+min(8,len(entries))*39+(42*len(extras)+4 if extras else 0))
        tl=parent.mapToGlobal(QPoint(0,parent.height()+5))
        bounds=parent.screen().availableGeometry()
        x=max(bounds.left()+4,min(tl.x(),bounds.right()-self.width()-4))
        y=min(tl.y(),bounds.bottom()-self.height()-4)
        self.move(x,max(y,bounds.top()+3))
        self.show();self.find.setFocus()
    def eventFilter(self,obj,e):
        if e.type()==QEvent.KeyPress and e.key() in (Qt.Key_Down,Qt.Key_Up):
            j=self.list.currentRow()+(1 if e.key()==Qt.Key_Down else -1)
            self.list.setCurrentRow(max(0,min(self.list.count()-1,j)))
            return True
        return super().eventFilter(obj,e)
    def filter(self,text):
        self.list.clear()
        seen=set()
        for i,entry in enumerate(self.entries):
            value,name,symbol,*tags=entry
            if text.strip().casefold() not in (' '.join([name,*tags])).casefold() or value in seen:continue
            seen.add(value)
            item=QListWidgetItem(icon(symbol,'muted'),name)
            item.setData(Qt.UserRole,i);item.setToolTip(name)
            self.list.addItem(item)
            if value==self.picked:self.list.setCurrentItem(item)
        if self.list.count() and self.list.currentRow()<0:self.list.setCurrentRow(0)
    def take(self,item):
        if item is None or not self.isVisible():return
        value=self.entries[item.data(Qt.UserRole)][0]
        self.close();self.callback(value)
    def extra(self,action):
        self.close();QTimer.singleShot(0,action)

ALIASES.update({'aperture':'camera','print':'printer','close':'x','code2':'code','copy_path':'link','terminal-2':'terminal'})

class KeyField(QLineEdit):
    """Capture through the focused control only. Never creates a global hook."""
    recorded=Signal(str)
    def __init__(self,value='',placeholder='点此录入快捷键',capture=False):
        super().__init__(value)
        self.setMinimumHeight(38)
        self.setPlaceholderText(tr(placeholder))
        self.setReadOnly(True)
        self.setCursor(Qt.PointingHandCursor)
        self.continuous=capture
        self.addAction(icon('keyboard'),QLineEdit.TrailingPosition)
    def keyPressEvent(self,e):
        k=e.key()
        if k==Qt.Key_Escape:
            self.clearFocus()
            return
        if e.isAutoRepeat() or k in (Qt.Key_Control,Qt.Key_Shift,Qt.Key_Alt,Qt.Key_Meta):return
        m=e.modifiers()
        if k in (Qt.Key_Backspace,Qt.Key_Delete) and not self.continuous:
            self.clear();self.recorded.emit('');return
        key={Qt.Key_PageUp:'PageUp',Qt.Key_PageDown:'PageDown',Qt.Key_Space:'Space',Qt.Key_Plus:'='}.get(
            k,QKeySequence(k).toString(QKeySequence.PortableText))
        mods=[label for bit,label in ((Qt.ControlModifier,'Ctrl'),(Qt.ShiftModifier,'Shift'),
            (Qt.AltModifier,'Alt'),(Qt.MetaModifier,'Win')) if m & bit]
        try:
            text=pf.sequence('+'.join(mods+[key]))[0]
        except (ValueError,IndexError) as err:
            QToolTip.showText(self.mapToGlobal(self.rect().bottomLeft()),str(err),self)
            return
        self.setText(text);self.recorded.emit(text)
    def event(self,e):
        if e.type()==QEvent.ShortcutOverride:
            e.accept();return True
        if e.type()==QEvent.KeyPress and e.key() in (Qt.Key_Tab,Qt.Key_Backtab):
            self.keyPressEvent(e);return True
        return super().event(e)

class Dot(QPushButton):
    def __init__(self,value,active,action,size=27):
        super().__init__()
        self.setStyleSheet('padding:0;border:none;min-height:0;min-width:0;')
        self.setFixedSize(size,size);self.setToolTip(value or tr('自动'))
        self.setCursor(Qt.PointingHandCursor)
        self.value=value;self.active=active
        self.clicked.connect(lambda:action(value))
    def paintEvent(self,event):
        p=QPainter(self);p.setRenderHint(QPainter.Antialiasing)
        r=QRectF(self.rect())
        if self.active or self.underMouse() or self.hasFocus():
            p.setPen(QPen(QColor(C['text'] if self.active else C['dim']),1.35));p.setBrush(Qt.NoBrush)
            p.drawEllipse(r.adjusted(1,1,-1,-1))
        if self.value:
            p.setBrush(QColor(self.value));p.setPen(Qt.NoPen)
            p.drawEllipse(r.adjusted(4,4,-4,-4))
        else:draw_icon(p,'palette',self.width()/2,self.height()/2,'muted',17)
        p.end()

def palette_row(parent,current,callback,custom=None):
    def pick():
        c=QColorDialog.getColor(QColor(current if current else C['accent']),parent,tr('选择颜色'))
        if c.isValid():callback(c.name())
    choices=('#84dfce','#79cfff','#9caaff','#d5a0f8','#ff8798','#ffbf78','#e6e975')
    w=add(row(gap=3),Dot('',not current,callback))
    for c in choices:add(w,Dot(c,c==current.lower(),callback))
    if current and current.lower() not in choices:add(w,Dot(current,True,callback))
    add(w,btn('',custom or pick,'pipette','ghost','自定义颜色',32),1)
    return w

class Form(QDialog):
    def __init__(self,parent,name,width=456):
        super().__init__(parent)
        self.setWindowTitle(tr(name))
        self.setWindowModality(Qt.WindowModal)
        self.setMinimumWidth(width)
        self.setMaximumHeight(round(self.screen().availableGeometry().height()*.9))
        self.body=col(gap=12)
        l=QVBoxLayout(self);l.setSpacing(16);l.setContentsMargins(22,20,22,20)
        l.addWidget(lab(name,19,'text',True))
        l.addWidget(self.body,1)
        self.error=lab('',13,'danger',wrap=True)
        self.error.hide();l.addWidget(self.error)
        self.ok=btn('确定',self.accept,'check','primary')
        self.ok.setDefault(True)
        self.footer=add(row(),1,btn('取消',self.reject,kind='ghost'),self.ok)
        l.addWidget(self.footer)
        self.validate=None
    def accept(self):
        try:
            if self.validate:self.validate()
        except (ValueError,TypeError,KeyError,IndexError,OSError) as e:
            self.error.setText(tr(str(e)));self.error.show();return
        super().accept()

def ask(parent,title,initial='',label='名称',limit=14):
    d=Form(parent,title)
    f=field(initial);f.setMaxLength(limit)
    f.selectAll()
    add(d.body,lab(label),f)
    f.setFocus()
    if d.exec():return f.text().strip()

def confirm(parent,title,message,action='确定'):
    d=Form(parent,title,430)
    add(d.body,lab(message,14,'muted',wrap=True))
    d.ok.setText(tr(action).replace('&','&&'))
    d.ok.setDefault(False);d.footer.layout().itemAt(1).widget().setDefault(True)
    return bool(d.exec())

def screen_point(widget):return widget.mapToGlobal(widget.rect().bottomLeft())

def clear(layout):
    while layout.count():
        item=layout.takeAt(0)
        if item.widget():
            item.widget().hide();item.widget().deleteLater()
        elif item.layout():clear(item.layout())

class Segment(QWidget):
    def __init__(self,items,current,select):
        super().__init__()
        self.setObjectName('well')
        l=QHBoxLayout(self);l.setContentsMargins(4,4,4,4);l.setSpacing(3)
        for entry in items:
            key,name,*sym=entry
            button=btn(name,lambda k=key:select(k),sym[0] if sym else None,
                       'active' if current==key else 'ghost',height=34)
            l.addWidget(button,1)

def clamp(f,low,high):return min(high,max(low,f))
