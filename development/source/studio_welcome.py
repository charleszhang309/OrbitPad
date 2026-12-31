"""First-run setup and local wheel practice. No input injection or hardware access."""
from copy import deepcopy

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import QDialog, QVBoxLayout
import pad_mouse as pm
import pad_profiles as pf
import studio_schema as model
from studio_canvas import WheelCanvas
from studio_input import _binding
from studio_ui import (Combo, IconBox, Segment, Switch, add, btn, card, chip, clear,
                       col, lab, line, muted, row, scroll, setting, tr)


class Practice(WheelCanvas):
    # Never attach the editor's action handlers or allow drag & drop here.
    tried = Signal(str)

    def __init__(self, cfg, index):
        super().__init__(cfg, index, '', interactive=False, grid=False)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.hold = QTimer(self)
        self.hold.setSingleShot(True)
        self.hold.timeout.connect(self.ready)
        self.armed = False
        self.double_release = False
        self.trigger = None
        if cfg['mouse_enabled']:
            self.trigger = {1: Qt.BackButton, 2: Qt.ForwardButton, 3: Qt.MiddleButton,
                            4: Qt.RightButton, 5: Qt.LeftButton}.get(cfg['mouse_button'])

    def ready(self):
        self.armed = True
        self.tried.emit('已呼出 · 请选择' if self.cfg['language']=='zh' else 'Ready · choose a sector')

    def matches(self, event):
        mods = event.modifiers()
        mask = sum(n for n, key in [(1, Qt.ControlModifier), (2, Qt.ShiftModifier), (4, Qt.AltModifier)]
                   if mods & key)
        return mask == self.cfg.get('mouse_mods', 0) and not mods & Qt.MetaModifier

    def mousePressEvent(self, event):
        self.setFocus()
        self.double_release = False
        if event.button() == self.trigger and self.matches(event):
            if self.cfg.get('mouse_gesture') != 'double':
                self.hold.start(self.cfg.get('mouse_hold_ms', 400))
            event.accept()

    def mouseDoubleClickEvent(self, event):
        if (event.button() == self.trigger and self.matches(event)
                and self.cfg.get('mouse_gesture') == 'double'):
            self.double_release = True
            self.ready()
        else:
            self.mousePressEvent(event)

    def wheelEvent(self, event):
        delta = event.angleDelta()
        horizontal = abs(delta.x()) > abs(delta.y())
        key = pm.wheel_button(horizontal, delta.x() if horizontal else delta.y())
        if self.cfg['mouse_enabled'] and key == self.cfg['mouse_button'] and self.matches(event):
            self.ready()
            event.accept()
        else:
            event.ignore()

    def mouseMoveEvent(self, event):
        self.set_hover(self.hit(event.position()))

    def mouseReleaseEvent(self, event):
        if self.double_release and event.button() == self.trigger:
            self.double_release = False
            event.accept()
            return
        if event.button() == self.trigger and self.hold.isActive():
            self.hold.stop()
            return
        if event.button() == self.trigger and self.armed and self.cfg.get('mouse_gesture') != 'double':
            self.armed = False
            if self.cfg.get('mouse_release'):
                key = self.hit(event.position())
                if key == '':
                    center, radius = self.geometry_info()
                    vector = event.position() - center
                    key = self.hit(center + vector * (radius * .7 / vector.manhattanLength()))
                if key != '5':
                    self.choose(key)
                    return
            elif not self.cfg.get('mouse_hold_click'):
                return
            self.tried.emit('已取消' if self.cfg['language']=='zh' else 'Cancelled')
        elif (event.button() == Qt.LeftButton and not
              (self.trigger == Qt.LeftButton and self.matches(event) and
               self.cfg.get('mouse_gesture') == 'double' and not self.armed)):
            self.choose(self.hit(event.position()))

    def keyPressEvent(self, event):
        if Qt.Key_0 <= event.key() <= Qt.Key_9:
            self.choose(str(event.key() - Qt.Key_0))
        else:
            super().keyPressEvent(event)

    def choose(self, key):
        if key and key in model.wheel_keys(self.cfg, self.i) + '5':
            self.armed = False
            self.key = key
            self.update()
            self.tried.emit(tr(model.slot(self.cfg, self.i, key)[0]))


