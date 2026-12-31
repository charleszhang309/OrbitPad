"""Conservative foreground fullscreen detection without inspecting window titles."""
import ctypes as C
from ctypes import wintypes as W

from pad_win import DESKTOP_CLASSES, MonitorInfo

u = C.WinDLL('user32', use_last_error=True)
u.GetShellWindow.restype = W.HWND
u.GetDesktopWindow.restype = W.HWND
u.GetWindowThreadProcessId.argtypes = [W.HWND, C.POINTER(W.DWORD)]
u.GetWindowThreadProcessId.restype = W.DWORD
u.GetClassNameW.argtypes = [W.HWND, W.LPWSTR, C.c_int]
u.GetWindowRect.argtypes = [W.HWND, C.POINTER(W.RECT)]
u.MonitorFromWindow.argtypes = [W.HWND, W.DWORD]
u.MonitorFromWindow.restype = W.HANDLE
u.GetMonitorInfoW.argtypes = [W.HANDLE, C.POINTER(MonitorInfo)]
for fn in (u.IsWindowVisible, u.IsIconic, u.IsZoomed):
    fn.argtypes = [W.HWND]


def is_fullscreen(target: tuple[int, int]) -> bool:
    """Match a non-maximized window filling its monitor, including negative origins.

    Use monitor bounds, never the taskbar-adjusted work area. A maximized
    window can cover that whole monitor when the taskbar is hidden.
    """
    if not isinstance(target, tuple) or len(target) != 2:
        return False
    hwnd, pid = target
    if not hwnd or not pid:
        return False
    try:
        owner = W.DWORD()
        if not u.GetWindowThreadProcessId(hwnd, C.byref(owner)) or owner.value != pid:
            return False
        if (not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd) or u.IsZoomed(hwnd)
                or hwnd in (u.GetDesktopWindow(), u.GetShellWindow())):
            return False
        name = C.create_unicode_buffer(256)
        if not u.GetClassNameW(hwnd, name, len(name)) or name.value in DESKTOP_CLASSES:
            return False
        monitor = u.MonitorFromWindow(hwnd, 0)  # MONITOR_DEFAULTTONULL
        info = MonitorInfo()
        info.size = C.sizeof(info)
        box = W.RECT()
        if (not monitor or not u.GetMonitorInfoW(monitor, C.byref(info))
                or not u.GetWindowRect(hwnd, C.byref(box))):
            return False
        bounds = info.bounds
        return (bounds.right > bounds.left and bounds.bottom > bounds.top
                and box.left == bounds.left and box.top == bounds.top
                and box.right == bounds.right and box.bottom == bounds.bottom)
    except (OSError, OverflowError, C.ArgumentError):
        return False
