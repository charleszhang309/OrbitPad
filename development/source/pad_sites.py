"""Opt-in Chromium address-bar lookup. No tab list, clipboard or browsing cache."""
import threading
import time

import pad_win as win
from pad_context import address_host

_busy = threading.Lock()


def _page_focus(api, u, pid):
    # Accept only a focus inside the page. Reject text fields, including
    # editors embedded in a page and editable ARIA widgets.
    node = api.GetFocusedElement()
    for _ in range(24):
        if not node or node.CurrentProcessId != pid or node.CurrentIsPassword:
            return False
        kind = node.CurrentControlType
        if kind in (u.UIA_EditControlTypeId, u.UIA_ComboBoxControlTypeId):
            return False
        if node.CurrentAriaRole in ('textbox','searchbox','combobox'):
            return False
        if kind == u.UIA_DocumentControlTypeId:
            return True
        node = api.ControlViewWalker.GetParentElement(node)
    return False


def _read_host(target, u, api, deadline, page_only=False):
    def valid():
        return time.monotonic() < deadline and win.foreground() == target

    hwnd, pid = target
    if not valid() or win.window_class(hwnd) != 'Chrome_WidgetWin_1':
        return ''
    root = api.ElementFromHandle(hwnd)
    if not root or root.CurrentProcessId != pid:
        return ''
    condition = api.CreatePropertyCondition(u.UIA_ClassNamePropertyId, 'OmniboxViewViews')
    bar = root.FindFirst(u.TreeScope_Descendants, condition)
    if (not bar or bar.CurrentProcessId != pid or bar.CurrentControlType != u.UIA_EditControlTypeId
            or bar.CurrentIsOffscreen or bar.CurrentIsPassword or not bar.CurrentIsEnabled):
        return ''
    # Only the native toolbar. Page text fields and user-typed searches are out of scope.
    walker = api.ControlViewWalker
    location = walker.GetParentElement(bar)
    if not location or location.CurrentClassName != 'LocationBarView':
        return ''
    toolbar = walker.GetParentElement(location)
    if (not toolbar or toolbar.CurrentProcessId != pid
            or toolbar.CurrentClassName not in ('ToolbarView', 'EdgeToolbarView')):
        return ''
    pattern = bar.GetCurrentPattern(u.UIA_ValuePatternId).QueryInterface(u.IUIAutomationValuePattern)
    if not valid() or bar.CurrentHasKeyboardFocus:
        return ''
    host = address_host(pattern.CurrentValue)
    if page_only and not _page_focus(api,u,pid):
        return ''
    return host if valid() and not bar.CurrentHasKeyboardFocus else ''


def _lookup(target, deadline, page_only):
    import comtypes
    import comtypes.client as client

    def query():
        ui = client.GetModule('UIAutomationCore.dll')
        api = client.CreateObject(ui.CUIAutomation, interface=ui.IUIAutomation)
        return _read_host(target, ui, api, deadline, page_only)

    comtypes.CoInitialize()
    try:
        # Release all apartment-bound proxies (including any in a traceback)
        # before uninitializing COM on this thread.
        try:
            return query()
        except Exception:
            return ''
    finally:
        comtypes.CoUninitialize()


def current_host(target, timeout, *, page_only=False):
    # A stalled provider can occupy at most one daemon worker. Late answers
    # never affect another invocation and COM never runs on the hook thread.
    if not _busy.acquire(blocking=False):
        return ''
    done = threading.Event()
    deadline = time.monotonic() + timeout
    result = ''

    def work():
        nonlocal result
        try:
            result = _lookup(target, deadline, page_only)
        except Exception:
            # Missing UIA, restricted processes, a closing window or an unavailable provider.
            result = ''
        finally:
            _busy.release()
            done.set()

    try:
        threading.Thread(target=work, daemon=True).start()
    except RuntimeError:
        _busy.release()
        return ''
    return result if done.wait(max(0, deadline - time.monotonic())) else ''
