"""Read requested fields only. Never simulate Copy or access an AI draft."""
from pathlib import PureWindowsPath
import queue
import threading
import time

import pad_smart as smart
import pad_win as win
from pad_preview import preview
from pad_system import system, explorer, open_folder

_reader = threading.Lock()
FAILED = '无法读取内容或执行操作，请检查选区、权限及文本长度。'


def selection(target):
    import comtypes.client as client
    u = client.GetModule('UIAutomationCore.dll')
    api = client.CreateObject(u.CUIAutomation, interface=u.IUIAutomation)
    node = api.GetFocusedElement()
    for _ in range(16):
        if not node or node.CurrentProcessId != target[1] or node.CurrentIsPassword:
            break
        pattern = node.GetCurrentPattern(u.UIA_TextPatternId)
        if pattern:
            ranges = pattern.QueryInterface(u.IUIAutomationTextPattern).GetSelection()
            if ranges.Length == 1:
                return smart.bounded(ranges.GetElement(0).GetText(smart.LIMIT + 1))
            break
        node = api.ControlViewWalker.GetParentElement(node)
    raise ValueError('selection')


def collect(target, code, template, clipboard, valid):
    selected = None
    def read(key):
        nonlocal selected
        if not valid():
            raise ValueError('cancel')
        if key == 'clipboard':
            return clipboard
        if key == 'selection':
            return selection(target)
        if key == 'window':
            return win.window_title(target[0])
        if key == 'app':
            return win.exe(target[1])
        if key in ('filename','filepath'):
            if selected is None:
                selected = explorer(target)
            return PureWindowsPath(selected).name if key == 'filename' else selected
        raise ValueError('variable')
    if code == 'prompt':
        return smart.render(template, read)
    if code == 'sys_terminal':
        return explorer(target, True)
    if code == 'sys_directory':
        return str(PureWindowsPath(read('filepath')).parent)
    if code == 'sys_filename':
        return read('filename')
    if code == 'sys_title':
        return read('window')
    if code in ('sys_program','sys_location'):
        return win.image_path(target[1])
    if code[6:] in smart.SELECTION:
        return read('selection')
    return clipboard


def start(center, target, code, template=''):
    """Discard late results across foreground changes, pauses and resets."""
    epoch = center.router.generation
    deadline = time.monotonic()+2
    cancelled = threading.Event()
    def valid():
        return (not cancelled.is_set() and time.monotonic()<deadline and center.router.generation==epoch
                and not center.paused and not center.visible and win.foreground()==target)
    if (center.busy or not valid() or center.router.excluded(target)
            or getattr(center,'_content_pending',False)):
        return
    key = code[6:] if code.startswith('smart_') else ''
    try:
        if code.startswith('sys_'):
            if code[4:] not in smart.SYSTEM or system(center,target,code[4:]):
                return
        elif code!='prompt' and key not in smart.ACTIONS:
            return
        needs_clip = (key in smart.ACTIONS and key not in smart.SELECTION
                      or code=='prompt' and '{clipboard}' in template)
        clipboard = smart.bounded(center.root.clipboard_get()) if needs_clip else None
    except Exception:
        center.notice(FAILED)
        return
    results = queue.SimpleQueue()
    def work():
        result = None
        try:
            import comtypes
            comtypes.CoInitialize()
            try:
                if valid():
                    result = smart.bounded(collect(target,code,template,clipboard,valid))
            finally:
                comtypes.CoUninitialize()
        except Exception:
            pass
        finally:
            _reader.release()
            results.put(result)
    def poll():
        if not valid() or center.busy or center.router.excluded(target) or win.u.GetAsyncKeyState(27)&0x8000:
            if time.monotonic()>=deadline:
                center.notice(FAILED)
            cancelled.set()
            center._content_pending = False
            return
        if results.empty():
            center.root.after(25,poll)
            return
        center._content_pending = False
        try:
            text = smart.bounded(results.get())
            if code in ('sys_terminal','sys_location'):
                open_folder(center,text,code=='sys_terminal')
            else:
                preview(center,text,key or 'clip')
        except Exception:
            center.notice(FAILED)
    if not _reader.acquire(False):
        center.notice(FAILED)
        return
    center._content_pending = True
    try:
        threading.Thread(target=work,daemon=True).start()
    except RuntimeError:
        center._content_pending = False
        _reader.release()
        center.notice(FAILED)
        return
    center.root.after(25,poll)
