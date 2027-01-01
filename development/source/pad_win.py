"""Windows keyboard routing. Only send to the window that invoked the wheel."""
import ctypes as C, ctypes.wintypes as W,hashlib,threading,queue,time
import inputs
from pad_profiles import chord,DIRECT
u=C.WinDLL('user32',use_last_error=True)
k=C.WinDLL('kernel32',use_last_error=True)
u.GetForegroundWindow.restype=W.HWND
u.GetShellWindow.restype=W.HWND
u.GetClassNameW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
u.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,C.c_int]
u.GetAncestor.argtypes=[W.HWND,W.UINT]
u.GetAncestor.restype=W.HWND
u.WindowFromPoint.argtypes=[W.POINT]
u.WindowFromPoint.restype=W.HWND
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

def image_path(pid):
    h=k.OpenProcess(0x1000,False,pid)
    if not h:return ''
    try:
        b=C.create_unicode_buffer(2048)
        n=W.DWORD(2048)
        if k.QueryFullProcessImageNameW(h,0,b,C.byref(n)):
            return b.value
        return ''
    finally:k.CloseHandle(h)

def exe(pid):
    return image_path(pid).split(chr(92))[-1].rsplit('.',1)[0]

def excluded(target,names,fullscreen=False):
    if fullscreen:
        from pad_fullscreen import is_fullscreen
        if is_fullscreen(target):return True
    if not names:return False
    if not any(target):target=shell_target()
    # If protected processes hide their identity, leave mouse input alone
    # and disable macro activation rather than guessing which app is in focus.
    process=exe(target[1]).lower() if target and target[1] else ''
    return not process or process in names

# Explorer owns both the desktop and ordinary file windows. Keep the real
# HWND/PID for action delivery. Use the class only for choosing a profile.
DESKTOP_CLASSES={'Progman','WorkerW','#32769','Shell_TrayWnd','Shell_SecondaryTrayWnd'}

def shell_target():
    hwnd=u.GetShellWindow()
    pid=W.DWORD()
    if not hwnd or not u.GetWindowThreadProcessId(hwnd,C.byref(pid)) or not pid.value:return None
    return hwnd,pid.value

def window_class(hwnd):
    if not hwnd:return ''
    name=C.create_unicode_buffer(256)
    u.GetClassNameW(hwnd,name,len(name))
    return name.value

def window_title(hwnd):
    if not hwnd:return ''
    text=C.create_unicode_buffer(4097)
    size=u.GetWindowTextW(hwnd,text,len(text))
    return text.value if 0<size<len(text)-1 else ''

def window_app(target,kind=None):
    hwnd,pid=target
    if not hwnd and not pid:return '__global__'
    name=exe(pid)
    if name.lower()=='explorer':
        if (kind if kind is not None else window_class(hwnd)) in DESKTOP_CLASSES or hwnd==u.GetShellWindow():
            return '__global__'
    return name

def codex_app(pid):
    path=image_path(pid).lower()
    return path.endswith('\\codex.exe') or ('\\openai.codex_' in path and path.endswith('\\chatgpt.exe'))

class KBD(C.Structure):
    _fields_=[('vk',W.WORD),('scan',W.WORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]
class MOUSE(C.Structure):
    _fields_=[('x',W.LONG),('y',W.LONG),('data',W.DWORD),('flags',W.DWORD),('time',W.DWORD),('extra',C.c_size_t)]
class Union(C.Union):
    _fields_=[('kb',KBD),('mouse',MOUSE)]
class Input(C.Structure):
    _fields_=[('type',W.DWORD),('value',Union)]

def click_window(target,x,y):
    """A delayed click must stay over the same control of the focused app."""
    child=u.WindowFromPoint(W.POINT(x,y))
    return child if child and target[0] and u.GetAncestor(child,2)==target[0] else None

def replay_mouse_tap(target,button,window,x,y):
    if button not in (1,2,3) or not window or foreground()!=target:return False
    point=W.POINT()
    if not u.GetCursorPos(C.byref(point)) or (point.x-x)**2+(point.y-y)**2>36:return False
    if click_window(target,point.x,point.y)!=window:return False
    if any(u.GetAsyncKeyState(k)&0x8000 for k in (1,2,4,5,6,16,17,18,91,92)):return False
    # Low-level mouse hooks ignore LLMHF_INJECTED. Submit a single down/up pair.
    events=(Input*2)()
    flags=(0x20,0x40) if button==3 else (0x80,0x100)
    for i,flag in enumerate(flags):
        events[i].value.mouse=MOUSE(0,0,0 if button==3 else button,flag,0,0)
    return foreground()==target and u.SendInput(2,events,C.sizeof(Input))==2

def send(target,shortcut):
    _,keys=(shortcut,[219 if shortcut=='[' else 221]) if shortcut in ('[',']') else chord(shortcut)
    return send_keys(target,keys)

def replay(target,code,vk):
    # Recreate physical keypad scans so Windows applies Num Lock as usual.
    if not 83<=code<=99:return send_keys(target,[vk])
    if foreground()!=target or any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):return False
    scan=(0x45,0x35,0x37,0x4a,0x4e,0x1c,0x4f,0x50,0x51,0x4b,0x4c,0x4d,0x47,0x48,0x49,0x52,0x53)[code-83]
    arr=(Input*2)()
    for i in range(2):
        arr[i].type=1
        arr[i].value.kb=KBD(0,scan,8|int(code in (83,84,88))|2*i,0,0)
    return foreground()==target and u.SendInput(2,arr,C.sizeof(Input))==2

