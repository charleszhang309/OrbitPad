"""Windows keyboard routing. Only send to the window that invoked the wheel."""
import ctypes as C, ctypes.wintypes as W,hashlib,threading,queue,time
import inputs
from pad_profiles import chord,DIRECT
u=C.WinDLL('user32',use_last_error=True)
k=C.WinDLL('kernel32',use_last_error=True)
u.GetForegroundWindow.restype=W.HWND
u.GetAncestor.argtypes=[W.HWND,W.UINT]
u.GetAncestor.restype=W.HWND
u.GetWindowThreadProcessId.argtypes=[W.HWND,C.POINTER(W.DWORD)]
u.GetAsyncKeyState.restype=C.c_short
u.SetForegroundWindow.argtypes=[W.HWND]
u.IsWindow.argtypes=[W.HWND]
u.RegisterHotKey.argtypes=[W.HWND,C.c_int,W.UINT,W.UINT]
u.UnregisterHotKey.argtypes=[W.HWND,C.c_int]
k.OpenProcess.restype=W.HANDLE
k.CloseHandle.argtypes=[W.HANDLE]
k.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,C.POINTER(W.DWORD)]
PINS=set()  # Optional per-machine allowlist, never distributed with device paths.

def matches_pad(path):
    if PINS:return hashlib.sha256(path.lower().encode()).hexdigest()[:16] in PINS
    import re
    return bool(re.search(r'VID_36B0&PID_3124&MI_(?:00|02&COL04)#',path.upper()))

WHEEL={'F19':-1,'F20':1}
def digit(key):
    scan=0x47+'789 456 123'.index(key)
    arr=(Input*2)()
    for i in range(2):
        arr[i].type=1
        arr[i].value.kb=KBD(0,scan,8|2*i,0,0)
    return u.SendInput(2,arr,C.sizeof(Input))==2

def volume(step):
    vk=0xAF if step<0 else 0xAE
    arr=(Input*2)()
    for i in range(2):
        arr[i].type=1
        arr[i].value.kb=KBD(vk,0,1|2*i,0,0)
    return u.SendInput(2,arr,C.sizeof(Input))==2

def foreground():
    hwnd=u.GetForegroundWindow()
    pid=W.DWORD()
    u.GetWindowThreadProcessId(hwnd,C.byref(pid))
    return hwnd,pid.value

def exe(pid):
    h=k.OpenProcess(0x1000,False,pid)
    if not h:return ''
    try:
        b=C.create_unicode_buffer(2048)
        n=W.DWORD(2048)
        if k.QueryFullProcessImageNameW(h,0,b,C.byref(n)):
            return b.value.split(chr(92))[-1].rsplit('.',1)[0]
        return ''
    finally:k.CloseHandle(h)

class KBD(C.Structure):
    _fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]
class MOUSE(C.Structure):
    _fields_=[('x',W.LONG),('y',W.LONG),('data',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]
class Union(C.Union):
    _fields_=[('kb',KBD),('mouse',MOUSE)]
class Input(C.Structure):
    _fields_=[('type',W.DWORD),('value',Union)]
def send(target,shortcut):
    _,keys=(shortcut,[219 if shortcut=='[' else 221]) if shortcut in ('[',']') else chord(shortcut)
    return send_keys(target,keys)

def send_keys(target,keys):
    if not keys or foreground()!=target:return False
    if any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):return False
    arr=(Input*(len(keys)*2))()
    for i,v in enumerate(keys+keys[::-1]):
        arr[i].type=1
        arr[i].value.kb=KBD(v,u.MapVirtualKeyW(v,0),int(33<=v<=40)|(2 if i>=len(keys) else 0),0,0)
    if foreground()!=target:return False
    return u.SendInput(len(arr),arr,C.sizeof(Input))==len(arr)

def diag(msg):
    from pathlib import Path
    p=Path(__file__).resolve().parents[1]/'data'/'wheel-debug.flag'
    if p.exists():
        with p.with_suffix('.txt').open('a') as f: print(time.time(),msg,file=f)

TOP={44:0,145:-1,19:1}
HookCallback=C.WINFUNCTYPE(C.c_ssize_t,C.c_int,W.WPARAM,W.LPARAM)
u.SetWindowsHookExW.argtypes=[C.c_int,HookCallback,W.HINSTANCE,W.DWORD]
u.SetWindowsHookExW.restype=W.HANDLE
u.CallNextHookEx.argtypes=[W.HANDLE,C.c_int,W.WPARAM,W.LPARAM]
u.CallNextHookEx.restype=C.c_ssize_t
u.UnhookWindowsHookEx.argtypes=[W.HANDLE]
k.GetModuleHandleW.restype=W.HMODULE

