"""Passive parameter display. Never sends keys or sets endpoint volume."""
import ctypes as C
from studio_words import tr
import math,time
from PIL import Image,ImageDraw
from pad_wheel import font,S,blend
import pad_layered as layer

def gauge(title,value,lo,hi,caption,accent='#87ebda',muted=False,hint='OrbitPad'):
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
    for y,txt,sz,color in [(64,title,13,'#c7d2e7'),(94,caption,29,'white'),(131,tr('静音') if muted else hint,11,accent)]:
        d.text((93*S,y*S),txt,font=font(sz,True),anchor='mm',fill=color)
    return im.resize((size,size),Image.Resampling.LANCZOS)

def direction_gauge(title,step=0,caption=''):
    # No numeric scale for commands without feedback from the target app.
    im=Image.new('RGBA',(186*S,186*S))
    d=ImageDraw.Draw(im)
    def box(r):return tuple(n*S for n in (93-r,93-r,93+r,93+r))
    accent='#87ebda' if step<=0 else '#aebfff'
    d.ellipse(box(91),fill='#111725f5',outline='#667289',width=S)
    d.ellipse(box(83),outline='#303c50',width=2*S)
    for sign,start in [(-1,235),(1,55)]:
        tone=accent if step==sign or not step else '#37485c'
        d.arc(box(83),start,start+70,fill=tone,width=3*S)
        p=[(x*S,(93+y*sign)*S) for x,y in ((85,54),(93,61),(101,54))]
        d.line(p,fill=tone,width=2*S,joint='curve')
    for y,txt,size,ink in [(61,title,14,'#c7d2e7'),(92,caption or tr('滚动调节'),22,accent),
                            (124,tr('Esc 退出'),11,'#becade')]:
        while size>10 and font(size,True).getlength(txt)>134*S:size-=1
        while len(txt)>1 and font(size,True).getlength(txt)>134*S:txt=txt[:-2]+'…'
        d.text((93*S,y*S),txt,font=font(size,True),anchor='mm',fill=ink)
    return im.resize((186,186),Image.Resampling.LANCZOS)

class Meter:
    def __init__(self,root):
        self.root=root
        self.hwnd=None
        self.running=False
        self.until=0
        self.last=None
    def show(self,im,point=None,*,near=False,centered=False):
        u=layer.u
        if not self.hwnd:
            create=layer.api(u,'CreateWindowExW',layer.H,C.c_ulong,C.c_wchar_p,C.c_wchar_p,C.c_ulong,
                             C.c_int,C.c_int,C.c_int,C.c_int,layer.H,layer.H,layer.H,layer.H)
            # WS_EX_NOACTIVATE | LAYERED | TOOLWINDOW | TRANSPARENT | TOPMOST
            self.hwnd=create(0x080800a8,'STATIC','KINE Meter',0x80000000,0,0,1,1,None,None,None,None)
            if not self.hwnd:raise C.WinError()
        if point is None:
            bounds=layer.W.RECT()
            u.SystemParametersInfoW(48,0,C.byref(bounds),0)
            right,bottom=bounds.right,bounds.bottom
        else:
            from pad_win import work_area
            left,top,right,bottom=work_area(*point)
        x,y=right-im.width-26,bottom-im.height-26
        if (near or centered) and point is not None:
            x=max(left,min(point[0]-im.width//2,right-im.width))
            if centered:
                y=max(top,min(point[1]-im.height//2,bottom-im.height))
            else:
                y=point[1]+24
                if y+im.height>bottom:y=max(top,point[1]-im.height-24)
        h=layer.H(self.hwnd)
        u.SetWindowPos(h,layer.H(-1),x,y,im.width,im.height,0x10)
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


class PinHint(Meter):
    """Independent of the volume timer and Windows notification settings."""
    timer=None

    def flash(self,pinned,anchor=None):
        self.hide()
        text=tr('窗口已置顶' if pinned else '窗口未置顶')
        face=font(15,True)
        width=math.ceil(face.getlength(text)/S)+56
        im=Image.new('RGBA',(width*S,44*S))
        d=ImageDraw.Draw(im)
        d.rounded_rectangle((S,S,(width-1)*S,43*S),radius=14*S,fill='#111725f5',outline='#667289',width=S)
        d.ellipse((16*S,18*S,24*S,26*S),fill='#87ebda' if pinned else '#bbc4d6')
        d.text((34*S,22*S),text,font=face,anchor='lm',fill='white')
        point=self.root.winfo_pointerxy() if anchor is None else anchor
        self.show(im.resize((width,44),Image.Resampling.LANCZOS),point,near=anchor is None,centered=anchor is not None)
        self.timer=self.root.after(2000,self.hide)

    def hide(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer=None
        super().hide()
