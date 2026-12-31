"""Synthetic process ownership and monitor geometry. No live window calls."""
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'source'))
import pad_fullscreen as fs


class Fullscreen(unittest.TestCase):
    def setUp(self):
        self.target = (0x100000001, 75)
        self.bounds = self.rect = (0, 0, 1920, 1080)
        self.kind = 'GameWindow'
        ui = self.ui = self.enterContext(patch.object(fs, 'u'))
        ui.GetDesktopWindow.return_value = 1
        ui.GetShellWindow.return_value = 2
        ui.IsIconic.return_value = ui.IsZoomed.return_value = False
        ui.IsWindowVisible.return_value = True
        ui.MonitorFromWindow.return_value = 0x100000002

        def owner(hwnd, pid):
            pid._obj.value = self.target[1]
            return 99

        def window_class(hwnd, name, count):
            name.value = self.kind
            return len(self.kind)

        def monitor(handle, info):
            self.assertEqual(handle, ui.MonitorFromWindow.return_value)
            self.assertEqual(info._obj.size, C.sizeof(fs.MonitorInfo))
            info._obj.bounds = W.RECT(*self.bounds)
            info._obj.work = W.RECT(0, 0, 1920, 1040)
            return True

        def frame(hwnd, box):
            box._obj.left, box._obj.top, box._obj.right, box._obj.bottom = self.rect
            return True

        ui.GetWindowThreadProcessId.side_effect = owner
        ui.GetClassNameW.side_effect = window_class
        ui.GetMonitorInfoW.side_effect = monitor
        ui.GetWindowRect.side_effect = frame

    def test_monitor_geometry(self):
        for bounds in [(0, 0, 1920, 1080), (-2560, -400, 0, 1040), (1920, 0, 3000, 1920)]:
            with self.subTest(bounds=bounds):
                self.bounds = self.rect = bounds
                self.assertTrue(fs.is_fullscreen(self.target))
                self.ui.MonitorFromWindow.assert_called_with(self.target[0], 0)
        self.rect = (0, 0, 1080, 1920)
        self.assertFalse(fs.is_fullscreen(self.target))
        self.bounds = self.rect = (0, 0, 0, 0)
        self.assertFalse(fs.is_fullscreen(self.target))

    def test_not_fullscreen(self):
        for attr, val in [('IsZoomed', True), ('IsIconic', True), ('IsWindowVisible', False)]:
            with patch.object(self.ui, attr, return_value=val):
                self.assertFalse(fs.is_fullscreen(self.target))
        for rect in [(0, 0, 1920, 1040), (-8, -8, 1928, 1048), (0, 0, 1600, 900)]:
            self.rect = rect
            self.assertFalse(fs.is_fullscreen(self.target))

    def test_desktop_and_stale_targets(self):
        for target in [None, (None, 0), (0, 75), (1, 75), (2, 75), (101, 76)]:
            self.assertFalse(fs.is_fullscreen(target))
        for name in ('', 'Progman', 'WorkerW', '#32769', 'Shell_TrayWnd', 'Shell_SecondaryTrayWnd'):
            self.kind = name
            self.assertFalse(fs.is_fullscreen(self.target))

    def test_api_failure(self):
        for api in ('GetWindowThreadProcessId', 'GetClassNameW', 'GetMonitorInfoW',
                    'GetWindowRect', 'MonitorFromWindow'):
            with self.subTest(api=api), patch.object(self.ui, api, return_value=0):
                self.assertFalse(fs.is_fullscreen(self.target))
        with patch.object(self.ui, 'GetWindowRect', side_effect=OSError('access denied')):
            self.assertFalse(fs.is_fullscreen(self.target))
