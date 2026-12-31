"""OrbitPad mouse bindings. Native hooks are loaded only by the Windows host."""
import ctypes as C
from ctypes import wintypes as W
import os
import threading
import time

DOWN, UP, WHEEL, HWHEEL = 0x20B, 0x20C, 0x20A, 0x20E
HOLD, DOUBLE = .4, .35
MAX_TRIGGERS = 8
BUTTONS = {0: '不绑定', 1: '后侧键', 2: '前侧键', 3: '中键', 4: '右键',
           5: '左键', 6: '滚轮向上', 7: '滚轮向下', 8: '滚轮向左', 10: '滚轮向右'}
BUTTONS_EN = {0: 'Unbound', 1: 'Back', 2: 'Forward', 3: 'Middle button', 4: 'Right button',
              5: 'Left button', 6: 'Wheel up', 7: 'Wheel down', 8: 'Tilt left', 10: 'Tilt right'}
WHEELS = frozenset((6, 7, 8, 10))
MODIFIERS = ((1, 'Ctrl'), (2, 'Shift'), (4, 'Alt'))
_NATIVE_KEYS = {0x201: (5, True), 0x202: (5, False),
                0x204: (4, True), 0x205: (4, False),
                0x207: (3, True), 0x208: (3, False)}
_MESSAGES = frozenset(_NATIVE_KEYS).union((DOWN, UP, WHEEL, HWHEEL))


def describe_input(button, mods=0, language='zh'):
    names = [name for flag, name in MODIFIERS if mods & flag and button]
    label = BUTTONS_EN.get(button, 'Unknown') if language == 'en' else BUTTONS.get(button, '未知按键')
    return ' + '.join(names + [label])


def can_pass(button, mods, mode):
    return button in (1, 2, 3) and not mods and mode in ('hold','release','click')


def validate_triggers(cfg):
    primary = (cfg.get('mouse_button',0), cfg.get('mouse_mods',0))
    if cfg.get('mouse_passthrough') and not can_pass(*primary, cfg.get('mouse_gesture','hold')):
        raise ValueError('短按保留仅支持不带修饰键的侧键和中键长按')
    rows = cfg.get('mouse_triggers', [])
    if not isinstance(rows, list):
        raise ValueError('鼠标触发器配置无效')
    if len(rows) > MAX_TRIGGERS:
        raise ValueError('最多可添加 8 个鼠标触发器')
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError('鼠标触发器配置无效')
        key, mods, mode = row.get('button'), row.get('mods'), row.get('mode')
        app = row.get('app')
        if (type(key) is not int or key not in (1,2,3,4,5) or type(mods) is not int or not 0 <= mods <= 7
                or mode not in ('hold','release','click','double') or not isinstance(app,str)
                or not isinstance(row.get('ring'),str) or type(row.get('passthrough',False)) is not bool):
            raise ValueError('鼠标触发器配置无效')
        if key in (4,5) and not mods:
            raise ValueError('额外触发器使用左键或右键时请添加修饰键')
        if key == 5 and mode == 'click':
            raise ValueError('按住左键时无法再用左键确认，请选择松手执行或松手留盘')
        if row.get('passthrough') and not can_pass(key, mods, mode):
            raise ValueError('短按保留仅支持不带修饰键的侧键和中键长按')
        if (key,mods) == primary:
            raise ValueError('该组合已用于主触发器')
        if (key,mods,app) in seen:
            raise ValueError('这个应用范围内已有相同的鼠标组合')
        seen.add((key,mods,app))


def validate_mouse(cfg):
    button, mods = cfg.get('mouse_button', 0), cfg.get('mouse_mods', 0)
    if type(button) is not int or button not in BUTTONS:
        raise ValueError('不支持此鼠标输入')
    if type(mods) is not int or not 0 <= mods <= 7:
        raise ValueError('鼠标组合键无效')
    if (button == 5 or button in WHEELS) and not mods:
        raise ValueError('左键和滚轮方向需搭配 Ctrl、Shift 或 Alt')
    if cfg.get('mouse_gesture', 'hold') not in ('hold', 'double'):
        raise ValueError('鼠标手势无效')
    if cfg.get('mouse_wheel', 'page') not in ('page', 'select', 'off'):
        raise ValueError('滚轮动作无效')
    for name in ('mouse_enabled', 'mouse_release', 'mouse_hold_click', 'wheel_enabled', 'mouse_passthrough'):
        if name in cfg and type(cfg[name]) is not bool:
            raise ValueError('鼠标开关设置无效')
    for key, limit, label in (('mouse_hold_ms', 1500, '长按'), ('mouse_double_ms', 700, '双击')):
        if key in cfg and (type(cfg[key]) is not int or not 150 <= cfg[key] <= limit):
            raise ValueError(f'{label}时间需在 150 至 {limit} 毫秒之间')
    if button == 5 and cfg.get('mouse_gesture', 'hold') == 'hold' and cfg.get('mouse_hold_click') and not cfg.get('mouse_release'):
        raise ValueError('按住左键时无法再用左键确认，请选择松手执行或松手留盘')
    validate_triggers(cfg)