class Router:
    def __init__(self):
        self.stop=threading.Event()
        self.enabled=threading.Event()
        self.q=queue.Queue()
        self.down=set()
        self.origins={}
        self.last_special={}
        self.five_since=None
        self.hotkey=False
        self.wheel_rules={}
        self.adjusting=False
        self.single=True
        self.generation=0
        self.menu=None
        self.special_hook=None
        self.held_top=set()
        self.callback=HookCallback(self.special)
    def special(self,code,msg,ptr):
        if code==0 and self.enabled.is_set() and self.menu and u.GetForegroundWindow()==self.menu:
            vk=C.c_uint32.from_address(ptr).value
            if vk in TOP:
                if msg in (0x101,0x105):
                    self.held_top.discard(vk)
                elif vk not in self.held_top or vk==19:
                    now=time.monotonic()
                    if now-self.last_special.get(vk,-1)>.1:
                        self.last_special[vk]=now
                        self.held_top.add(vk)
                        self.q.put(('ring',(TOP[vk],self.generation)))
                return 1
        return u.CallNextHookEx(None,code,msg,ptr)
    def reserve_special(self):
        if self.special_hook:return
        self.held_top.clear()
        self.special_hook=u.SetWindowsHookExW(13,self.callback,k.GetModuleHandleW(None),0)
        diag(('top-active',bool(self.special_hook),0 if self.special_hook else C.get_last_error()))
        if not self.special_hook:self.q.put(('error','三键接管失败，使用小数点换盘'))
    def open_menu(self,hwnd):
        self.five_since=None
        self.generation+=1
        self.menu=hwnd
        self.enabled.set()
        diag('open')
    def close_menu(self):
        self.enabled.clear()
        if self.special_hook:
            u.UnhookWindowsHookEx(self.special_hook)
            self.special_hook=None
        self.held_top.clear()
        self.five_since=None
        self.generation+=1
        self.menu=None
        diag('closed')
    def start(self):
        for fn in (self.raw,self.hot):
            threading.Thread(target=fn,daemon=True).start()
    def hot(self):
        msg=W.MSG()
        self.hotkey=bool(u.RegisterHotKey(None,103,0x4003,32))
        if not self.hotkey:self.q.put(('conflict',None))
        try:
            while not self.stop.wait(.025):
                while u.PeekMessageW(C.byref(msg),None,0x312,0x312,1):
                    if msg.wParam==103:self.q.put(('show',foreground()))
        finally:
            if self.hotkey:u.UnregisterHotKey(None,103)
    def reset(self):
        self.down.clear()
        self.origins.clear()
        self.five_since=None
        if self.enabled.is_set():self.q.put(('cancel',None))
    def pad(self,path,name,up):
        if not matches_pad(path):return
        if name in ('Print','Scroll','Pause'):
            if self.special_hook:return
            if not self.enabled.is_set() or foreground()[0]!=self.menu:return
            now=time.monotonic()
            if up:
                self.down.discard(name)
                return
            if name in self.down and name!='Pause':return
            if now-self.last_special.get(name,-1)<.12:return
            self.last_special[name]=now
            self.down.add(name)
            self.q.put(('ring',({'Print':0,'Scroll':-1,'Pause':1}[name],self.generation)))
            diag(('special',name,self.generation))
            return
        if self.enabled.is_set() and (name in DIRECT or name in '0123456789.'):
            key=DIRECT.get(name,name)
            if not up:
                if key=='5' and name not in self.down:self.five_since=time.monotonic()
                self.down.add(name)
            elif name in self.down:
                self.down.discard(name)
                self.origins.pop(name,None)
                diag(('select',key,u.GetKeyState(144)&1))
                if key=='5':
                    since,self.five_since=self.five_since,None
                    if since is None:return
                    if time.monotonic()-since>=.8:
                        self.q.put(('mode_hold',self.generation))
                        return
                self.q.put(('pad',key))
            return
        if not up:
            if name not in self.down:
                self.down.add(name)
                if name in DIRECT:self.origins[name]=(foreground(),self.generation,time.monotonic())
            return
        if name not in self.down:return
        self.down.discard(name)
        gen=self.generation
        active=self.enabled.is_set()
        if name in DIRECT:
            origin=self.origins.pop(name,None)
            if not origin:return
            target,epoch,started=origin
            if target!=foreground() or epoch!=gen:return
            key=DIRECT[name]
            if active:self.q.put(('pad',key))
            else:self.q.put(('direct',(key,target,epoch,started)))
        elif name in WHEEL:
            step=WHEEL[name]
            diag(('wheel',step,active))
            if active:
                if foreground()[0]==self.menu:self.q.put(('wheel',(gen,step)))
            elif self.adjusting or self.wheel_rules:self.q.put(('encoder',(foreground(),step,gen,time.monotonic())))
            elif not volume(step):self.q.put(('error','音量调节失败'))
            elif getattr(self,'meter',False):self.q.put(('volume_meter',None))
        elif name=='F13':
            diag(('Fn',active))
            if active:self.q.put(('cancel',None))
            elif self.single and not any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):
                self.q.put(('show',foreground()))
        elif active:self.q.put(('pad',name))
    def raw(self):
        try:inputs.windows(None,0x36b0,0x3124,self.reset,self.stop,'',pad=self.pad)
        except Exception as e:self.q.put(('error',str(e)))


class MonitorInfo(C.Structure):
    _fields_=[('size',W.DWORD),('bounds',W.RECT),('work',W.RECT),('flags',W.DWORD)]
u.MonitorFromPoint.argtypes=[W.POINT,W.DWORD]
u.MonitorFromPoint.restype=W.HANDLE
u.GetMonitorInfoW.argtypes=[W.HANDLE,C.POINTER(MonitorInfo)]
def work_area(x,y):
    info=MonitorInfo()
    info.size=C.sizeof(info)
    if not u.GetMonitorInfoW(u.MonitorFromPoint(W.POINT(x,y),2),C.byref(info)):
        return 0,0,u.GetSystemMetrics(0),u.GetSystemMetrics(1)
    a=info.work
    return a.left,a.top,a.right,a.bottom
