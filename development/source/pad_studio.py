"""Desktop editor process bridge. The host owns all global input. No network listener."""
import os
from pathlib import Path
import sys
import tempfile
import subprocess
import time
import pad_profiles as pf
import pad_win as win

def command(folder,app):
    args=[sys.executable]
    if not getattr(sys,'frozen',False):args+=['-E','-s',str(Path(__file__).with_name('pad_center.py'))]
    args+=['--studio',str(folder),app or '__global__']
    if '--legacy-data' in sys.argv:args.append('--legacy-data')
    return args

class Link:
    def __init__(self,host):
        self.host=host
        data=pf.ROOT/'data'
        data.mkdir(exist_ok=True,parents=True)
        self.temp=tempfile.TemporaryDirectory(prefix='editor-',dir=data)
        self.dir=Path(self.temp.name)
        self.quit_when_closed=False
        self.child=subprocess.Popen(command(self.dir,host.app),creationflags=subprocess.CREATE_NO_WINDOW)
        self.pid=self.child.pid
        self.host.mouse.ignore_pid=self.pid
        self.ready=False
        self.host.root.after(100,self.tick)
    def grab_current(self):return False
    def deiconify(self):pass
    def lift(self):
        if self.child.poll() is None:
            win.u.AllowSetForegroundWindow(self.pid)
            (self.dir/'focus').touch()
    def physical(self,key):
        if self.child.poll() is not None:return
        # Only the layout editor needs a physical cursor. All other fields accept digits.
        if not (self.dir/'layout').is_file():
            if win.foreground()[1]==self.pid:win.digit(key)
            return
        try:
            tmp=self.dir/'digit.tmp'
            tmp.write_text(key,'ascii');tmp.replace(self.dir/'key')
        except OSError:pass
    def request_close(self):
        self.quit_when_closed=True
        self.lift()
        (self.dir/'close').touch()
    def take(self,key):
        path=self.dir/key
        if path.exists():
            path.unlink(missing_ok=True)
            return True
        return False
    def tick(self):
        h=self.host
        if self is not h.editor:return
        done=self.child.poll() is not None
        try:
            if not self.ready and (self.dir/'ready').is_file():
                # venv executables may be launchers. Trust the editor's actual GUI process ID.
                raw=(self.dir/'ready').read_text('ascii').strip()
                if raw.isdecimal() and 0<int(raw)<=0xffffffff:
                    self.pid=int(raw)
                    h.mouse.ignore_pid=self.pid
                    self.ready=True
                    (self.dir/'attached').touch()
            if self.take('reload'):h.reload_config()
            if self.take('routes'):h.reload_routes()
            if self.take('keep'):self.quit_when_closed=False
            if self.take('restart'):self.quit_when_closed=True
        except (OSError,ValueError,KeyError,TypeError) as e:h.notice(str(e))
        if done:
            h.editor=h.panel=None
            h.mouse.ignore_pid=None
            if not self.ready or self.child.returncode:h.notice('控制中心启动或运行异常，请查看编辑器日志')
            try:self.temp.cleanup()
            except OSError:pass
            if self.quit_when_closed:h.quit()
        else:h.root.after(125,self.tick)