def wheel_button(horizontal, delta):
    if not delta:
        return 0
    # Both Qt and Windows report positive wheel delta for up or right.
    return (10 if delta > 0 else 8) if horizontal else (6 if delta > 0 else 7)


class Gesture:
    def __init__(self, hold=HOLD, double=DOUBLE):
        self.hold = hold
        self.double = double
        self.down = self.first = self.epoch = None
        self.remainder = 0

    def tick(self, now, target, epoch):
        if self.first and (now - self.first[0] > self.double or self.first[1:] != (target, epoch)):
            self.first = None
        if not self.down:
            return False
        start, origin, generation, mode = self.down
        if (origin, generation) != (target, epoch):
            self.down = self.first = None
        elif mode == 'hold' and now - start >= self.hold:
            self.down = (start, origin, generation, 'done')
            return True
        return False

    def side(self, pressed, mode, now, target, epoch):
        fired = self.tick(now, target, epoch)
        if pressed:
            if self.down:
                return fired
            if mode == 'double' and self.first:
                self.first = None
                self.down = (now, target, epoch, 'done')
                return True
            self.down = (now, target, epoch, mode)
        elif self.down:
            start, _, _, kind = self.down
            self.down = None
            if kind == 'double' and now - start <= self.double:
                self.first = (now, target, epoch)
        return fired

    def steps(self, delta, epoch):
        if self.epoch != epoch or delta * self.remainder < 0:
            self.remainder = 0
        self.epoch = epoch
        self.remainder += delta
        n = int(self.remainder / 120)
        self.remainder -= n * 120
        return -n


