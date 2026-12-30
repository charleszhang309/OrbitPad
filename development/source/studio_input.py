"""Device and wheel settings for OrbitPad Studio. All edits go through the host."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QSlider, QSpinBox, QSizePolicy

import pad_mouse as pm
import pad_profiles as pf
import studio_schema as schema
from studio_ui import (Combo, IconBox, Segment, Switch, add, btn, card, chip, clear, col, field,
                       lab, line, muted, row, section, setting, title, tr)


def _name(widget, key, label):
    widget.setObjectName(key)
    widget.setAccessibleName(tr(label))
    return widget


def _save(w, refresh=True, **values):
    return w.change(lambda: w.cfg.update(values), refresh=refresh)


def _switch(w, key, label, default=False, refresh=True):
    return _name(Switch(w.cfg.get(key, default), lambda on: _save(w, refresh, **{key: on})), key, label)


def _master(w, key, symbol, label, hint):
    toggle = _name(Switch(w.cfg[key], lambda on: w.master(key, on)), key, label)
    return add(card(), add(row(gap=12), IconBox(symbol, 40), (section(label, hint), 1), toggle))


def _notice(text):
    return lab(text, 12, 'danger', wrap=True)


def _bind(w, button, mods):
    values = dict(mouse_button=button, mouse_mods=mods if button else 0)
    message = ''
    if (button == 5 or button in pm.WHEELS) and not mods:
        values['mouse_mods'] = 1
        message = '已加上 Ctrl，保留日常点击和滚动。'
    if button == 5 and w.cfg.get('mouse_hold_click'):
        values.update(mouse_hold_click=False, mouse_release=True)
        message = '按住左键时已改为松手执行。'
    if _save(w, **values) and message:
        w.toast(tr(message))


def _gesture(cfg):
    if cfg.get('mouse_gesture') == 'double':
        return 'double'
    return 'held' if cfg.get('mouse_release') or cfg.get('mouse_hold_click') else 'hold'


def _set_gesture(w, mode):
    click = mode == 'held' and w.cfg.get('mouse_button') != 5 and not w.cfg.get('mouse_release')
    _save(w, mouse_gesture='double' if mode == 'double' else 'hold',
          mouse_hold_click=click, mouse_release=mode == 'held' and not click)


class _Spin(QSpinBox):
    def wheelEvent(self, event):
        event.ignore()


class _Slider(QSlider):
    def wheelEvent(self, event):
        event.ignore()


def _duration(w, double):
    key, default, limit, label = (('mouse_double_ms', 350, 700, '双击间隔') if double
                                  else ('mouse_hold_ms', 400, 1500, '长按时间'))
    spin = _name(_Spin(), key, label)
    spin.setFixedSize(96, 37)
    spin.setButtonSymbols(QSpinBox.NoButtons)
    spin.setAlignment(Qt.AlignCenter)
    spin.setSuffix(' ms')
    spin.setKeyboardTracking(False)
    slider = _name(_Slider(Qt.Horizontal), key + '_slider', label)
    slider.setFixedWidth(174)
    for widget in (spin, slider):
        widget.setRange(150, limit)
        widget.setSingleStep(25)
        widget.setValue(w.cfg.get(key, default))

    def commit():
        if slider.value() != w.cfg.get(key, default):
            _save(w, False, **{key: slider.value()})

    def preview(value):
        spin.setValue(value)
        if not slider.isSliderDown():
            commit()

    spin.valueChanged.connect(slider.setValue)
    slider.valueChanged.connect(preview)
    slider.sliderReleased.connect(commit)
    return setting(label, add(row(gap=14), slider, spin))


def _binding(w):
    cfg = w.cfg
    button, mods = cfg.get('mouse_button', 0), cfg.get('mouse_mods', 0)
    language = cfg.get('language', 'zh')
    labels = pm.BUTTONS_EN if language == 'en' else pm.BUTTONS
    recorder = _name(pm.make_recorder(w, lambda b, m: _bind(w, b, m), language), 'record_mouse', '录入按键')
    recorder.setFixedSize(156, 37)
    recorder.setCursor(Qt.PointingHandCursor)
    picker = _name(Combo(list(labels.items()), button, lambda b: _bind(w, b, mods), 193),
                   'mouse_button', '鼠标输入')
    group = add(row(gap=6), picker, recorder, 1)

    def toggle(flag, control):
        mask = mods ^ flag
        if (button == 5 or button in pm.WHEELS) and not mask:
            control.setChecked(True)
            w.toast(tr('左键和滚轮方向需搭配 Ctrl、Shift 或 Alt'))
            return
        _bind(w, button, mask)

    for flag, label in pm.MODIFIERS:
        b = btn(label, kind='active' if mods & flag else '', width=68)
        b.setCheckable(True)
        b.setChecked(bool(mods & flag))
        b.clicked.connect(lambda _, obj=b, f=flag: toggle(f, obj))
        b.setEnabled(bool(button))
        add(group, _name(b, 'modifier_' + label, label))

    body = add(card(), add(row(), title('呼出圆盘'), 1, chip(pm.describe_input(button, mods, language))),
               group, muted('点击录入后，在按钮上按键或滚动。可同时按修饰键，Esc 取消。'))
    if not button:
        add(body, _notice('请选择一个呼出按键。'))
    elif button in pm.WHEELS and (not cfg['wheel_enabled'] or cfg['mouse_wheel'] == 'off'):
        add(body, _notice('滚轮控制已关闭。请在滚轮设置中启用鼠标滚轮。'))
    elif button == 4 and not mods:
        add(body, _notice('单击右键将无法打开系统菜单，建议加上修饰键。'))
    elif button == 3 and not mods:
        add(body, _notice('绑定后，中键单击不再执行原操作。'))
    elif button in (1, 2) and not mods:
        add(body, muted('单击所选侧键不再前进或后退。'))
    elif mods:
        add(body, muted('呼出后松开修饰键，再选择动作。'))
    return body


def mouse(w):
    cfg = w.cfg
    button = cfg.get('mouse_button', 0)
    body = add(col(gap=14), _master(w, 'mouse_enabled', 'mouse', '启用鼠标',
               '总开关立即生效。相同的鼠标输入共用一套设置。'), _binding(w))
    if not button:
        return add(body, 1)
    if button in pm.WHEELS:
        return add(body, add(card(), section('滚动呼出', '滚动一格即可打开圆盘。左键确认，右键或 Esc 取消。')), 1)
    mode = _gesture(cfg)
    control = Segment([('hold', '长按留盘'), ('held', '持续按住'), ('double', '双击留盘')],
                      mode, lambda value: _set_gesture(w, value))
    control.setAccessibleName(tr('打开方式'))
    settings = add(card(), title('打开方式'), control, _duration(w, mode == 'double'), line())
    if mode == 'held':
        click = bool(cfg.get('mouse_hold_click') and not cfg.get('mouse_release'))
        switch = _name(Switch(click, lambda on: _save(w, mouse_hold_click=on, mouse_release=not on)),
                       'mouse_hold_click', '需要左键确认')
        switch.setEnabled(button != 5)
        hint = ('按住时单击左键执行，直接松开取消。' if click else
                '移出外圈仍可按方向选择。松开执行，回到圆心松开取消。')
        add(settings, setting('需要左键确认', switch, hint))
        if button == 5:
            add(settings, muted('按住左键时仅支持松开执行。'))
    else:
        add(settings, section('左键确认', '松手后圆盘保持打开。单击左键执行，右键或 Esc 取消。'))
    return add(body, settings, 1)


def _input_mode(w):
    cfg = w.cfg
    follow = cfg.get('follow', False)
    body = add(card(), setting('按应用切换输入模式', _switch(w, 'follow', '按应用切换输入模式'),
                               '为不同应用分别选择数字输入或独立宏。未配置的应用使用数字输入。'))
    modes = [(False, '数字输入'), (True, '独立宏')]
    if follow:
        apps = [('', '选择应用'), (schema.GLOBAL, 'Windows 桌面')] + [(app, app + '.exe') for app in sorted(cfg['rules']) if app != schema.GLOBAL]
        app = w.app if w.app in cfg['rules'] else ''
        select = _name(Combo(apps, app, width=240), 'keyboard_app', '选择应用')
        mode = _name(Combo(modes, width=151), 'app_mode', '输入模式')

        def load():
            name = select.currentData()
            mode.setEnabled(bool(name))
            mode.setCurrentIndex(int(bool(w.cfg.get('desktop_macro', False) if name == schema.GLOBAL else w.cfg['rules'].get(name, [False])[0])))

        def save():
            name = select.currentData()
            value = mode.currentData()
            if not name or not w.change(lambda: pf.set_mode(w.cfg, name, value), refresh=False):
                load()

        load()
        select.activated.connect(load)
        mode.activated.connect(save)
        add(body, setting('应用输入模式', add(row(), select, mode)))
    else:
        switch = Segment(modes, cfg.get('macro', False), lambda value: _save(w, macro=value))
        switch.setFixedWidth(294)
        add(body, setting('全局输入模式', switch))
        add(body, line(), setting('宏布局跟随应用', _switch(w, 'auto', '宏布局跟随应用', True),
                                  '关闭后，所有应用共用所选布局。'))
        if not cfg.get('auto', True):
            names = [(i, schema.title(cfg, i)) for i in range(len(cfg['layers']))]
            select = Combo(names, cfg['layer'], lambda i: _save(w, False, layer=i), 240)
            add(body, setting('宏布局', _name(select, 'layer', '宏布局')))
    return body


def keyboard(w):
    cfg = w.cfg
    master = _master(w, 'keyboard_enabled', 'keyboard', '启用键盘',
                     '立即启用键盘快捷键，并在圆盘设计右侧显示键盘布局编辑器。')
    modes = _input_mode(w)

    def edit_layout():
        app = modes.findChild(Combo, 'keyboard_app')
        if app is not None and app.currentData():
            w.app = app.currentData()
            w.idx = schema.app_wheels(w.cfg, w.app, 'keyboard')[0]
        w.layout_open = w.direct = True
        w.go('design')

    key = cfg.get('mode_key', 'Pause')
    options = [('Pause', 'Pause'), ('Scroll', 'Scroll Lock'), ('Print', 'Print Screen'), ('Off', '不使用')]
    mode = _name(Combo(options, key, lambda value: _save(w, mode_key=value), 193), 'mode_key', '模式切换键')
    actions = add(card(), setting('单按 Fn 呼出', _switch(w, 'single', '单按 Fn 呼出', True, False),
                                  '适用于映射到 F13 的 Fn 键。也可按 Ctrl + Alt + 空格呼出。'),
                  line(), setting('模式切换键', mode, '关盘时点按或长按，切换数字输入与独立宏。盘内可长按 5 切换。'))
    if key in ('Scroll', 'Print'):
        add(actions, _notice('系统仍会响应原键，可能触发滚动锁定或截图。'))
    edit = btn('前往圆盘设计', edit_layout, 'panel-right')
    edit.setEnabled(bool(cfg['keyboard_enabled']))
    add(actions, line(), setting('键盘布局', edit, '在右侧编辑器中设置 1–9 的独立动作。'))
    return add(col(gap=14), master, modes, actions, 1)


_PRESETS = {
    '系统音量': ('音量', '音量'),
    '切换标签页': ('Ctrl+Shift+Tab', 'Ctrl+Tab'),
    '页面滚动': ('Up', 'Down'),
    '页面缩放': ('Ctrl+=', 'Ctrl+-'),
    'Photoshop 笔刷': (']', '['),
    'Premiere 时间轴': ('Right', 'Left'),
    '禁用': ('禁用', '禁用'),
}


def _wheel_key(text):
    value = text.strip()
    for key, english in (('音量', 'volume'), ('禁用', 'disabled')):
        if value.casefold() in (tr(key).casefold(), english):
            return key
    return pf.wheel_key(value)


def _rule_label(text):
    obj = lab(text, 13, translate=False)
    obj.setToolTip(text)
    obj.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
    return obj


def _wheel_rules(w):
    body = add(card(), section('应用滚轮规则', '仅用于圆盘关闭时的键盘滚轮。未设置的应用默认调节系统音量。'))
    app = _name(Combo([]), 'wheel_app', '选择应用')
    app.setEditable(True)
    app.setInsertPolicy(app.InsertPolicy.NoInsert)
    app.lineEdit().setStyleSheet('border:none; padding:0; background:transparent;')
    app.lineEdit().setPlaceholderText(tr('选择应用或输入程序名'))
    app.completer().setCaseSensitivity(Qt.CaseInsensitive)
    preset = _name(Combo([('', '选择预设')] + [(key, key) for key in _PRESETS], '', width=208),
                   'wheel_preset', '选择预设')
    up = _name(field('', '快捷键'), 'wheel_up', '向上滚动')
    down = _name(field('', '快捷键'), 'wheel_down', '向下滚动')
    error = _name(_notice(''), 'wheel_error', '规则错误')
    error.hide()
    items = col(gap=8)

    def fill(pair):
        up.setText(tr(pair[0]))
        down.setText(tr(pair[1]))
        key = next((name for name, actions in _PRESETS.items() if actions == tuple(pair)), '')
        preset.setCurrentIndex(preset.findData(key))
        error.hide()

    def choose(name):
        if name:
            app.setEditText(name + '.exe')
        else:
            app.setCurrentIndex(-1)
            app.clearEditText()
        fill(w.cfg['wheels'].get(name, _PRESETS['系统音量']))

    def browse():
        path, _ = QFileDialog.getOpenFileName(w, tr('选择应用'), '', tr('应用程序 (*.exe)'))
        if path:
            choose(Path(path).stem.lower())

    def apply():
        try:
            name = pf.app_id(app.currentText())
            if name == schema.GLOBAL:
                raise ValueError('请选择具体应用')
            pair = [_wheel_key(up.text()), _wheel_key(down.text())]
        except ValueError as exc:
            error.setText(tr(str(exc)))
            error.show()
            return

        def update():
            if pair == ['音量', '音量']:
                w.cfg['wheels'].pop(name, None)
            else:
                w.cfg['wheels'][name] = pair

        if w.change(update, refresh=False):
            render(name)
            w.toast(tr('滚轮规则已更新，保存并应用后生效。'))

    def remove(name):
        current = app.currentText().strip().lower().removesuffix('.exe')
        pending = app.currentText(), up.text(), down.text()
        if w.change(lambda: w.cfg['wheels'].pop(name, None), refresh=False):
            render('' if current == name else current)
            if current != name:
                app.setEditText(pending[0])
                fill(pending[1:])

    def render(name):
        clear(items.layout())
        rules = w.cfg['wheels']
        apps = set(w.cfg['rules']) | set(rules) | {name, w.app, 'photoshop', 'adobe premiere pro'}
        app.clear()
        app.addItems([x + '.exe' for x in sorted(apps - {'', schema.GLOBAL})])
        choose(name)
        for key, pair in sorted(rules.items()):
            edit = btn('', lambda k=key: choose(k), 'edit', 'ghost', '编辑规则', 34)
            delete = btn('', lambda k=key: remove(k), 'trash', 'ghost', '删除规则', 34)
            edit.setAccessibleName(tr('编辑规则') + ' ' + key)
            delete.setAccessibleName(tr('删除规则') + ' ' + key)
            add(items, line(), add(row(), (_rule_label(key + '.exe'), 3),
                                   (_rule_label('↑  ' + tr(pair[0])), 2),
                                   (_rule_label('↓  ' + tr(pair[1])), 2), edit, delete))

    app.activated.connect(lambda: choose(app.currentText().strip().lower().removesuffix('.exe')))
    preset.activated.connect(lambda: fill(_PRESETS[preset.currentData()]) if preset.currentData() else None)
    for edit in (up, down):
        edit.textEdited.connect(lambda _: preset.setCurrentIndex(0))
        edit.returnPressed.connect(apply)
    browse_button = btn('', browse, 'folder-open', 'ghost', '选择应用', 37)
    apply_button = _name(btn('更新规则', apply, 'check', 'primary', height=37), 'apply_wheel', '更新规则')
    add(body, add(row(), (app, 1), browse_button, preset, apply_button),
        add(row(), lab('向上滚动', 13, 'muted'), (up, 1), lab('向下滚动', 13, 'muted'), (down, 1)),
        muted('可填写快捷键、音量或禁用。选好后点击「更新规则」。'), error, items)
    render('' if w.app == schema.GLOBAL else w.app)
    return body


def _wheel_behavior(w, prefix, label):
    key = prefix + '_wheel'
    direction = 'wheel_direction' if prefix == 'mouse' else 'encoder_direction'
    reverse = _name(Switch(w.cfg[direction] == -1,
                           lambda on: _save(w, False, **{direction: -1 if on else 1})), direction, '反向')
    reverse.setEnabled(w.cfg[key] != 'off')

    def choose(mode):
        if _save(w, False, **{key: mode}):
            reverse.setEnabled(mode != 'off')

    options = [('page', '切换圆盘'), ('select', '选择扇区'), ('off', '不使用')]
    action = _name(Combo(options, w.cfg[key], choose, 192), key, label)
    return setting(label, add(row(gap=12), action, lab('反向', 13, 'muted'), reverse))


def wheel(w):
    enabled = _switch(w, 'wheel_enabled', '启用滚轮控制', True, False)
    master = add(card(), add(row(gap=12), IconBox('rotate-cw', 40),
                 (section('启用滚轮控制', '关闭后保留自定义规则，鼠标恢复普通滚动。'), 1), enabled), line(),
                 setting('实时音量刻度环', _switch(w, 'meter', '实时音量刻度环', True, False),
                         '键盘滚轮调节系统音量时显示。'))
    behavior = add(card(), title('圆盘打开时'), _wheel_behavior(w, 'mouse', '鼠标滚轮'),
                   _wheel_behavior(w, 'encoder', '键盘滚轮'))
    return add(col(gap=14), master, behavior, _wheel_rules(w), 1)