class Welcome(QDialog):
    def __init__(self, host, fresh=False):
        super().__init__(host)
        self.host = host
        self.fresh = fresh
        self.cfg = deepcopy(host.cfg)
        self.step = 0
        self.extra = set()
        self.omit = set()
        self.app = model.GLOBAL
        self.setWindowTitle('OrbitPad · ' + self.t('新手引导', 'Quick start'))
        self.setWindowModality(Qt.WindowModal)
        bounds = self.screen().availableGeometry()
        self.resize(min(790, bounds.width()-30), min(602, bounds.height()-70))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 18)
        layout.setSpacing(12)
        self.body = col(gap=14)
        self.steps = lab('', 13, 'accent', True)
        self.message = lab('', 13, 'danger', wrap=True)
        self.back = btn(self.t('上一步', 'Back'), lambda: self.move_step(-1))
        self.forward = btn('Next', self.advance, kind='primary', width=162)
        skip = btn(self.t('跳过，使用默认值', 'Use defaults') if fresh else
                   self.t('取消', 'Cancel'), self.skip, kind='ghost')
        layout.addWidget(add(row(), IconBox(host.windowIcon(), 28, bg='', glyph=26),
                             lab('OrbitPad', 18, 'text', True), 1, self.steps))
        layout.addWidget(line())
        layout.addWidget(scroll(self.body), 1)
        layout.addWidget(self.message)
        layout.addWidget(add(row(), skip, 1, self.back, self.forward))
        self.render()

    def t(self, zh, en):
        return en if self.cfg['language'] == 'en' else zh

    def toast(self, text):
        self.message.setText(tr(text))

    def change(self, fn, refresh=True):
        # Interface shared with the mouse recorder, isolated from Studio's draft.
        fn()
        if refresh:
            self.render()
        return True

    def move_step(self, direction):
        self.step += direction
        self.render()

    def render(self):
        clear(self.body.layout())
        self.toast('')
        self.steps.setText(self.t('快速上手', 'Quick start') + f'   {self.step+1} / 3')
        self.back.setVisible(self.step > 0)
        self.forward.setText(self.t('保存并开始', 'Save and start') if self.step == 2
                             else self.t('下一步', 'Next'))
        (self.inputs, self.apps, self.practice)[self.step]()
        self.body.layout().addStretch()

    def inputs(self):
        t, c = self.t, self.cfg
        mouse, keys = c['mouse_enabled'], c['keyboard_enabled']
        mode = int(mouse) + 2 * int(keys)
        add(self.body, lab(t('你想怎么呼出圆盘？', 'How will you open your wheel?'), 24, 'text', True),
            Segment([(1, t('鼠标', 'Mouse'), 'mouse'), (2, t('键盘', 'Keyboard'), 'keyboard'),
                     (3, t('两者都用', 'Both'))], mode, self.devices))
        if mouse:
            add(self.body, _binding(self))
            if c.get('mouse_button') in pm.WHEELS:
                add(self.body, muted(t('滚动一格呼出，左键确认。', 'Scroll one step to open, then click to confirm.')))
            elif c.get('mouse_button'):
                gesture = ('double' if c.get('mouse_gesture') == 'double' else
                           'release' if c.get('mouse_release') else
                           'click' if c.get('mouse_hold_click') else 'hold')
                items = [('hold', t('长按后松手留盘，左键确认', 'Hold, release, then click')),
                         ('release', t('持续按住，指向后松手执行', 'Hold, point and release to run')),
                         ('double', t('双击留盘，左键确认', 'Double-click to open, click to run'))]
                if c.get('mouse_button') != 5:
                    items.append(('click', t('持续按住，左键确认', 'Hold and click to run')))
                add(self.body, setting(t('操作方式', 'Gesture'), Combo(items, gesture, self.gesture, 350)))
        if keys:
            add(self.body, add(card(), chip('Ctrl + Alt + Space'),
                muted(t('在其他应用中呼出圆盘。无需改键或写入设备。',
                        'Open a wheel in another app. No device remapping is required.'))))

    def devices(self, mode):
        self.cfg.update(mouse_enabled=bool(mode & 1), keyboard_enabled=bool(mode & 2))
        if mode & 1 and not self.cfg.get('mouse_button'):
            self.cfg.update(mouse_button=2, mouse_mods=0)
        self.render()

    def gesture(self, mode):
        if mode=='double':self.cfg.pop('mouse_passthrough',None)
        self.cfg.update(mouse_gesture='double' if mode == 'double' else 'hold',
                        mouse_release=mode == 'release', mouse_hold_click=mode == 'click')

    def apps(self):
        t, c = self.t, self.cfg
        add(self.body, lab(t('让圆盘跟随应用', 'Match wheels to your apps'), 24, 'text', True),
            muted(t('未配置的应用使用全局默认盘。稍后可在「应用管理」中调整。',
                    'Other apps use your global wheel. You can edit assignments in Apps later.')),
            setting(t('根据前台应用切换', 'Switch with the foreground app'),
                    Switch(c['global_follow'], self.follow)))
        if not c['global_follow']:
            return
        options = add(card(gap=8), lab(t('推荐应用', 'Suggested apps'), 15, 'text', True))
        for app, label in [('chrome','Chrome'), ('msedge','Microsoft Edge'), ('code','VS Code'),
                           ('codex','Codex'), ('chatgpt','ChatGPT'), ('notepad',t('记事本','Notepad')),
                           ('explorer',t('文件资源管理器','File Explorer'))]:
            exists = app in c['rules']
            index = model.app_wheels(c, app)[0] if exists else pf.APPS[app]
            selected = app not in self.omit if exists else app in self.extra
            switch = None if exists and not self.fresh else Switch(selected, lambda on, a=app: self.include(a,on))
            if switch:
                switch.setAccessibleName(label)
            add(options, add(row(), lab(label), 1, chip(tr(model.title(c, index))), switch))
        add(self.body, options)
        if not self.fresh:
            add(self.body, muted(t('已有的关联会保留。可用开关添加其他应用。',
                 'Existing assignments are kept. Use the switches to add other apps.')))

    def follow(self, on):
        self.cfg['global_follow'] = on
        self.render()

    def include(self, app, on):
        if app in self.cfg['rules']:
            if self.fresh:
                (self.omit.discard if on else self.omit.add)(app)
        else:
            (self.extra.add if on else self.extra.discard)(app)

    def candidate(self):
        c = deepcopy(self.cfg)
        if c['global_follow']:
            for app in sorted(self.omit):
                model.remove_app(c, app)
            for app in sorted(self.extra):
                model.add_app(c, app, pf.APPS[app])
        return pf.validate(c)

    def practice(self):
        t, c = self.t, self.candidate()
        apps = [(model.GLOBAL, t('全局默认', 'Global'))]
        if c['global_follow']:
            apps.extend((a, c['app_labels'].get(a) or a) for a in sorted(c['rules']))
        if self.app not in dict(apps):
            self.app = model.GLOBAL
        device = 'mouse' if c['mouse_enabled'] else 'keyboard'
        index = model.active_wheels(c, self.app, device)[0]
        self.wheel = Practice(c, index)
        self.feedback = lab(t('等待选择', 'Try a sector'), 17, 'accent', True, wrap=True)
        self.wheel.tried.connect(self.feedback.setText)
        notes = add(col(gap=14), chip(t('模拟练习', 'Practice only')),
                    lab(t('试试你的圆盘', 'Try your wheel'), 22, 'text', True),
                    muted(t('在圆心试用鼠标手势，或点选扇区、按数字键。这里只显示动作名，不执行操作。',
                            'Try a gesture from the center, click a sector or press a number. No action will run.')),
                    Combo(apps, self.app, self.preview), self.feedback, line())
        if c['mouse_enabled']:
            add(notes, lab(pm.describe_input(c['mouse_button'], c.get('mouse_mods',0), c['language']), 14, 'text', True))
            if c['mouse_button'] in pm.WHEELS:
                hint = t('滚动呼出，左键确认','Scroll to open, click to run')
            elif c.get('mouse_gesture') == 'double':
                hint = t('双击呼出，左键确认','Double-click to open, click to run')
            else:
                hint = str(c.get('mouse_hold_ms',400)) + ' ms · ' + (
                    t('松手执行','Release to run') if c.get('mouse_release') else
                    t('按住时左键确认','Click while holding') if c.get('mouse_hold_click') else
                    t('松手留盘，左键确认','Release, then click'))
            add(notes, muted(hint))
        if c['keyboard_enabled']:
            add(notes, lab('Ctrl + Alt + Space'))
        notes.setFixedWidth(260)
        self.wheel.setMinimumSize(320, 340)
        add(self.body, add(row(gap=15), (self.wheel, 1), notes))
        self.wheel.setFocus()

    def preview(self, app):
        self.app = app
        self.render()

    def skip(self):
        if self.fresh:
            self.commit(self.host.cfg)
        else:
            self.reject()

    def advance(self):
        c, t = self.cfg, self.t
        if not c['mouse_enabled'] and not c['keyboard_enabled']:
            return self.toast(t('请先选择一种输入方式。','Choose an input method first.'))
        if c['mouse_enabled']:
            if not c.get('mouse_button'):
                return self.toast(t('请选择呼出按键。','Choose a trigger.'))
            if c['mouse_button'] in pm.WHEELS and (not c['wheel_enabled'] or c['mouse_wheel']=='off'):
                return self.toast(t('滚轮已关闭，请选择其他按键。','Scrolling is off. Choose another button.'))
        if self.step < 2:
            self.move_step(1)
        else:
            self.commit(self.candidate())

    def commit(self, cfg):
        d = self.host.draft
        if not self.fresh and cfg == d.cfg:
            self.reject()
            return
        try:
            saved = d.save(cfg)
        except (ValueError, TypeError, OSError) as exc:
            self.toast(str(exc))
            return
        d.cfg = saved
        d.undo.clear()
        d.redo.clear()
        self.accept()
