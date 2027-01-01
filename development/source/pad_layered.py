"""Per-pixel alpha for the Windows overlay. Tk owns focus and pointer events."""
import ctypes as C
from ctypes import wintypes as W

u=C.WinDLL('user32',use_last_error=True)
g=C.WinDLL('gdi32',use_last_error=True)
H=C.c_void_p
class Blend(C.Structure):
    _fields_=[('op',C.c_ubyte),('flags',C.c_ubyte),('opacity',C.c_ubyte),('format',C.c_ubyte)]
class Header(C.Structure):
    _fields_=[('size',W.DWORD),('width',W.LONG),('height',W.LONG),('planes',W.WORD),('bpp',W.WORD),('rest',W.DWORD*6)]
def api(lib,name,result,*args):
    fn=getattr(lib,name)
    fn.argtypes=args;fn.restype=result
    return fn
get_style=api(u,'GetWindowLongW',W.LONG,H,C.c_int)
set_style=api(u,'SetWindowLongW',W.LONG,H,C.c_int,W.LONG)
create_dc=api(g,'CreateCompatibleDC',H,H)
bitmap=api(g,'CreateDIBSection',H,H,H,W.UINT,C.POINTER(H),H,W.DWORD)
select=api(g,'SelectObject',H,H,H)
free=api(g,'DeleteObject',W.BOOL,H)
free_dc=api(g,'DeleteDC',W.BOOL,H)
update=api(u,'UpdateLayeredWindow',W.BOOL,H,H,H,H,H,H,W.DWORD,H,W.DWORD)

def present(hwnd,im,opacity):
    style=get_style(hwnd,-20)
    if not style&0x80000:set_style(hwnd,-20,style|0x80000)
    width,height=im.size
    head=Header(C.sizeof(Header),width,-height,1,32)
    bits=H()
    dc=create_dc(None)
    if not dc:raise C.WinError(C.get_last_error())
    dib=old=None
    try:
        dib=bitmap(dc,C.byref(head),0,C.byref(bits),None,0)
        if not dib or not bits:raise C.WinError(C.get_last_error())
        old=select(dc,dib)
        if not old:raise C.WinError(C.get_last_error())
        data=im.convert('RGBA').convert('RGBa').tobytes('raw','BGRa')
        C.memmove(bits,data,len(data))
        size=W.SIZE(width,height);src=W.POINT(0,0)
        blend=Blend(0,0,round(opacity*2.55),1)
        if not update(hwnd,None,None,C.byref(size),dc,C.byref(src),0,C.byref(blend),2):
            raise C.WinError(C.get_last_error())
    finally:
        if old:select(dc,old)
        if dib:free(dib)
        free_dc(dc)


class ExitFade:
    """Passive, click-through copy. Never delay input or hold the foreground."""
    def __init__(self,root):
        self.root=root
        self.hwnd=None
        self.timer=None

    def stop(self):
        if self.timer is not None:
            self.root.after_cancel(self.timer)
            self.timer=None
        if self.hwnd:u.ShowWindow(H(self.hwnd),0)

    def close(self):
        self.stop()
        if self.hwnd:
            u.DestroyWindow(H(self.hwnd))
            self.hwnd=None

    def play(self,image,xy,opacity):
        import time
        self.stop()
        if not self.hwnd:
            create=api(u,'CreateWindowExW',H,C.c_ulong,C.c_wchar_p,C.c_wchar_p,C.c_ulong,
                       C.c_int,C.c_int,C.c_int,C.c_int,H,H,H,H)
            # NOACTIVATE | LAYERED | TOOLWINDOW | TRANSPARENT | TOPMOST
            self.hwnd=create(0x080800a8,'STATIC','OrbitPad',0x80000000,0,0,1,1,None,None,None,None)
            if not self.hwnd:return
        hwnd=H(self.hwnd)
        u.SetWindowPos(hwnd,H(-1),*xy,image.width,image.height,0x10)
        start=time.monotonic()
        def step():
            self.timer=None
            t=(time.monotonic()-start)/.085
            if t>=1:
                self.stop()
                return
            try:present(self.hwnd,image,opacity*(1-t)**2)
            except OSError:
                self.stop()
                return
            if t<.1:u.ShowWindow(hwnd,4)
            self.timer=self.root.after(14,step)
        step()
