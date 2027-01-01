"""Run local OrbitPad actions on the UI thread against one explicit Windows target.

Both editor tests and real invocations use the same validator and dispatcher.
No global hooks, clipboard staging, command strings or downloads are involved.
"""
import copy
import ctypes as C
from datetime import datetime
import math
import os
from pathlib import Path
import subprocess
import time

import pad_catalog as catalog
import pad_win as win


_DATE_FORMAT = {'@date': '%Y-%m-%d', '@time': '%H:%M:%S', '@datetime': '%Y-%m-%d %H:%M:%S'}
# A registered "open" verb can execute code. Only open folders and common data
# files through associations. Programs have their own explicit, argument-free type.
_DOCUMENTS = frozenset("""
    .txt .md .rtf .pdf .csv .tsv .json .xml .log .yaml .yml .ini .toml
    .doc .docx .xls .xlsx .ppt .pptx .odt .ods .odp .epub
    .jpg .jpeg .png .gif .webp .bmp .tiff .tif .heic .avif .psd .ai .dng .raw
    .wav .mp3 .aac .m4a .flac .ogg .wma .mp4 .m4v .mov .avi .wmv .mkv .webm
""".split())


def _prepare(cfg, token, step):
    """Copy just the selected entry. Reject the entire plan before its first effect."""
    if not isinstance(token, str) or not isinstance(cfg, dict):
        raise ValueError('动作无效')
    app = ''
    if token.startswith('OD:'):
        steps = [{'type': 'builtin', 'value': catalog.validate_payload('builtin', token)}]
    elif token.startswith(('OM:', 'OX:')):
        section = 'macros' if token.startswith('OM:') else 'custom_actions'
        ident = token[3:]
        try:
            entry = copy.deepcopy(cfg[section][ident])
            catalog.validate({section: {ident: entry}})
        except (KeyError, TypeError, AttributeError, IndexError):
            raise ValueError('动作已删除或配置不完整') from None
        if section == 'macros':
            steps, app = entry['steps'], entry.get('app', '')
        else:
            steps = [{'type': entry['type'], 'value': entry['value']}]
    else:
        raise ValueError('无法执行该动作')
    if step is not None:
        if type(step) is not int or not 0 <= step < len(steps):
            raise ValueError('请先选择要测试的步骤')
        steps = [steps[step]]
    return app, steps


def preview(cfg, token, step=None):
    """Validate and return a detached plan. No window, program or file is accessed."""
    return _prepare(cfg, token, step)[1]


def _local_path(kind, value):
    """Recheck the resolved destination as links can change after the user saves."""
    path = Path(value)
    def check_drive(path):
        # Removable, fixed, CD and RAM drives. Reject mapped network drives.
        if win.k.GetDriveTypeW(C.c_wchar_p(path.anchor)) not in (2, 3, 5, 6):
            raise ValueError('只能打开本机文件或程序')
    check_drive(path)
    path = path.resolve(strict=True)
    catalog.validate_payload(kind, str(path))
    check_drive(path)
    if kind == 'file' and path.is_dir():
        return path
    if not path.is_file():
        raise ValueError('未找到文件或程序')
    if kind == 'file' and path.suffix.lower() not in _DOCUMENTS:
        raise ValueError('只允许打开常用文档、图片、音视频或文件夹')
    return path


def _unicode_inputs(text):
    # KEYEVENTF_UNICODE takes UTF-16 code units, including both halves of emoji.
    data = text.encode('utf-16-le')
    events = (win.Input * len(data))()
    for i in range(0, len(data), 2):
        unit = int.from_bytes(data[i:i + 2], 'little')
        for j in (0, 1):
            events[i + j].type = 1
            events[i + j].value.kb = win.KBD(0, unit, 4 | 2 * j, 0, 0)
    return events


def _window_action(hwnd, command):
    handle = C.c_void_p(hwnd)
    if command == '@min':
        return win.u.ShowWindowAsync(handle, 6)  # SW_MINIMIZE
    if command == '@pin':
        pinned = win.u.GetWindowLongW(handle, -20) & 8  # WS_EX_TOPMOST
        after = C.c_void_p(-2 if pinned else -1)
        return win.u.SetWindowPos(handle, after, 0, 0, 0, 0, 1 | 2 | 16)
    raise ValueError('窗口动作无效')


def _report(center, callback, ok, message):
    if callback is not None:
        callback(ok, message)
    elif not ok:
        center.notice(message)
    return ok


def _blocked(center, target, profile):
    # Draft tests may add restrictions, but cannot relax active safeguards.
    if getattr(center, 'paused', False) is True:
        return True
    policies = (center.cfg, getattr(center, 'saved_profile', None), profile)
    names = set()
    fullscreen = False
    for config in policies:
        if isinstance(config, dict):
            names.update(config.get('excluded_apps') or ())
            fullscreen |= bool(config.get('pause_fullscreen'))
    return win.excluded(target, names, fullscreen)