class Mouse:
    def __init__(self, router):
        import pad_win as win
        self.win = win
        self.router = router
        self.setting = (0, 'hold')
        self.extra = ()
        self._active = None
        self._primary_flags = (False, False)
        self._pass = False
        self._tap = None
        self.mods = 0
        self.ignore_pid = None
        self.wheel = True
        self.state = Gesture()
        self.hook = self.thread = None
        self.callback = win.HookCallback(self.receive)
        self.release = self.hold_click = False
        self.sequence = 0
        self.armed = None
        self._owned = set()
        self._drain_until = 0
        self._wheel_target = None
        self._wheel_time = self._wheel_opened = float('-inf')

    def configure(self, cfg):
        validate_mouse(cfg)
        button = cfg.get('mouse_button', 0) if cfg.get('mouse_enabled', True) else 0
        mode = cfg.get('mouse_gesture', 'hold')
        holdable = button and button not in WHEELS and mode == 'hold'
        self.release = bool(holdable and cfg.get('mouse_release', False))
        self.hold_click = bool(holdable and cfg.get('mouse_hold_click', False) and not self.release)
        self._primary_flags = self.release, self.hold_click
        self.extra = tuple(row.copy() for row in cfg.get('mouse_triggers', ())) if cfg.get('mouse_enabled', True) else ()
        self._active = self._tap = None
        self._pass = cfg.get('mouse_passthrough',False)
        self.mods = cfg.get('mouse_mods', 0)
        self.wheel = cfg.get('wheel_enabled', True) and cfg.get('mouse_wheel', 'page') != 'off'
        self.armed = self._wheel_target = None
        self._wheel_opened = float('-inf')
        self.state = Gesture(cfg.get('mouse_hold_ms', 400) / 1000, cfg.get('mouse_double_ms', 350) / 1000)
        if not button and not self.extra:
            self._drain_until = time.monotonic() + 1
        self.setting = button, mode
        if (button or self.extra) and self.thread is None:
            self.thread = threading.Thread(target=self.loop, daemon=True, name='OrbitPadMouse')
            self.thread.start()

    def fire(self, target, epoch):
        self.sequence += 1
        self.armed = self.sequence if (self.release or self.hold_click) and not self.router.enabled.is_set() else None
        self._tap = None
        event = (target, epoch, time.monotonic(), self.armed)
        if self._active:
            self.router.q.put(('mouse_trigger', event + (self._active,)))
        else:
            self.router.q.put(('mouse_show', event))

    @property
    def bound(self):
        return bool(self.setting[0] or self.extra)

    def _activate(self, row):
        # Do not complete a double click with a different button or modifier.
        if row is not self._active:
            self.state.first = None
            self._active = row
            if row is None:
                self.release, self.hold_click = self._primary_flags
            else:
                self.release = row['mode'] == 'release'
                self.hold_click = row['mode'] == 'click'

    def _resolve(self, key, target):
        # A specific application takes precedence over the all-apps fallback.
        if key == self.setting[0] and self._matches_mods(self.mods):
            return True, None
        app = fallback = None
        for row in self.extra:
            if row['button'] != key or not self._matches_mods(row['mods']):
                continue
            if not row['app']:
                fallback = row
            else:
                if app is None:
                    app = self.win.window_app(target).lower()
                if row['app'] == app:
                    return True, row
        return fallback is not None, fallback

    def _matches_mods(self, expected):
        # Sample these five modifier states only on a prospective trigger.
        # No keyboard listener or key logging is used.
        def down(vk):
            state = self.win.u.GetAsyncKeyState(vk)
            return isinstance(state, int) and bool(state & 0x8000)
        return not (down(91) or down(92)) and expected == sum(
            flag for flag, vk in ((1, 17), (2, 16), (4, 18)) if down(vk))

    def _allowed(self, target):
        hwnd, pid = target
        if (getattr(self.router, 'excluded_apps', ()) or getattr(self.router, 'pause_fullscreen', False)) and self.router.excluded(target):
            return False
        if not hwnd and not pid:
            return bool(self.win.shell_target())
        return bool(hwnd and pid and pid != os.getpid() and pid != self.ignore_pid)

    def _wheel(self, msg, delta):
        self._tap = None
        if not delta or not self.bound:
            return False
        router = self.router
        epoch = router.generation
        control = getattr(router, 'adjuster', None)
        if control and not router.enabled.is_set() and msg == WHEEL:
            target = self.win.foreground()
            now = time.monotonic()
            if (control.valid(target,epoch,now) and self._allowed(target)
                    and not self.win.adjustment_interrupted()):
                step = control.mouse_steps(delta)
                if step:
                    router.q.put(('adjust_step',(control,'mouse',step,now)))
                return True
            control.cancelled = True
        if not self.wheel:
            return False
        if router.enabled.is_set():
            if msg != WHEEL or router.menu != self.win.u.GetForegroundWindow():
                return False
            step = self.state.steps(delta, epoch)
            if step:
                router.q.put(('mouse_wheel', (step, epoch)))
            return True
        button, mods = self.setting[0], self.mods
        if self.state.down or not mods or wheel_button(msg == HWHEEL, delta) != button or not self._matches_mods(mods):
            self._wheel_target = None
            return False
        target = self.win.foreground()
        if not self._allowed(target) or (button, mods) != (self.setting[0], self.mods):
            self._wheel_target = None
            return False
        now = time.monotonic()
        # Keep high-resolution wheel fragments separate from in-menu paging.
        if self._wheel_target != (target, epoch) or now - self._wheel_time > .25:
            self._wheel_target = target, epoch
            self._wheel_opened = float('-inf')
            self._wheel_delta = 0
        self._wheel_time = now
        self._wheel_delta += abs(delta)
        if self._wheel_delta >= 120 and now - self._wheel_opened >= .6:
            self._wheel_delta = 0
            self._wheel_opened = now
            self._activate(None)
            self.fire(target, epoch)
        return True

    def _press(self, key, ptr=None):
        control = getattr(self.router, 'adjuster', None)
        if control:
            control.cancelled = True
        button = self._active['button'] if self._active else self.setting[0]
        self._tap = None
        if key in self._owned:
            # A secure desktop switch can hide an up event from the hook. Do
            # not pair the next unrelated click with an abandoned gesture.
            self._owned.remove(key)
            if key == button:
                self.state.down = self.state.first = self.armed = None
        if not self.bound:
            return False
        router = self.router
        epoch = router.generation
        if router.enabled.is_set():
            # Leave left click available to confirm even for a Ctrl+left binding.
            if (router.mouse_menu and router.menu == self.win.u.GetForegroundWindow()
                    and (key == 4 or (key == button and key != 5))):
                self.state.down = self.state.first = self.armed = None
                self._owned.add(key)
                router.q.put(('mouse_cancel', epoch))
                return True
            return False
        if self.state.down and button != key:
            return False
        if key != self.setting[0] and not any(r['button'] == key for r in self.extra):
            return False
        state = self.state
        target = self.win.foreground()
        matched, row = self._resolve(key, target)
        if (not matched or not self._allowed(target) or state is not self.state
                or epoch != router.generation):
            state.first = None
            return False
        self._activate(row)
        mode = self.setting[1] if row is None else ('double' if row['mode']=='double' else 'hold')
        if ptr and (self._pass if row is None else row.get('passthrough')):
            x, y = (C.c_int32 * 2).from_address(ptr)
            window = self.win.click_window(target,x,y)
            if window:
                self._tap = (x,y,window)
        self._owned.add(key)
        if state.side(True, mode, time.monotonic(), target, epoch):
            self.fire(target, epoch)
        return True

    def _release(self, key, ptr):
        button = self._active['button'] if self._active else self.setting[0]
        # Only pair an intercepted down. Never consume an ordinary drag's up
        # if a modifier, application or binding changed during the drag.
        if key not in self._owned and not (key == button and self.armed is not None):
            return False
        self._owned.discard(key)
        if key != button:
            return True
        target = self.win.foreground()
        epoch = self.router.generation
        now = time.monotonic()
        down, tap, self._tap = self.state.down, self._tap, None
        if not self._allowed(target):
            self.state.down = self.state.first = None
        elif self.state.side(False, self.setting[1], now, target, epoch):
            self.fire(target, epoch)
        elif (tap and down and down[1:] == (target,epoch,'hold') and not self.armed
              and not self.router.enabled.is_set() and self._matches_mods(0)):
            x,y = (C.c_int32 * 2).from_address(ptr)
            ox,oy,window = tap
            if (x-ox)**2+(y-oy)**2 <= 36:
                self.router.q.put(('mouse_tap', (target,epoch,now,key,window,x,y)))
        if self.armed is not None:
            x, y = (C.c_int32 * 2).from_address(ptr)
            self.router.q.put(('mouse_release', (self.armed, x, y, time.monotonic())))
            self.armed = None
        return True

    def receive(self, code, msg, ptr):
        if code == 0 and msg in _MESSAGES and ptr and not C.c_uint32.from_address(ptr + 12).value & 1:
            data = C.c_uint32.from_address(ptr + 8).value >> 16
            if msg in (WHEEL, HWHEEL):
                if self._wheel(msg, C.c_short(data).value):
                    return 1
            else:
                key, pressed = _NATIVE_KEYS.get(msg, (data if data in (1, 2) else 0, msg == DOWN))
                if key and (self._press(key, ptr) if pressed else self._release(key, ptr)):
                    return 1
        return self.win.u.CallNextHookEx(None, code, msg, ptr)

    def tick(self):
        if self.state.down or self.state.first:
            target = self.win.foreground()
            epoch = self.router.generation
            if not self._allowed(target):
                self.state.down = self.state.first = None
            elif self.state.tick(time.monotonic(), target, epoch):
                self.fire(target, epoch)

    def loop(self):
        win = self.win
        msg = W.MSG()
        previous = None
        try:
            while not self.router.stop.is_set():
                current = (self.bound, self.setting)
                # After disabling, let an already-reserved button pair its up
                # while all new clicks pass through. Never wait indefinitely.
                if self.hook and not current[0] and (not self._owned or time.monotonic() >= self._drain_until):
                    win.u.UnhookWindowsHookEx(self.hook)
                    self.hook = None
                    self._owned.clear()
                if previous != current:
                    previous = current
                    if current[0] and not self.hook:
                        self.hook = win.u.SetWindowsHookExW(14, self.callback, win.k.GetModuleHandleW(None), 0)
                        if not self.hook:
                            self.router.q.put(('error', '鼠标监听失败，请在设置中关闭鼠标后重新开启'))
                if not self.hook:
                    self.router.stop.wait(.1)
                    continue
                # Pump on a dedicated thread so painting and UI Automation cannot stall the mouse.
                win.u.MsgWaitForMultipleObjectsEx(0, None, 15 if self.state.down else 100, 0x04ff, 4)
                while win.u.PeekMessageW(C.byref(msg), None, 0, 0, 1):
                    win.u.DispatchMessageW(C.byref(msg))
                self.tick()
        finally:
            if self.hook:
                win.u.UnhookWindowsHookEx(self.hook)
            self.hook = None


