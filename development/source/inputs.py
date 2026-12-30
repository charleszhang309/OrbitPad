"""Only deliver bound function keys. Passive observation, no key suppression."""

import ctypes as C, sys, re


def match(path, vid, pid):
    return bool(re.search(rf"VID_{vid:04X}&PID_{pid:04X}(?![0-9A-F])", path.upper()))


def windows(emit, vid, pid, reset, stop, pin, pad=None, consumer=None, accept=None):
    from ctypes import wintypes as W

    u = C.WinDLL("user32", use_last_error=True)
    kernel = C.WinDLL("kernel32")
    ptr = C.c_void_p
    uint = C.c_uint
    sz = C.c_size_t
    cb = C.WINFUNCTYPE(C.c_ssize_t, ptr, uint, sz, C.c_ssize_t)

    class WC(C.Structure):
        _fields_ = [
            ("style", uint),
            ("proc", cb),
            ("cls", C.c_int),
            ("wnd", C.c_int),
            ("inst", ptr),
            ("icon", ptr),
            ("cursor", ptr),
            ("bg", ptr),
            ("menu", W.LPCWSTR),
            ("name", W.LPCWSTR),
        ]

    class RID(C.Structure):
        _fields_ = [
            ("page", W.WORD),
            ("usage", W.WORD),
            ("flags", uint),
            ("target", ptr),
        ]

    class Header(C.Structure):
        _fields_ = [("kind", uint), ("size", uint), ("dev", ptr), ("w", sz)]

    kernel.GetModuleHandleW.restype = ptr
    u.CreateWindowExW.restype = ptr
    u.CreateWindowExW.argtypes = (
        [uint, W.LPCWSTR, W.LPCWSTR, uint] + [C.c_int] * 4 + [ptr] * 4
    )
    u.DefWindowProcW.restype = C.c_ssize_t
    u.DefWindowProcW.argtypes = [ptr, uint, sz, C.c_ssize_t]
    u.DispatchMessageW.argtypes = [C.POINTER(W.MSG)]
    down = set()

    @cb
    def proc(hwnd, msg, w, l):
        if msg == 254 or (msg == 536 and w in (7, 18, 4)):
            down.clear()
            reset()
        if msg == 255:
            raw = C.create_string_buffer(512)
            n = uint(512)
            h = C.sizeof(Header)
            # pcbSize can retain the supplied buffer capacity. Use bytes copied.
            copied = u.GetRawInputData(ptr(l), 0x10000003, raw, C.byref(n), h)
            if h+8 <= copied <= len(raw):
                header = Header.from_buffer(raw)
                path = C.create_unicode_buffer(1024)
                length = uint(1024)
                u.GetRawInputDeviceInfoW(
                    ptr(header.dev), 0x20000007, path, C.byref(length)
                )
                if consumer and header.kind==2 and match(path.value, vid, pid):
                    size=uint.from_buffer(raw,h).value
                    count=uint.from_buffer(raw,h+4).value
                    if size==3 and h+8+size*count<=copied:
                        for offset in range(h+8,h+8+size*count,size):
                            consumer(path.value,raw[offset:offset+size])
                if (
                    header.kind == 1
                    and copied>=h+16
                    and (accept(path.value) if accept else match(path.value, vid, pid))
                    and (not pin or pin.upper() in path.value.upper())
                ):
                    flags = C.c_ushort.from_buffer(raw, h + 2).value
                    if pad is not None:
                        scan = C.c_ushort.from_buffer(raw, h).value | ((flags & 6) << 7)
                        vk = C.c_ushort.from_buffer(raw, h + 6).value
                        name = pad_name(vk,scan)
                        if name:
                            pad(path.value, name, bool(flags & 1))
                        return u.DefWindowProcW(hwnd, msg, w, l)
                    key = C.c_ushort.from_buffer(raw, h + 6).value - 111
                    if flags & 1:
                        down.discard(key)
                    elif 13 <= key <= 24 and key not in down:
                        down.add(key)
                        emit("F" + str(key))
        return u.DefWindowProcW(hwnd, msg, w, l)

    inst = kernel.GetModuleHandleW(None)
    wc = WC()
    wc.proc = proc
    wc.inst = inst
    wc.name = "KineInputPad" if pad else "KineInput"
    if not u.RegisterClassW(C.byref(wc)):
        raise C.WinError()
    hwnd = u.CreateWindowExW(0, wc.name, "", 0, 0, 0, 0, 0, None, None, inst, None)
    if not hwnd or not u.RegisterRawInputDevices(
        C.byref(RID(1, 6, 256 | 8192, hwnd)), 1, C.sizeof(RID)
    ):
        raise C.WinError()
    if consumer and not u.RegisterRawInputDevices(
        C.byref(RID(12,1,256,hwnd)),1,C.sizeof(RID)
    ):
        raise C.WinError()
    m = W.MSG()
    u.SetTimer(ptr(hwnd), 1, 250, None)
    while not stop.is_set() and u.GetMessageW(C.byref(m), None, 0, 0) > 0:
        u.DispatchMessageW(C.byref(m))
    u.RegisterRawInputDevices(C.byref(RID(1, 6, 1, None)), 1, C.sizeof(RID))
    if consumer:
        u.RegisterRawInputDevices(C.byref(RID(12,1,1,None)),1,C.sizeof(RID))
    u.DestroyWindow(ptr(hwnd))
    u.UnregisterClassW(wc.name, ptr(inst))