class _Run:
    def __init__(self, center, target, app, steps, callback, profile, hint_anchor=None):
        self.hint_anchor = hint_anchor
        self.center = center
        self.profile = profile
        self.target = target
        self.app = app
        self.generation = center.router.generation
        self.callback = callback
        self.deadline = 0
        self.watching_escape = False
        self.actions = self._execute(steps)

    def _check(self):
        if vars(self.center).get('_orbit_run') is not self:
            raise ValueError('已停止执行')
        if self.center.visible or self.center.router.generation != self.generation:
            raise ValueError('输入设置已变更或圆盘已打开，已停止执行')
        # Ignore a stale "pressed since last poll" bit on entry. Once running,
        # also accept that bit to catch taps shorter than one UI timer interval.
        escape = win.u.GetAsyncKeyState(27)
        if escape & 0x8000 or (self.watching_escape and escape & 1):
            raise ValueError('已按 Esc 停止执行')
        self.watching_escape = True
        if win.foreground() != self.target:
            raise ValueError('目标窗口不在前台，已停止执行')
        if _blocked(self.center, self.target, self.profile):
            raise ValueError('已停止执行')

    def _text(self, value):
        for offset in range(0, len(value), 128):
            if offset:
                yield 1
            events = _unicode_inputs(value[offset:offset + 128])
            self._check()
            if any(win.u.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
                raise ValueError('请先松开修饰键')
            if win.u.SendInput(len(events), events, C.sizeof(win.Input)) != len(events):
                raise ValueError('文本输入未完成，请检查窗口权限')

    def _execute(self, steps):
        if self.app and win.exe(self.target[1]).lower() != self.app:
            raise ValueError('当前应用不在此宏的适用范围内')
        for index, item in enumerate(steps):
            kind, value = item['type'], item['value']
            if index and kind != 'delay' and steps[index - 1]['type'] != 'delay':
                yield 180
            self._check()
            if kind == 'delay':
                yield value
            elif kind == 'text':
                yield from self._text(value)
            elif kind == 'key':
                if not win.send(self.target, value):
                    raise ValueError('快捷键未发送，请检查前台窗口、权限和修饰键')
            elif kind == 'builtin':
                command = catalog.BUILTINS[value][1]
                if command in _DATE_FORMAT:
                    yield from self._text(datetime.now().strftime(_DATE_FORMAT[command]))
                elif command.startswith('@'):
                    if not _window_action(self.target[0], command):
                        raise ValueError('无法操作该窗口')
                    if command == '@pin' and self.callback is None and len(steps)==1:
                        pinned = win.u.GetWindowLongW(C.c_void_p(self.target[0]), -20) & 8
                        self.center.pin_status(bool(pinned), self.hint_anchor)
                elif not win.send_keys(self.target, catalog.builtin_keys(value)):
                    raise ValueError('快捷键未发送，请检查前台窗口、权限和修饰键')
            elif kind == 'url':
                os.startfile(value, 'open')
            elif kind in ('file', 'app'):
                path = _local_path(kind, value)
                self._check()
                if kind == 'app':
                    subprocess.Popen([str(path)], shell=False)
                else:
                    os.startfile(str(path), 'open')
            else:
                raise ValueError('无法执行该步骤')

    def finish(self, ok, message):
        if vars(self.center).get('_orbit_run') is not self:
            return False
        self.center._orbit_run = None
        self.center.busy = False
        return _report(self.center, self.callback, ok, message)

    def tick(self):
        # Pending timers of a stopped run must never touch its replacement.
        if vars(self.center).get('_orbit_run') is not self:
            return False
        try:
            self._check()
            remaining = math.ceil((self.deadline - time.monotonic()) * 1000)
            if remaining <= 0:
                remaining = next(self.actions)
                self.deadline = time.monotonic() + remaining / 1000
            # Keep checking foreground and Esc even during long explicit delays.
            self.center.root.after(min(16, remaining), self.tick)
            return True
        except StopIteration:
            return self.finish(True, '执行完成')
        except ValueError as error:
            return self.finish(False, str(error))
        except Exception:
            return self.finish(False, '执行中断，请检查目标、文件及访问权限')


def run(center, token, target, *, cfg=None, step=None, on_done=None, hint_anchor=None):
    """Start a local action. Return whether accepted. on_done(ok, message) may run inline.

    target must be the explicit (HWND, PID) captured by the caller before any UI
    activation. cfg may be a local unsaved draft. step is zero-based or None.
    """
    if center.busy or center.visible or vars(center).get('_orbit_run') is not None:
        return _report(center, on_done, False, '请先关闭圆盘或等待当前动作完成')
    if (not isinstance(target, tuple) or len(target) != 2
            or not all(type(v) is int and v > 0 for v in target) or target[1] == os.getpid()):
        return _report(center, on_done, False, '请先选择 OrbitPad 以外的目标窗口')
    profile = center.cfg if cfg is None else cfg
    if isinstance(profile, dict) and _blocked(center,target,profile):
        paused = ('Shortcuts paused or process unavailable.' if profile.get('language') == 'en'
                  else '快捷操作已暂停或无法读取进程名，已取消执行')
        return _report(center, on_done, False, paused)
    try:
        app, steps = _prepare(profile, token, step)
    except ValueError as error:
        return _report(center, on_done, False, str(error))
    active = _Run(center, target, app, steps, on_done, profile, hint_anchor)
    center._orbit_run = active
    center.busy = True
    return active.tick()


def stop(center):
    """Immediately cancel a running macro. Scheduled ticks become harmless."""
    active = vars(center).get('_orbit_run')
    if active is None:
        return False
    active.finish(False, '已停止执行')
    return True