def send_keys(target,keys):
    if not keys or foreground()!=target:return False
    if any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):return False
    arr=(Input*(len(keys)*2))()
    for i,v in enumerate(keys+keys[::-1]):
        arr[i].type=1
        arr[i].value.kb=KBD(v,u.MapVirtualKeyW(v,0),int(33<=v<=40 or v in (44,45,46,91,92) or 173<=v<=179)|(2 if i>=len(keys) else 0),0,0)
    if foreground()!=target:return False
    return u.SendInput(len(arr),arr,C.sizeof(Input))==len(arr)

def adjustment_interrupted():
    return bool(u.GetAsyncKeyState(27)&0x8001 or
                any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)))

def office_zoom(target,step):
    # Avoid Ctrl+= (subscript or insert cells). Wheel input goes to the
    # pointer window, so refuse to send over a different app or document.
    point=W.POINT()
    if (not u.GetCursorPos(C.byref(point)) or not click_window(target,point.x,point.y)
            or adjustment_interrupted()):return False
    events=(Input*3)()
    for i,flags in ((0,0),(2,2)):
        events[i].type=1
        events[i].value.kb=KBD(17,u.MapVirtualKeyW(17,0),flags,0,0)
    events[1].value.mouse=MOUSE(0,0,-120*step,0x800,0,0)
    if foreground()!=target:return False
    sent=u.SendInput(3,events,C.sizeof(Input))
    if 0<sent<3:
        u.SendInput(1,C.byref(events[2]),C.sizeof(Input))
    return sent==3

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
        self.physical_down=set()
        self.origins={}
        self.last_special={}
        self.mode_key='Off'
        self.mode_down=set()
        self.five_since=None
        self.hotkey=False
        self.keyboard_enabled=True
        self.excluded_apps=frozenset()
        self.pause_fullscreen=False
        self.pause_hotkey=False
        self.reset_serial=0
        self.reset_handled=0
        self.reset_lock=threading.Lock()
        self.wheel_rules={}
        self.wheel_enabled=True
        self.adjusting=False
        self.adjuster=None
        self.single=True
        self.generation=0
        import pad_routes
        self.routes=pad_routes.routes()
        self.owner=None
        self.menu=None
        self.editor_pid=None
        self.mouse_menu=False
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
    def close_menu(self,*,invalidate=True):
        self.mouse_menu=False
        self.enabled.clear()
        if self.special_hook:
            u.UnhookWindowsHookEx(self.special_hook)
            self.special_hook=None
        self.held_top.clear()
        self.five_since=None
        if invalidate:self.generation+=1
        self.menu=None
        diag('closed')
    def start(self):
        for fn in (self.raw,self.hot):
            threading.Thread(target=fn,daemon=True).start()
    def excluded(self,target):
        return excluded(target,self.excluded_apps,self.pause_fullscreen)
    def hot(self):
        msg=W.MSG()
        active=None
        pause_active=None
        registered=False
        next_check=0
        last=None
        try:
            while not self.stop.wait(.025):
                # Release the system hotkey for excluded foreground processes.
                # Resolve the executable only on window / configuration changes.
                target=foreground() if self.excluded_apps or self.pause_fullscreen else None
                state=target,self.excluded_apps,self.keyboard_enabled,self.pause_fullscreen
                now=time.monotonic()
                if state!=last or (self.pause_fullscreen and now>=next_check):
                    desired=self.keyboard_enabled and (target is None or not self.excluded(target))
                    last=state
                    next_check=now+.15
                if self.pause_hotkey!=pause_active:
                    pause_active=self.pause_hotkey
                    if registered:u.UnregisterHotKey(None,104)
                    registered=bool(pause_active and u.RegisterHotKey(None,104,0x4007,32))
                    if pause_active and not registered:self.q.put(('pause_conflict',None))
                if active!=desired:
                    active=desired
                    if self.hotkey:u.UnregisterHotKey(None,103)
                    self.hotkey=bool(active and u.RegisterHotKey(None,103,0x4003,32))
                    if active and not self.hotkey:self.q.put(('conflict',None))
                while u.PeekMessageW(C.byref(msg),None,0x312,0x312,1):
                    if registered and msg.wParam==104:self.q.put(('pause',None))
                    if self.hotkey and msg.wParam==103:
                        origin=foreground()
                        if not self.excluded(origin):self.q.put(('show',origin))
        finally:
            if registered:u.UnregisterHotKey(None,104)
            if self.hotkey:u.UnregisterHotKey(None,103)
    def accept(self,path):
        if matches_pad(path):return True
        if not self.routes:return False
        from pad_devices import fingerprint
        return fingerprint(path) in self.routes
    def cancel_active_keys(self):
        self.generation+=1
        self.last_special.clear()
        self.held_top.clear()
        self.down.clear()
        self.mode_down.clear()
        # Tuple keys belong to ordinary input that started in an excluded app.
        for key in list(self.origins):
            if isinstance(key,str):self.origins.pop(key,None)
        self.five_since=None
    def reset(self,*,device=True):
        with self.reset_lock:
            self.reset_serial+=1
            if device:self.physical_down.clear()
            # Route the next press as fresh input even before Tk consumes the reset.
            self.enabled.clear()
            self.menu=None
            self.mouse_menu=False
            self.owner=None
            self.cancel_active_keys()
            self.origins.clear()
            self.q.put(('reset_routes',self.reset_serial))
    def passthrough(self,path,name,up):
        # Dedicated F codes remain on the device. Reconstruct basic keys only.
        if matches_pad(path):
            if name in DIRECT:action=('digit',DIRECT[name])
            elif name in WHEEL:action=('volume',WHEEL[name])
            else:return
        else:
            from pad_devices import fingerprint
            pair=self.routes.get(fingerprint(path))
            if not pair or name not in pair[1]['bindings']:return
            code=pair[1]['bindings'][name][1]
            if not code:return
            action=('original',code)
        token=(path,name)
        if not up:
            if token not in self.origins:self.origins[token]=(foreground(),self.reset_serial)
            return
        origin=self.origins.pop(token,None)
        if origin and origin==(foreground(),self.reset_serial):
            self.q.put(('basic_key',(*origin,*action)))
    def pad(self,path,name,up):
        # Windows repeats key-down until the physical release. Repeats from
        # a held dedicated key must not start a new press after a route change.
        if name in DIRECT or name=='F13' or name in WHEEL:
            token=(path,name)
            if up:self.physical_down.discard(token)
            elif token in self.physical_down:return
            else:self.physical_down.add(token)
        if not self.keyboard_enabled or ((self.excluded_apps or self.pause_fullscreen) and self.excluded(foreground())):
            # A press may have started in a different app. Never carry it
            # across the focus boundary or convert a lone release into a tap.
            self.down.discard(name)
            self.mode_down.discard(name)
            was_pressed=self.origins.pop(name,None) is not None
            if self.keyboard_enabled and matches_pad(path):
                if was_pressed:self.q.put(('cancel_device','kine'))
            elif self.keyboard_enabled:
                from pad_devices import fingerprint
                pair=self.routes.get(fingerprint(path))
                if pair:self.q.put(('cancel_device',pair[0]))
            self.passthrough(path,name,up)
            return
        self.origins.pop((path,name),None)
        if not matches_pad(path):
            from pad_devices import fingerprint
            pair=self.routes.get(fingerprint(path))
            if pair and (name in pair[1]['bindings'] or name in pair[1]['native']):
                self.q.put(('device',(*pair,name,up,foreground(),self.generation,time.monotonic(),self.enabled.is_set())))
            return
        if self.owner and self.enabled.is_set():return
        if name in ('Print','Scroll','Pause'):
            if up:self.mode_down.discard(name)
            if not self.enabled.is_set():
                if name!=self.mode_key or up:return
                now=time.monotonic()
                last=self.last_special.get(('mode',name),-5)
                self.last_special['mode',name]=now
                # Windows may emit Pause without a corresponding break.
                if name in self.mode_down and (name!='Pause' or now-last<.85):return
                self.mode_down.add(name)
                if now-last<.20 or any(u.GetAsyncKeyState(v)&0x8000 for v in (16,17,18,91,92)):return
                self.q.put(('mode_key',(foreground(),self.generation,name,now)))
                return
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
                if name in DIRECT:
                    self.origins[name]=(foreground(),self.generation,time.monotonic())
                    if getattr(self,'action_input',False):
                        self.q.put(('action_press',('kine',DIRECT[name],*self.origins[name])))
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
            control=self.adjuster
            if self.editor_pid and foreground()[1]==self.editor_pid:
                self.q.put(('encoder',(foreground(),step,gen,time.monotonic())))
            elif not self.wheel_enabled:volume(step)
            elif active:
                if foreground()[0]==self.menu:self.q.put(('wheel',(gen,step)))
            elif control and control.valid(foreground(),gen,time.monotonic()):
                self.q.put(('adjust_step',(control,'encoder',step,time.monotonic())))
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
        try:inputs.windows(None,0x36b0,0x3124,self.reset,self.stop,'',pad=self.pad,accept=self.accept)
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
