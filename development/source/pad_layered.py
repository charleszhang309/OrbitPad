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
