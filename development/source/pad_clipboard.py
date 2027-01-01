"""One explicit Unicode copy. Prepare data before locking the Windows clipboard."""
import ctypes as C
from ctypes import wintypes as W
import time

from pad_smart import bounded

TEXT = 13  # CF_UNICODETEXT
user = C.WinDLL('user32', use_last_error=True)
kernel = C.WinDLL('kernel32', use_last_error=True)
ole = C.WinDLL('ole32', use_last_error=True)


def _bind(lib, name, result, *args):
    func = getattr(lib, name)
    func.restype, func.argtypes = result, args
    return func


_open = _bind(user, 'OpenClipboard', W.BOOL, W.HWND)
_close = _bind(user, 'CloseClipboard', W.BOOL)
_empty = _bind(user, 'EmptyClipboard', W.BOOL)
_available = _bind(user, 'IsClipboardFormatAvailable', W.BOOL, W.UINT)
_get = _bind(user, 'GetClipboardData', W.HANDLE, W.UINT)
_set = _bind(user, 'SetClipboardData', W.HANDLE, W.UINT, W.HANDLE)
_duplicate = _bind(ole, 'OleDuplicateData', W.HANDLE, W.HANDLE, W.WORD, W.UINT)
_alloc = _bind(kernel, 'GlobalAlloc', W.HANDLE, W.UINT, C.c_size_t)
_lock = _bind(kernel, 'GlobalLock', C.c_void_p, W.HANDLE)
_unlock = _bind(kernel, 'GlobalUnlock', W.BOOL, W.HANDLE)
_free = _bind(kernel, 'GlobalFree', W.HANDLE, W.HANDLE)
_create = _bind(user, 'CreateWindowExW', W.HWND, W.DWORD, W.LPCWSTR, W.LPCWSTR,
                W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU,
                W.HINSTANCE, C.c_void_p)
_destroy = _bind(user, 'DestroyWindow', W.BOOL, W.HWND)


def copy_text(text):
    # Tk rewrites the clipboard on destruction if its HWND owns the data.
    # Use a hidden native owner and publish the complete block immediately.
    data = (bounded(text).replace('\r\n','\n').replace('\n','\r\n')+'\0').encode('utf-16-le')
    hwnd = _create(0, 'STATIC', '', 0x80000000, 0, 0, 1, 1, None, None, None, None)
    if not hwnd:
        raise OSError()
    try:
        _publish(hwnd, data)
    finally:
        _destroy(hwnd)


def _publish(hwnd, data):
    """Transfer ownership only after SetClipboardData succeeds."""
    new = _alloc(0x42, len(data))  # GMEM_MOVEABLE | GMEM_ZEROINIT
    if not new:
        raise MemoryError()
    old = None
    try:
        ptr = _lock(new)
        if not ptr:
            raise OSError()
        try:
            C.memmove(ptr, data, len(data))
        finally:
            _unlock(new)
        for delay in (0, .015, .030, .045):
            if delay:
                time.sleep(delay)
            if _open(hwnd):
                break
        else:
            raise BlockingIOError()
        try:
            # Only keep a transient fallback for text, never enumerate private formats.
            if _available(TEXT):
                handle = _get(TEXT)
                old = handle and _duplicate(handle, TEXT, 0x42)
                if not old:
                    raise OSError()
            if not _empty():
                raise OSError()
            if _set(TEXT, new):
                new = None
                return
            if old and _set(TEXT, old):
                old = None
            raise OSError()
        finally:
            _close()
    finally:
        for handle in (new, old):
            if handle:
                _free(handle)