def make_recorder(parent, callback, language='zh', extra=False):
    """Qt-local recorder. The host exempts the editor's PID via Mouse.ignore_pid."""
    from PySide6.QtCore import Qt, QTimer, QEvent
    from PySide6.QtWidgets import QPushButton

    keys = {Qt.MouseButton.BackButton: 1, Qt.MouseButton.ForwardButton: 2,
            Qt.MouseButton.MiddleButton: 3, Qt.MouseButton.RightButton: 4,
            Qt.MouseButton.LeftButton: 5}
    modifiers = ((1, Qt.KeyboardModifier.ControlModifier), (2, Qt.KeyboardModifier.ShiftModifier),
                 (4, Qt.KeyboardModifier.AltModifier))

    def tr_text(zh, en):
        return en if language == 'en' else zh

    idle = tr_text('录入按键', 'Record input')

    class Recorder(QPushButton):
        def __init__(self):
            super().__init__(idle, parent)
            self.recording = False
            self.timer = QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.timeout.connect(self.cancel)
            self.clicked.connect(self.start)
            self.setToolTip(tr_text(
                '点击后将鼠标放在此处，按下按键或滚动，可同时按 Ctrl、Shift、Alt。Esc 取消。',
                'Click here, then press a mouse button or scroll here. Hold Ctrl, Shift or Alt to add modifiers. Esc cancels.'))

            if extra:
                self.setToolTip(tr_text('在这里按下鼠标键。左右键需配合 Ctrl、Shift 或 Alt。Esc 取消。',
                                        'Press a mouse button here. Add Ctrl, Shift or Alt for left or right click. Esc cancels.'))

        def start(self):
            self.setFocus()
            self.recording = True
            self.setText(tr_text('在此按键', 'Press here') if extra else tr_text('在此按键或滚动', 'Click or scroll'))
            self.timer.start(10000)

        def cancel(self):
            self.timer.stop()
            self.recording = False
            self.setText(idle)

        def capture(self, event, button):
            event.accept()
            flags = event.modifiers()
            mods = sum(mask for mask, flag in modifiers if flags & flag)
            if flags & Qt.KeyboardModifier.MetaModifier or not button or (extra and button in WHEELS):
                self.setText(tr_text('不支持，请重试', 'Try another'))
                return
            if (button == 5 or button in WHEELS or (extra and button == 4)) and not mods:
                self.setText(tr_text('请加修饰键重试', 'Add a modifier'))
                return
            self.cancel()
            callback(button, mods)

        def mousePressEvent(self, event):
            if self.recording:
                self.capture(event, keys.get(event.button()))
            else:
                super().mousePressEvent(event)

        def mouseDoubleClickEvent(self, event):
            self.mousePressEvent(event)

        def wheelEvent(self, event):
            if not self.recording:
                return super().wheelEvent(event)
            delta = event.angleDelta()
            if delta.isNull():
                delta = event.pixelDelta()
            if delta.isNull():
                event.accept()
                return
            horizontal = abs(delta.x()) > abs(delta.y())
            self.capture(event, wheel_button(horizontal, delta.x() if horizontal else delta.y()))

        def contextMenuEvent(self, event):
            event.accept()

        def event(self, event):
            if (getattr(self, 'recording', False) and event.type() in (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress)
                    and event.key() == Qt.Key.Key_Escape):
                if event.type() == QEvent.Type.KeyPress:
                    self.cancel()
                event.accept()
                return True
            return super().event(event)

        def focusOutEvent(self, event):
            self.cancel()
            super().focusOutEvent(event)

        def hideEvent(self, event):
            self.cancel()
            super().hideEvent(event)

    return Recorder()