PAD_KEYS = dict(zip(range(0x47, 0x54), "789-456+1230."))
PAD_KEYS.update({0x37: "*", 0x135: "/", 0x11C: "Enter", 0x147: "Home"})


def mac(emit, vid, pid, reset, stop, pin):
    from ctypes.util import find_library

    io = C.CDLL(find_library("IOKit"))
    cf = C.CDLL(find_library("CoreFoundation"))
    P = C.c_void_p
    I = C.c_int
    U = C.c_uint32

    def f(lib, name, result, *args):
        fn = getattr(lib, name)
        fn.restype = result
        fn.argtypes = args
        return fn

    create = f(cf, "CFStringCreateWithCString", P, P, C.c_char_p, U)
    keys = [create(None, k, 0x08000100) for k in [b"VendorID", b"ProductID"]]
    get = f(io, "IOHIDDeviceGetProperty", P, P, P)
    number = f(cf, "CFNumberGetValue", C.c_bool, P, I, P)
    element = f(io, "IOHIDValueGetElement", P, P)
    device = f(io, "IOHIDElementGetDevice", P, P)
    page = f(io, "IOHIDElementGetUsagePage", U, P)
    usage = f(io, "IOHIDElementGetUsage", U, P)
    val = f(io, "IOHIDValueGetIntegerValue", C.c_long, P)
    callback = C.CFUNCTYPE(None, P, I, P, P)
    down = set()

    location = create(None, b"LocationID", 0x08000100)

    @callback
    def changed(ctx, result, sender, value):
        down.clear()
        reset()

    @callback
    def receive(ctx, result, sender, value):
        if result:
            return
        e = element(value)
        k = usage(e)
        if page(e) != 7 or not 104 <= k <= 115:
            return
        dev = device(e)
        for key, target in zip(keys, (vid, pid)):
            n = I()
            obj = get(dev, key)
            if not obj or not number(obj, 3, C.byref(n)) or n.value != target:
                return
        if pin:
            obj = get(dev, location)
            n = I()
            if (
                not obj
                or not number(obj, 3, C.byref(n))
                or format(n.value & 0xFFFFFFFF, "08X") != pin.upper()
            ):
                return
        if not val(value):
            down.discard(k)
        elif k not in down:
            down.add(k)
            emit("F" + str(k - 91))

    mgr = f(io, "IOHIDManagerCreate", P, P, U)(None, 0)
    for name in [
        "IOHIDManagerRegisterDeviceMatchingCallback",
        "IOHIDManagerRegisterDeviceRemovalCallback",
    ]:
        f(io, name, None, P, callback, P)(mgr, changed, None)
    f(io, "IOHIDManagerSetDeviceMatching", None, P, P)(mgr, None)
    f(io, "IOHIDManagerRegisterInputValueCallback", None, P, callback, P)(
        mgr, receive, None
    )
    f(io, "IOHIDManagerScheduleWithRunLoop", None, P, P, P)(
        mgr, f(cf, "CFRunLoopGetCurrent", P)(), P.in_dll(cf, "kCFRunLoopDefaultMode")
    )
    if f(io, "IOHIDManagerOpen", I, P, U)(mgr, 0):
        raise RuntimeError("Check Input Monitoring")
    mode = P.in_dll(cf, "kCFRunLoopDefaultMode")
    run = f(cf, "CFRunLoopRunInMode", I, P, C.c_double, C.c_bool)
    while not stop.is_set():
        run(mode, 0.25, False)
    f(io, "IOHIDManagerUnscheduleFromRunLoop", None, P, P, P)(
        mgr, f(cf, "CFRunLoopGetCurrent", P)(), mode
    )
    f(io, "IOHIDManagerClose", I, P, U)(mgr, 0)
    for obj in [mgr, *keys, location]:
        f(cf, "CFRelease", None, P)(obj)


def listen(emit, vid, pid, reset, stop, pin):
    if sys.platform == "win32":
        windows(emit, vid, pid, reset, stop, pin)
    elif sys.platform == "darwin":
        mac(emit, vid, pid, reset, stop, pin)
    else:
        raise RuntimeError("Windows/macOS only")


def pad_name(vk,scan):
    # Only called for approved keyboard paths. Preserve the extended Fn/Home distinction.
    if vk in (44,145,19):return {44:'Print',145:'Scroll',19:'Pause'}[vk]
    if 124<=vk<=135:return f'F{vk-111}'
    if scan in PAD_KEYS:return PAD_KEYS[scan]
    if 96<=vk<=105:return str(vk-96)
    if vk==110:return '.'
    if scan & 0x100:return None
    return {45:'0',35:'1',40:'2',34:'3',37:'4',12:'5',39:'6',36:'7',38:'8',33:'9',46:'.'}.get(vk)
