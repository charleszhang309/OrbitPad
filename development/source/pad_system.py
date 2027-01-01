"""Fixed Windows destinations and foreground-only system actions."""
import ctypes as C
from ctypes import wintypes as W
import os
from pathlib import Path, PureWindowsPath
import subprocess
from tkinter import messagebox
import pad_win as win
from studio_words import tr

SETTINGS = {'mixer':'apps-volume', 'sound':'sound', 'network':'network', 'bluetooth':'bluetooth'}


def explorer(target, folder=False):
    import comtypes.client as client
    if win.exe(target[1]).lower() != 'explorer' or win.window_class(target[0]) != 'CabinetWClass':
        raise ValueError('explorer')
    shell = client.CreateObject('Shell.Application', dynamic=True)
    windows = shell.Windows()
    matches = [w for w in windows if int(w.HWND) == target[0]]
    if len(matches) != 1:
        raise ValueError('ambiguous')
    doc = matches[0].Document
    if folder:
        path = doc.Folder.Self.Path
    else:
        items = doc.SelectedItems()
        if items.Count != 1:
            raise ValueError('selection')
        path = items.Item(0).Path
    if not PureWindowsPath(path).is_absolute():
        raise ValueError('path')
    return path


def open_folder(center, text, terminal):
    path = Path(text)
    if (len(path.drive)!=2 or not path.is_absolute()
            or win.k.GetDriveTypeW(C.c_wchar_p(path.anchor)) not in (2,3,5,6)):
        raise ValueError('folder')
    if terminal:
        # Windows Terminal parses semicolons as command delimiters.
        if ';' in text or '"' in text or not path.is_dir():
            raise ValueError('folder')
        if messagebox.askokcancel('OrbitPad',tr('在此目录打开终端？')+'\n'+text,parent=center.root):
            wt = Path(os.environ['LOCALAPPDATA'])/'Microsoft'/'WindowsApps'/'wt.exe'
            subprocess.Popen([str(wt),'-d',str(path)])
    else:
        os.startfile(str(path.parent))


def system(center, target, key):
    hwnd = C.c_void_p(target[0])
    if key in SETTINGS:
        os.startfile('ms-settings:'+SETTINGS[key])
    elif key in ('home','downloads'):
        os.startfile(str(Path.home()) if key == 'home' else 'shell:Downloads')
    elif key == 'lock':
        if messagebox.askokcancel('OrbitPad',tr('确认锁定电脑？'), parent=center.root):
            if not win.u.LockWorkStation():
                raise OSError()
    elif key in ('prev','next'):
        if not win.send_keys(target,[91,16,37 if key=='prev' else 39]):
            raise OSError()
    elif key == 'center':
        import pad_fullscreen as screen
        rect = W.RECT()
        info = win.MonitorInfo()
        info.size = C.sizeof(info)
        monitor = screen.u.MonitorFromWindow(hwnd,2)
        if (screen.u.IsZoomed(hwnd) or not screen.u.GetWindowRect(hwnd,C.byref(rect))
                or not screen.u.GetMonitorInfoW(monitor,C.byref(info))):
            raise OSError()
        work = info.work
        x = max(work.left,(work.left+work.right-rect.right+rect.left)//2)
        y = max(work.top,(work.top+work.bottom-rect.bottom+rect.top)//2)
        if win.foreground()!=target or not win.u.SetWindowPos(hwnd,None,x,y,0,0,1|4|16):
            raise OSError()
    else:
        return False
    return True
