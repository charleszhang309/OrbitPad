"""One foreground-bound, short-lived scroll adjustment. No global settings."""
import time
import pad_catalog as cat
import pad_win as win
from pad_meter import Meter, gauge, direction_gauge
from studio_words import tr

TIMEOUT = 3.0
OFFICE = frozenset(('winword', 'excel', 'powerpnt'))
ZOOM_KEYS = frozenset(('chrome','msedge','firefox','brave','opera','vivaldi','arc','zen',
                       'code','code - insiders','cursor','codex','chatgpt','notepad','msedgewebview2'))


class Adjustment:
    def __init__(self, root, target, epoch, cfg, token, app):
        self.target = target
        self.epoch = epoch
        self.token = token
        self.app = app
        self.steps = None
        if token == cat.DIAL_ZOOM:
            if app not in OFFICE | ZOOM_KEYS:
                raise ValueError('此应用请使用自定义调节器')
            self.title = tr('调节缩放')
        elif token == cat.DIAL_VOLUME:
            self.title = tr('调节音量')
        elif token.startswith(cat.DIAL_USER) and token[len(cat.DIAL_USER):] in cfg.get('adjusters', {}):
            item = cfg['adjusters'][token[len(cat.DIAL_USER):]]
            self.title = item['name']
            self.steps = item['up'], item['down']
        else:
            raise ValueError('找不到这个动作')
        self.way = {'mouse':cfg.get('wheel_direction',1), 'encoder':cfg.get('encoder_direction',1)}
        self.show_value = token == cat.DIAL_VOLUME and cfg.get('meter',True)
        self.meter = Meter(root)
        self.point = root.winfo_pointerxy()
        self.deadline = time.monotonic() + TIMEOUT
        self.cancelled = False
        self.remainder = 0
        self.direction = 0
        self.caption = ''
        self.last = None
        self.endpoint = None
        self.next_read = 0

    def valid(self, target, epoch, now):
        return not self.cancelled and now < self.deadline and target == self.target and epoch == self.epoch

    def mouse_steps(self, delta):
        if delta*self.remainder < 0:
            self.remainder = 0
        self.remainder += delta
        n = int(self.remainder/120)
        self.remainder -= n*120
        return -n

    def stop(self):
        self.cancelled = True
        self.endpoint = None
        self.meter.close()

    def apply(self, source, count, stamp, router):
        # A stale queue entry must never become an ordinary volume event.
        now = time.monotonic()
        if not count or now-stamp > .3 or not self.valid(win.foreground(), router.generation, now):
            return
        step = (-1 if count < 0 else 1)*self.way[source]
        action = self.steps[int(step>0)] if self.steps else None
        for _ in range(min(abs(count), 8)):
            if (not self.valid(win.foreground(),router.generation,time.monotonic())
                    or router.excluded(self.target) or win.adjustment_interrupted()):
                self.cancelled = True
                return
            if self.token == cat.DIAL_VOLUME or action == '音量':
                ok = win.volume(step)
            elif self.token == cat.DIAL_ZOOM:
                if self.app in OFFICE:
                    ok = win.office_zoom(self.target,step)
                else:
                    ok = win.send(self.target,'Ctrl+=' if step<0 else 'Ctrl+-')
            elif action == '禁用':
                break
            else:
                ok = win.send(self.target,action)
            if not ok:
                raise ValueError('请将指针移至目标窗口并松开修饰键')
        self.direction = step
        self.caption = tr(action) if action else tr('增大' if step<0 else '减小')
        self.deadline = time.monotonic() + TIMEOUT

    def draw(self):
        now = time.monotonic()
        if self.show_value and now >= self.next_read:
            self.next_read = now + .055
            try:
                if self.endpoint is None:
                    from pycaw.pycaw import AudioUtilities
                    self.endpoint = AudioUtilities.GetSpeakers().EndpointVolume
                value = round(100*self.endpoint.GetMasterVolumeLevelScalar())
                muted = bool(self.endpoint.GetMute())
            except Exception:
                # No guessed percentage when there is no working default endpoint.
                self.show_value = False
                self.endpoint = None
            else:
                if self.last != ('volume',value,muted):
                    self.meter.show(gauge(tr('系统音量'), value, 0, 100, str(value)+'%',
                                          muted=muted, hint=tr('Esc 退出')),self.point)
                    self.last = ('volume',value,muted)
        if not self.show_value and self.last != (self.direction,self.caption):
            self.meter.show(direction_gauge(self.title, self.direction, self.caption), self.point)
            self.last = (self.direction,self.caption)
