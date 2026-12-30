"""VIA layout editor. Only explicit commands enter the USB worker."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import math
from pathlib import Path
import re

from shiboken6 import isValid

import pad_devices as dev
import pad_via as via
from studio_ui import (Qt, QRectF, QTimer, QColor, QPainter, QPen, QWidget, QVBoxLayout,
                       QSizePolicy, QFileDialog, QToolTip, QPlainTextEdit, Combo, Form,
                       IconBox, tr, lab, title, muted, btn, col, row, add, card, line,
                       chip, fit_text, draw_icon, color, confirm)


_usb = ThreadPoolExecutor(max_workers=1, thread_name_prefix='OrbitPad-VIA')
_KINE = (0x36B0, 0x3124)
_ID = re.compile(r'[0-9a-f]{64}')


def _layout(profile):
    """Check previously saved layouts too. No coordinates are accepted from UI fields."""
    p = {k: deepcopy(profile[k]) for k in ('name', 'vid', 'pid', 'rows', 'cols', 'keys', 'encoders')}
    if (not isinstance(p['name'], str) or not 1 <= len(p['name']) <= 96
            or not all(type(p[k]) is int for k in ('vid', 'pid', 'rows', 'cols'))
            or not (0 < p['vid'] <= 65535 and 0 <= p['pid'] <= 65535)
            or not (0 < p['rows'] <= 64 and 0 < p['cols'] <= 64)
            or not isinstance(p['keys'], list) or not 1 <= len(p['keys']) <= 256
            or not isinstance(p['encoders'], list) or len(set(p['encoders'])) != len(p['encoders'])
            or any(not re.fullmatch(r'e(?:[0-9]|1[0-5])', e) for e in p['encoders'])):
        raise ValueError('布局数据无效')
    used = set()
    for key in p['keys']:
        if (not all(math.isfinite(key[k]) for k in ('x', 'y', 'w', 'h'))
                or not (.01 <= key['w'] <= 16 and .01 <= key['h'] <= 16)
                or abs(key['x']) > 8192 or abs(key['y']) > 8192
                or not isinstance(key['label'], str) or type(key['switch']) is not bool):
            raise ValueError('键位几何范围无效')
        if key['switch']:
            pos = dev.pos(key)
            if not re.fullmatch(r'\d+,\d+', pos):
                raise ValueError('缺少矩阵坐标')
            r, c = map(int, pos.split(','))
            if r >= p['rows'] or c >= p['cols'] or (r, c) in used or pos != f'{r},{c}':
                raise ValueError('矩阵坐标越界或重复')
            used.add((r, c))
    if not used:
        raise ValueError('没有可用按键')
    return p


def _ident(layout):
    return f"{layout['vid']:04X}:{layout['pid']:04X}"


def _simulated(layout, roles):
    """A synthetic, single-layer map. Never retained as a USB snapshot."""
    codes = {'0,' + dev.pos(key): 4 for key in layout['keys'] if key['switch']}
    for index, role in roles.items():
        codes['0,' + dev.pos(layout['keys'][index])] = next(
            (k for k, name in dev.NAV.items() if name == role), 4)
    codes.update({f'0,{e},{d}': 0 for e in layout['encoders'] for d in (0, 1)})
    return {'layers': 1, 'map': codes}


def _record(layout, uid):
    """None is absent, False is a mismatched or damaged record. Both prohibit restore."""
    if not _ID.fullmatch(uid):
        return False
    try:
        file = dev.folder() / (uid + '.json')
        if not file.exists():
            return None
        record = json.loads(file.read_text('utf8'))
        if record['device'] != uid or record['layout'] != layout:
            return False
        plan = record['plan']
        roles = {int(i): role for i, role in plan['roles'].items()}
        if dev.compile_plan(layout, roles, record['before'], plan['gesture'],
                            plan['wheel'], plan['layer']) != plan:
            return False
        return record
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError, RecursionError):
        return False


def _backups():
    """Explicit local recovery, including interrupted operations. No HID enumeration."""
    layouts = {}
    for file in dev.folder().glob('*.json'):
        if not _ID.fullmatch(file.stem):
            continue
        try:
            data = json.loads(file.read_text('utf8'))
            layout = _layout(data['layout'])
            if data['device'] == file.stem:
                layouts.setdefault(_ident(layout), layout)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError, RecursionError):
            continue
    return layouts


def _scan(layout):
    return {d['id']: _record(layout, d['id']) for d in dev.endpoints(layout)
            if _ID.fullmatch(d['id'])}


def _label(code):
    if code in dev.LABEL:
        return dev.LABEL[code]
    if 104 <= code <= 115:
        return 'F' + str(code - 91)
    if 4 <= code <= 39:
        return chr(dev.VK[code])
    return f'{code:04X}'


def _reason(error):
    text = str(error)
    prefix = '操作失败，已校验回退 · '
    if text.startswith(prefix):
        return tr('操作失败，已校验回退 · {reason}').format(reason=_reason(text[len(prefix):]))
    if text.startswith('键位读回失败 '):
        return tr('键位读回失败 {addr}').format(addr=text.split(' ', 1)[1])
    if text.endswith(' 是特殊键或层键，请换键'):
        return tr('{pos} 是特殊键或层键，请换键').format(pos=text.split(' ', 1)[0])
    return tr(text)


class _Board(QWidget):
    """Render actual VIA geometry, keeping hit testing on exactly the same rectangles."""
    def __init__(self, page):
        super().__init__()
        self.page = page
        self.hover = -1
        self.dragging = False
        self.setMouseTracking(True)
        self.setFixedHeight(218)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setAccessibleName(tr('VIA 布局'))

    def cells(self):
        if not self.page.layout_data:
            return []
        keys = self.page.layout_data['keys']
        x0, y0 = min(k['x'] for k in keys), min(k['y'] for k in keys)
        width = max(k['x'] + k['w'] for k in keys) - x0
        height = max(k['y'] + k['h'] for k in keys) - y0
        scale = max(.001, min((self.width() - 32) / width, (self.height() - 24) / height, 78))
        left, top = (self.width() - width * scale) / 2, (self.height() - height * scale) / 2
        gap = min(2.5, scale / 15)
        return [QRectF(left + (k['x'] - x0) * scale + gap, top + (k['y'] - y0) * scale + gap,
                       max(1, scale * k['w'] - 2 * gap), max(1, scale * k['h'] - 2 * gap)) for k in keys]

    def paintEvent(self, event):
        with QPainter(self) as p:
            p.setRenderHint(QPainter.Antialiasing)
            bounds = QRectF(self.rect()).adjusted(1, 1, -1, -1)
            p.setPen(QPen(QColor(color('accent' if self.dragging else 'line')), 1.5,
                          Qt.DashLine if self.dragging or not self.page.layout_data else Qt.SolidLine))
            p.setBrush(QColor(color('canvas')))
            p.drawRoundedRect(bounds, 11, 11)
            p.setPen(QPen(QColor(color('dot')), 1.7, Qt.SolidLine, Qt.RoundCap))
            for x in range(15, self.width() - 12, 18):
                for y in range(15, self.height() - 12, 18):
                    p.drawPoint(x, y)
            if self.dragging or not self.page.layout_data:
                draw_icon(p, 'file-input' if self.dragging else 'keyboard', self.width()/2, 68, 'accent', 38)
                fit_text(p, tr('松开以导入 JSON' if self.dragging else '拖入 VIA 定义文件'),
                         QRectF(12, 96, self.width()-24, 29), 'text', 17, True)
                fit_text(p, tr('点击浏览文件，支持 1.5 MB 以内的 JSON'),
                         QRectF(12, 130, self.width()-24, 22), 'muted', 13)
                return
            codes = self.page.base()
            for i, rect in enumerate(self.cells()):
                key = self.page.layout_data['keys'][i]
                role = self.page.roles.get(i)
                accent = 'accent' if role == '启动' else 'blue' if role else 'muted'
                fill = 'hover' if self.hover == i else 'accent_bg' if role == '启动' else 'raised'
                p.setPen(QPen(QColor(color(accent if role or self.hover == i else 'line')), 1.2))
                p.setBrush(QColor(color(fill)))
                radius = min(8, rect.width() / 5, rect.height() / 5)
                if key['switch']:
                    p.drawRoundedRect(rect, radius, radius)
                else:
                    p.drawEllipse(rect)
                code = codes.get(dev.pos(key)) if key['switch'] else None
                label = _label(code) if code is not None else key['label']
                size = max(9, min(14, int(rect.height() * .33)))
                if role == '启动' and rect.width() < 55:
                    draw_icon(p, 'circle-play', rect.center().x(), rect.center().y(), 'accent',
                              max(8, min(18, int(rect.width() - 3))))
                elif role and rect.height() >= 41:
                    upper = QRectF(rect.x(), rect.center().y() - 17, rect.width(), 19)
                    fit_text(p, tr(role), upper, accent, size, True)
                    fit_text(p, label, upper.translated(0, 17), 'muted', 11)
                else:
                    fit_text(p, tr(role) if role else label, rect, accent, size, bool(role))

    def hit(self, point):
        return next((i for i, rect in enumerate(self.cells()) if rect.contains(point)), -1)

    def mouseMoveEvent(self, event):
        i = self.hit(event.position())
        if self.hover != i:
            self.hover = i
            self.setCursor(Qt.PointingHandCursor if i >= 0 or not self.page.layout_data else Qt.ArrowCursor)
            self.update()
            if i >= 0:
                key = self.page.layout_data['keys'][i]
                text = key['label'] + '  ·  ' + tr(self.page.roles.get(i, '保留原键'))
                QToolTip.showText(event.globalPosition().toPoint(), text, self)
            else:
                QToolTip.hideText()

    def leaveEvent(self, event):
        self.hover = -1
        self.update()

    def mouseReleaseEvent(self, event):
        if not self.page.layout_data:
            if event.button() == Qt.LeftButton:
                self.page.browse()
            return
        i = self.hit(event.position())
        if i >= 0 and event.button() in (Qt.LeftButton, Qt.RightButton):
            self.page.select(i, event.button() == Qt.RightButton)


def _field(name, widget):
    return add(col(gap=5), lab(name, 12, 'muted'), widget)


def _fill(combo, options, current=None):
    combo.clear()
    for value, text in options:
        combo.addItem(text, value)
    index = combo.findData(current)
    if index >= 0:
        combo.setCurrentIndex(index)


class _Devices(QWidget):
    def __init__(self, w):
        super().__init__()
        self.w = w
        if not isinstance(getattr(w, 'via_state', None), dict):
            w.via_state = {}
        self.state = w.via_state
        self.profiles = deepcopy(w.cfg.get('via', {}))
        self.key = None
        self.layout_data = None
        self.roles = {}
        self.targets = {}
        self.snapshot = self.read_uid = None
        self.setAcceptDrops(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        main = card(17, 10)
        self.choices = Combo([], callback=self.load)
        self.choices.setPlaceholderText(tr('选择设备定义'))
        self.badge = chip('离线模拟')
        self.board = _Board(self)
        self.info = muted('使用演示布局了解启动键和导航，也可以导入自己的 VIA 定义。')
        self.tool = Combo([(0, '选择启动键'), (1, '编辑选区'), (2, '指定功能')], 0)
        self.role = Combo([('', '保留原键')] + [(r, r) for r in dev.ROLES],
                          '', lambda _: self.tool.setCurrentIndex(2))
        self.gesture = Combo(list(enumerate(dev.GESTURES)), 0, lambda _: self.store())
        self.layer = Combo([(0, tr('层 {n}').format(n=0))], 0, lambda _: self.change_layer())
        self.encoder = Combo([('', '保留原旋钮')], '', self.change_encoder)
        self.edit = col(gap=10)
        add(self.edit, add(row(), (self.tool, 1), (self.role, 1),
                           btn('推荐', self.recommend, 'spark'), btn('清空选区', self.clear_roles, 'eraser')),
            add(row(), (_field('启动方式', self.gesture), 1), (_field('键位层', self.layer), 1),
                (_field('旋钮', self.encoder), 1)))
        self.hint = muted('')
        self.simulate = btn('模拟预览', self.preview_demo, 'eye')
        add(main, add(row(), (self.choices, 1), btn('演示布局', self.demo, 'circle-play'),
                      btn('导入 JSON', self.browse, 'file-input', 'primary')),
            add(row(), self.badge, (self.info, 1)), self.board, self.edit,
            add(row(), (self.hint, 1), self.simulate))
        self.usb = card(17, 10)
        self.check = btn('检查设备', self.scan, 'refresh')
        self.devices = Combo([], callback=self.select_target)
        self.read = btn('读取键位', self.read_device, 'download')
        self.restore = btn('恢复原键位', self.restore_device, 'rotate-ccw')
        self.apply = btn('预览写入', self.preview_device, 'shield-check', 'primary')
        self.status = muted('')
        add(self.usb, add(row(), IconBox('usb'), title('USB 实机'), 1,
                          btn('查找备份', self.find_backups, 'archive', 'ghost'), self.check),
            self.status, line(),
            add(row(), (self.devices, 1), self.read, self.restore, self.apply))
        layout.addWidget(main)
        layout.addWidget(self.usb)
        layout.addStretch(1)
        selected = self.state.get('id')
        self.load(selected if selected in self.profiles else next(iter(self.profiles), None))

    def say(self, msg, alert=False):
        self.status.setText(msg)
        if alert:
            self.w.toast(msg)

    def save_draft(self):
        """Keep the window's undo snapshots separate from the working layout."""
        if self.profiles == self.w.cfg.get('via', {}):
            return True
        def commit():
            self.w.cfg['via'] = deepcopy(self.profiles)
        if not hasattr(self.w, 'change'):
            commit()
            return True
        if self.w.change(commit, refresh=False):
            return True
        self.profiles = deepcopy(self.w.cfg.get('via', {}))
        self.load(self.key if self.key in self.profiles else next(iter(self.profiles), None))
        return False

    def load(self, key):
        if self.w.via_busy:
            return
        self.key = self.layout_data = None
        self.roles = {}
        self.tool.setCurrentIndex(0)
        self.role.setCurrentIndex(0)
        options = [(ident, 'OrbitPad   ·   3 × 4' if ident.startswith('demo-') else
                    f"{p.get('name', '?')}   ·   {ident}") for ident, p in self.profiles.items()
                   if isinstance(ident, str) and isinstance(p, dict)]
        _fill(self.choices, options or [('', tr('选择设备定义'))], key)
        self.choices.setEnabled(bool(options))
        error = None
        if key is not None:
            try:
                p = self.profiles[key]
                data = _layout(p)
                if key not in (_ident(data), 'demo-' + _ident(data)):
                    raise ValueError('布局与设备标识不符')
                roles = {int(i): r for i, r in p['roles'].items()} if 'roles' in p else dev.recommend(data)
                if any(i < 0 or i >= len(data['keys']) or not data['keys'][i]['switch']
                       or role not in dev.ROLES for i, role in roles.items()):
                    raise ValueError('无效选区')
                self.gesture.setCurrentIndex(int(p.get('gesture', 0)))
                _fill(self.encoder, [('', tr('保留原旋钮'))] +
                      [(e, tr('接管旋钮 {id}').format(id=e)) for e in data['encoders']],
                      p.get('selected_encoder',''))
                self.key = self.state['id'] = key
                self.layout_data, self.roles = data, roles
                self.state.setdefault('edited', {}).setdefault(key, roles != dev.recommend(data))
            except (ValueError, KeyError, TypeError, AttributeError, ArithmeticError):
                error = tr('布局无效，请重新导入定义文件。')
        self.edit.setVisible(bool(self.key))
        self.simulate.setVisible(bool(self.key))
        self.hint.setVisible(bool(self.key))
        self.check.setEnabled(self.can_scan())
        self.reset_devices()
        if error:
            self.say(error, True)

    def can_scan(self):
        p = self.layout_data
        return bool(p and not self.key.startswith('demo-') and p['pid'] and (p['vid'], p['pid']) != _KINE)

    def reset_devices(self):
        self.targets = {}
        _fill(self.devices, [('', tr('未检查设备'))])
        self.select_target('')

    def select_target(self, uid):
        self.snapshot = self.read_uid = None
        _fill(self.layer, [(0, tr('层 {n}').format(n=0))])
        record = self.targets.get(uid)
        self.devices.setEnabled(len(self.targets) > 1)
        self.read.setEnabled(bool(uid) and record is not False)
        self.restore.setEnabled(bool(record))
        self.apply.setEnabled(False)
        self.edit.setEnabled(record is None)
        self.simulate.setEnabled(record is None)
        if self.key:
            profile = self.profiles[self.key]
            self.roles = ({int(i): r for i, r in profile['roles'].items()}
                          if 'roles' in profile else dev.recommend(profile))
            self.gesture.setCurrentIndex(int(profile.get('gesture', 0)))
            self.encoder.setCurrentIndex(max(0, self.encoder.findData(self.profiles[self.key].get('selected_encoder',''))))
        if record is False:
            self.say(tr('备份与当前布局不匹配，已停用写入。请检查原设备及定义文件。'))
        elif record:
            plan = record['plan']
            self.roles = {int(i): r for i, r in plan['roles'].items()}
            self.gesture.setCurrentIndex(plan['gesture'])
            self.set_layers(record['before']['layers'], plan['layer'])
            self.encoder.setCurrentIndex(max(0, self.encoder.findData(plan['wheel'] or '')))
            self.say(tr('此设备已有配置，重新分配前请恢复原键位。' if record.get('active')
                        else '发现未完成的操作，请先恢复原键位。'))
        elif uid:
            self.say(tr('已匹配 USB 设备。读取全部键位后才能预览写入。'))
        elif self.key and not self.can_scan():
            self.say(tr('KINE 使用专用配置，通用向导不会覆盖。') if
                     (self.layout_data['vid'], self.layout_data['pid']) == _KINE
                     else tr('此布局仅用于模拟，不会连接 USB 设备。'))
        else:
            self.say(tr('导入与保存草稿不会写键盘。手动检查设备后可读取标准 VIA 12 / 13 的键位。'))
        self.redraw()

    def set_layers(self, count, current=0):
        _fill(self.layer, [(i, tr('层 {n}').format(n=i)) for i in range(count)], current)

    def base(self):
        if not self.snapshot:
            return {}
        prefix = str(self.layer.currentData()) + ','
        return {addr[len(prefix):]: code for addr, code in self.snapshot['map'].items() if addr.startswith(prefix)}

    def redraw(self):
        p = self.layout_data
        self.board.hover = -1
        self.board.update()
        self.badge.setText(tr('实机读回' if self.snapshot else '备份布局' if self.targets.get(self.devices.currentData())
                              else '离线模拟'))
        if not p:
            self.info.setText(tr('使用演示布局了解启动键和导航，也可以导入自己的 VIA 定义。'))
            return
        self.info.setText(tr('{rows} × {cols} 矩阵   ·   {keys} 个位置   ·   {enc} 个旋钮   ·   已选 {count} 键').format(
            rows=p['rows'], cols=p['cols'], keys=len(p['keys']), enc=len(p['encoders']), count=len(self.roles)))
        self.layer.setEnabled(self.layer.count() > 1)
        self.encoder.setEnabled(self.encoder.count() > 1)
        self.hint.setText(tr('点击分配启动键，右击移除。长按 + 换盘，长按 Enter 选盘。'
                             if len(p['keys']) <= 9 else
                             '点击分配启动键，右击移除。− / + 移动，Enter 确认，/ 和 * 换盘，0 选盘。'))

    def store(self):
        if not self.key or self.w.via_busy or not self.edit.isEnabled():
            return
        profile = self.profiles[self.key]
        profile['roles'] = {str(i): r for i, r in self.roles.items()}
        profile['gesture'] = self.gesture.currentIndex()
        profile['selected_encoder'] = self.encoder.currentData() or ''
        if self.save_draft():
            self.redraw()

    def select(self, i, remove=False):
        if not self.key or self.w.via_busy or not self.edit.isEnabled():
            return
        key = self.layout_data['keys'][i]
        if not key['switch']:
            self.w.toast(tr('请选择带实体开关的按键'))
            return
        if remove:
            role = None
        elif self.tool.currentIndex() == 0:
            role = '启动'
        elif self.tool.currentIndex() == 1:
            role = None if i in self.roles else next((r for r in '789456123' if r not in self.roles.values()), None)
            if not role and i not in self.roles:
                self.w.toast(tr('九个宏位已满，可用「指定功能」分配导航键。'))
                return
        else:
            role = self.role.currentData()
        old = self.roles.pop(i, None)
        if role:
            for j, other in list(self.roles.items()):
                if other == role:
                    self.roles.pop(j)
                    if old:
                        self.roles[j] = old
            self.roles[i] = role
        self.state.setdefault('edited', {})[self.key] = True
        self.store()
        if role == '启动':
            self.w.toast(tr('已选择启动键。双击间隔 320 ms，长按 480 ms。'))

    def clear_roles(self):
        self.roles = {}
        self.state.setdefault('edited', {})[self.key] = True
        self.store()

    def recommend(self):
        self.roles = dev.recommend(self.layout_data, self.base() or None)
        self.state.setdefault('edited', {})[self.key] = False
        self.change_encoder(self.encoder.currentData())
        if not self.roles:
            self.w.toast(tr('请手动选择启动键和宏区。大键盘默认不接管任何键。'))

    def change_layer(self):
        # Keep a manually chosen launch key when the user reads a new layer.
        if self.state.get('edited', {}).get(self.key, False):
            self.redraw()
        else:
            self.recommend()

    def change_encoder(self, wheel):
        if wheel and len(self.roles) == 12 and list(self.roles.values())[-2:] == ['-', '+']:
            self.roles = dict(list(self.roles.items())[:10])
            self.w.toast(tr('旋钮已替代上一个和下一个选项键。'))
        self.store()

    def browse(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('导入 VIA 定义'), '', 'VIA JSON (*.json)')
        if path:
            self.ingest(Path(path))

    def demo(self):
        self.ingest(Path(via.__file__).with_name('via-demo.json'), demo=True)

    def ingest(self, path, demo=False):
        if self.w.via_busy:
            return
        try:
            path = Path(path)
            demo = demo or path.resolve() == Path(via.__file__).with_name('via-demo.json').resolve()
            with path.open('rb') as stream:
                profile = via.parse(stream.read(1500001))
            data = _layout(profile)
            ident = ('demo-' if demo else '') + _ident(data)
            if ident in self.profiles:
                if _layout(self.profiles[ident]) != data:
                    raise ValueError('相同标识已有其他布局，未覆盖')
            else:
                profile['roles'] = {str(i): r for i, r in dev.recommend(data).items()}
                self.profiles[ident] = profile
            if self.save_draft():
                self.load(ident)
        except (OSError, ValueError, KeyError, TypeError, AttributeError, ArithmeticError, RecursionError) as error:
            reason = _reason(error) if type(error) is ValueError else tr('请检查文件和 VIA 定义格式')
            self.w.toast(tr('导入失败') + ' · ' + reason)

    def dropped(self, event):
        urls = event.mimeData().urls()
        if self.w.via_busy or len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = Path(urls[0].toLocalFile())
        if path.suffix.lower() == '.json' and not path.drive.startswith('\\'):
            return path

    def dragEnterEvent(self, event):
        if self.dropped(event):
            event.acceptProposedAction()
            self.board.dragging = True
            self.board.update()

    def dragLeaveEvent(self, event):
        self.board.dragging = False
        self.board.update()

    def dropEvent(self, event):
        self.dragLeaveEvent(event)
        path = self.dropped(event)
        if path:
            event.acceptProposedAction()
            self.ingest(path)

    def work(self, job, finished, changed=False):
        """The worker receives detached Python data. Qt only runs on the GUI thread."""
        w = self.w
        if w.via_busy:
            return
        future = _usb.submit(job)
        w.via_busy = True
        if hasattr(w, 'status'):
            w.status()
        self.setEnabled(False)
        self.say(tr('正在校验，请保持设备连接…'))
        # The window owns the timer so a deleted settings page cannot strand via_busy.
        timer = QTimer(w)

        def poll():
            if not future.done():
                return
            timer.stop()
            timer.deleteLater()
            w.via_busy = False
            if hasattr(w, 'status'):
                w.status()
            if isValid(self):
                self.setEnabled(True)
            try:
                result = future.result()
                if isValid(self):
                    finished(result)
            except Exception as error:
                reason = _reason(error) if isinstance(error, (ValueError, OSError)) else tr('请检查设备连接和定义文件。')
                message = tr('未完成') + ' · ' + reason
                if isValid(self):
                    self.reset_devices()
                    self.say(message, True)
                else:
                    w.toast(message)
            if changed and future.exception() is None:
                try:
                    w.signal_routes()
                except Exception:
                    w.toast(tr('键位已校验，请重启 OrbitPad 刷新设备路由。'))

        timer.timeout.connect(poll)
        timer.start(35)

    def find_backups(self):
        def found(layouts):
            if not layouts:
                self.say(tr('本机没有待恢复的设备备份。'))
                return
            for ident, data in layouts.items():
                self.profiles.setdefault(ident, dict(data, bindings={}))
            if not self.save_draft():
                return
            self.load(next(iter(layouts)))
            self.say(tr('已找到本机备份。连接原设备后点击「检查设备」。'))
        self.work(_backups, found)

    def scan(self):
        if not self.can_scan() or self.w.via_busy:
            return
        layout = deepcopy(self.layout_data)
        self.reset_devices()

        def scanned(targets):
            if not targets:
                self.say(tr('未匹配到唯一的 VIA 设备，请检查 USB 连接及定义文件。'))
                return
            self.targets = targets
            _fill(self.devices, [(uid, 'USB · ' + uid[:8]) for uid in targets])
            self.select_target(self.devices.currentData())

        self.work(lambda: _scan(layout), scanned)

    def read_device(self):
        uid = self.devices.currentData()
        if not self.can_scan() or uid not in self.targets or self.targets[uid] is False or self.w.via_busy:
            return
        layout = deepcopy(self.layout_data)

        def read():
            snapshot = dev.operate(layout, uid)
            return snapshot, _record(layout, uid)

        def loaded(result):
            snap, record = result
            self.targets[uid] = record
            self.select_target(uid)
            if record is False:
                return
            self.snapshot, self.read_uid = snap, uid
            if record:
                self.redraw()
                return
            self.set_layers(snap['layers'])
            self.change_layer()
            self.apply.setEnabled(True)
            self.say(tr('已读取 {n} 层。核对启动键、触发方式和使用层，再预览写入。').format(n=snap['layers']))

        self.work(read, loaded)

    def compile(self, snapshot, layer):
        return dev.compile_plan(self.layout_data, self.roles, snapshot, self.gesture.currentIndex(),
                                self.encoder.currentData() or None, layer)

    def review(self, snapshot, plan, uid=None, restore=False):
        """Review only. Even an affirmative response here never writes a device."""
        name = '离线模拟 · 虚拟键码' if not uid else '恢复预览' if restore else '写入预览'
        dialog = Form(self, name, 510)
        target = self.choices.currentText()
        if uid:
            target += '    USB · ' + uid[:8]
        subtitle = tr('层 {layer}   ·   {mode}   ·   {count} 项改动').format(
            layer=plan['layer'], mode=tr(dev.GESTURES[plan['gesture']]), count=len(plan['changes']))
        rows = []
        for addr, code in plan['changes'].items():
            before = f"{snapshot['map'][addr]:04X}"
            after = 'F' + str(code - 91)
            role = tr(plan['bindings'][after][0])
            if restore:
                before, after = after, before
            rows.append(f"{addr}     {before}  →  {after}       {role}")
        details = QPlainTextEdit()
        details.setReadOnly(True)
        details.setPlainText('\n'.join(rows))
        details.setFixedHeight(min(220, max(76, len(rows) * 24 + 22)))
        header = tr('层, 行, 列   ·   当前键码 → 原键码   ·   功能' if restore else
                    '层, 行, 列   ·   原键码 → 新键码   ·   功能')
        add(dialog.body, lab(target, 14, 'text', True, True, False), muted(subtitle),
            add(col(gap=5), lab(header, 12, 'muted'), details))
        if plan['native']:
            add(dialog.body, muted(tr('保留原键用于盘内导航') + '   ' + '   '.join(plan['native'])))
        if not uid:
            add(dialog.body, muted('以上是模拟值。没有访问设备，也不会写入键盘。'))
            dialog.ok.setText(tr('关闭'))
            dialog.footer.layout().itemAt(1).widget().hide()
        else:
            add(dialog.body, muted('按本机备份恢复并校验全部键位。' if restore else
                                   '将备份原键位并写入所选层。退出软件后改键仍保留，换电脑前请先恢复。'))
            dialog.ok.setText(tr('下一步'))
            dialog.ok.setDefault(False)
            cancel = dialog.footer.layout().itemAt(1).widget()
            cancel.setDefault(True)
            cancel.setFocus()
        accepted = bool(dialog.exec())
        if isValid(dialog):
            dialog.deleteLater()
        return accepted

    def preview_demo(self):
        if not self.key or self.w.via_busy:
            return
        try:
            fake = _simulated(self.layout_data, self.roles)
            self.review(fake, self.compile(fake, 0))
        except (KeyError, ValueError, TypeError, IndexError) as error:
            self.w.toast(_reason(error))

    def preview_device(self):
        self._change(False)

    def restore_device(self):
        self._change(True)

    def _change(self, restore):
        uid = self.devices.currentData()
        if self.w.via_busy or not self.can_scan() or uid not in self.targets:
            return
        record = self.targets[uid]
        layout = deepcopy(self.layout_data)
        if restore:
            if not record:
                self.say(tr('此设备没有待恢复的 OrbitPad 备份。'))
                return
            snapshot, plan = record['before'], record['plan']
        else:
            if record is not None or uid != self.read_uid or self.snapshot is None:
                self.say(tr('请先读取当前设备的键位。'))
                return
            snapshot = self.snapshot
            try:
                plan = self.compile(snapshot, self.layer.currentData())
            except (KeyError, ValueError, TypeError, IndexError) as error:
                self.say(_reason(error), True)
                return
        if not self.review(snapshot, plan, uid, restore) or not isValid(self):
            return
        question = tr('将 USB {id} 恢复到接管前的键位？' if restore else
                      '确认实物和布局一致？将更改 USB {id} 的第 {layer} 层，共 {count} 项。').format(
                          id=uid[:8], layer=plan['layer'], count=len(plan['changes']))
        if not confirm(self, '恢复原键位' if restore else '确认写入选定设备',
                       question, '确认恢复' if restore else '确认写入'):
            return
        # A modal dialog runs a nested event loop. Do not trust a selection that
        # changed between the preview and the explicit second confirmation.
        if not isValid(self):
            return
        if (self.w.via_busy or uid != self.devices.currentData() or layout != self.layout_data
                or uid not in self.targets or record is not self.targets[uid]
                or (not restore and (snapshot is not self.snapshot or self.read_uid != uid))):
            self.say(tr('目标发生变化，请重新读取。'))
            return
        if not restore:
            try:
                if self.compile(snapshot, self.layer.currentData()) != plan:
                    raise ValueError('键位计划不一致，已停止')
            except (KeyError, ValueError, TypeError, IndexError) as error:
                self.say(_reason(error), True)
                return
        args = {'restore': True} if restore else {'snap': deepcopy(snapshot), 'plan': deepcopy(plan)}

        def change():
            if _record(layout, uid) != record:
                raise ValueError('备份状态已改变，请重新检查设备。')
            # The established backend reopens the unique endpoint, recompiles and
            # compares all layers, takes a durable backup, verifies and rolls back.
            dev.operate(layout, uid, **args)
            return _record(layout, uid)

        def verified(updated):
            self.targets[uid] = updated
            self.select_target(uid)
            self.say(tr('已通过全量读回，原键位已恢复。' if restore else '已通过全量读回，设备配置已生效。'), True)

        self.work(change, verified, changed=True)


def devices(w):
    """Unscrolled settings content. Never enumerate hardware on page load."""
    return _Devices(w)
