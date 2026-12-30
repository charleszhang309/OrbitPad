"""Passive parameter display. Never sends keys or sets endpoint volume."""
import ctypes as C
from studio_words import tr
import math,time
from PIL import Image,ImageDraw
from pad_wheel import font,S,blend
import pad_layered as layer

def gauge(title,value,lo,hi,caption,accent='#87ebda',muted=False):
    size=186
    im=Image.new('RGBA',(size*S,size*S))
    d=ImageDraw.Draw(im)
    f=max(0,min(1,(value-lo)/(hi-lo)))
    if muted:accent='#fcb599'
    def box(r):return tuple(n*S for n in (93-r,93-r,93+r,93+r))
    def pt(a,r):
        a=math.radians(a)
        return tuple(round(S*(93+r*v)) for v in (math.cos(a),math.sin(a)))
    d.ellipse(box(91),fill='#111725f5',outline='#667289',width=S)
    d.arc(box(90),206,302,fill='#aabbd6',width=S)
    for i in range(51):
        a=130+5.2*i
        d.line([pt(a,71 if i%5==0 else 75),pt(a,81)],fill=accent if i<=50*f else '#556079',width=2*S if i%5==0 else S)
    d.arc(box(66),130,390,fill='#333e50',width=3*S)
    if f:d.arc(box(66),130,130+260*f,fill=accent,width=3*S)
    x,y=pt(130+260*f,65)
    d.ellipse((x-4*S,y-4*S,x+4*S,y+4*S),fill=accent)
    for y,txt,sz,color in [(64,title,13,'#c7d2e7'),(94,caption,29,'white'),(131,tr('静音') if muted else 'OrbitPad',11,accent)]:
        d.text((93*S,y*S),txt,font=font(sz,True),anchor='mm',fill=color)
    return im.resize((size,size),Image.Resampling.LANCZOS)

class Meter:
    def __init__(self,root):
        self.root=root
        self.hwnd=None
        self.running=False
        self.until=0
        self.last=None
    def show(self,im):
        u=layer.u
        if not self.hwnd:
            create=layer.api(u,'CreateWindowExW',layer.H,C.c_ulong,C.c_wchar_p,C.c_wchar_p,C.c_ulong,
                             C.c_int,C.c_int,C.c_int,C.c_int,layer.H,layer.H,layer.H,layer.H)
            # WS_EX_NOACTIVATE | LAYERED | TOOLWINDOW | TRANSPARENT | TOPMOST
            self.hwnd=create(0x080800a8,'STATIC','KINE Meter',0x80000000,0,0,1,1,None,None,None,None)
            if not self.hwnd:raise C.WinError()
        bounds=layer.W.RECT()
        u.SystemParametersInfoW(48,0,C.byref(bounds),0)
        h=layer.H(self.hwnd)
        u.SetWindowPos(h,layer.H(-1),bounds.right-im.width-26,bounds.bottom-im.height-26,im.width,im.height,0x10)
        layer.present(self.hwnd,im,100)
        u.ShowWindow(h,4)
    def volume(self):
        self.until=time.monotonic()+1.35
        if not self.running:
            self.running=True
            self.root.after(32,self.update)
    def update(self):
        if time.monotonic()>=self.until:
            self.running=False
            self.hide()
            return
        try:
            if self.last is None:
                from pycaw.pycaw import AudioUtilities
                self.endpoint=AudioUtilities.GetSpeakers().EndpointVolume
            v=round(100*self.endpoint.GetMasterVolumeLevelScalar())
            mute=bool(self.endpoint.GetMute())
            if (v,mute)!=self.last:
                self.show(gauge(tr('系统音量'),v,0,100,str(v)+'%',muted=mute))
                self.last=(v,mute)
            self.root.after(55,self.update)
        except Exception as exc:
            self.running=False
            self.hide()
            import pad_win
            pad_win.diag(('meter',str(exc)))
    def hide(self):
        self.until=0
        self.last=None
        self.endpoint=None
        if self.hwnd:layer.u.ShowWindow(layer.H(self.hwnd),0)
    def close(self):
        self.hide()
        if self.hwnd:layer.u.DestroyWindow(layer.H(self.hwnd))
        self.hwnd=None
