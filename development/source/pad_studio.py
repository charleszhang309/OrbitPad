"""Desktop editor process bridge. The host owns all global input. No network listener."""
import os
from pathlib import Path
import sys
import tempfile
import subprocess
import time
import pad_profiles as pf
import pad_win as win
import pad_updates

def command(folder,app):
    args=[sys.executable]
    if not getattr(sys,'frozen',False):args+=['-E','-s',str(Path(__file__).with_name('pad_center.py'))]
    args+=['--studio',str(folder),app or '__global__']
    if '--legacy-data' in sys.argv:args.append('--legacy-data')
    if pad_updates.trial_flag():args.append('--trial-editor')
    return args

class Link:
    trial=False
    def __init__(self,host):
        self.host=host
        data=pf.ROOT/'data'
        data.mkdir(exist_ok=True,parents=True)
        self.temp=tempfile.TemporaryDirectory(prefix='editor-',dir=data)
        self.dir=Path(self.temp.name)
        self.quit_when_closed=False
        self.trial=bool(pad_updates.trial_flag())
        self.deadline=time.monotonic()+30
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
        # The guide and layout editor consume the physical key locally.
        if not (self.dir/'practice').is_file() and not (self.dir/'layout').is_file():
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
    def failed_trial(self):
        # Only this launch's pre-interactive editor belongs to the trial. Never
        # let another editor promote a candidate after the first one failed.
        pad_updates.abandon_trial()
        self.trial=False
        h=self.host
        h.editor=h.panel=None
        h.mouse.ignore_pid=h.router.editor_pid=None
        if self.child.poll() is None:
            try:
                self.child.terminate()
                self.child.wait(timeout=1)
            except (OSError,subprocess.TimeoutExpired):pass
        try:self.temp.cleanup()
        except OSError:pass
        h.notice('更新未完成，当前版本已保留。')
        h.quit()
    def tick(self):
        h=self.host
        if self is not h.editor:return
        done=self.child.poll() is not None
        if self.trial and (done or time.monotonic()>=self.deadline):
            return self.failed_trial()
        try:
            if not done and not self.ready and (self.dir/'ready').is_file():
                # venv executables may be launchers. Trust the editor's actual GUI process ID.
                raw=(self.dir/'ready').read_text('ascii').strip()
                if raw.isdecimal() and 0<int(raw)<=0xffffffff:
                    self.pid=int(raw)
                    h.mouse.ignore_pid=self.pid
                    h.router.editor_pid=self.pid
                    (self.dir/'attached').touch()
                    self.ready=True
            if self.trial and self.ready and (self.dir/'shown').is_file():
                if self.child.poll() is not None or not pad_updates.confirm_startup(pf.ROOT):
                    return self.failed_trial()
                self.trial=False
            if self.take('reload'):h.reload_config()
            if self.take('routes'):h.reload_routes()
            if self.take('keep'):self.quit_when_closed=False
            if self.take('restart'):self.quit_when_closed=True
        except (OSError,ValueError,KeyError,TypeError) as e:
            if self.trial:return self.failed_trial()
            h.notice(str(e))
        if done:
            h.editor=h.panel=None
            h.mouse.ignore_pid=None
            h.router.editor_pid=None
            if not self.ready or self.child.returncode:h.notice('控制中心启动或运行异常，请查看编辑器日志')
            try:self.temp.cleanup()
            except OSError:pass
            if self.quit_when_closed:h.quit()
        else:h.root.after(125,self.tick)
