"""Exercise the actual widgets with synthetic data and simulated clipboard ownership."""
import ctypes as C
from pathlib import Path
import sys
import tkinter as tk
from tkinter import ttk
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch, call

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'source'))
import pad_clipboard as cb
import pad_preview as ui
import studio_words as words


class Clipboard(unittest.TestCase):
    def setUp(self):
        self.buffer = C.create_string_buffer(128)
        for name, result in dict(create=111, destroy=True, alloc=10, lock=C.addressof(self.buffer), unlock=True, free=None,
                                 open=True, close=True, available=True, get=20, duplicate=30,
                                 empty=True, set=10).items():
            setattr(self, name, self.enterContext(patch.object(cb,'_'+name,return_value=result)))
        self.enterContext(patch.object(cb.time,'sleep'))

    def test_native_owner_lifetime(self):
        order=Mock()
        for name in ('create','open','close','destroy'):
            order.attach_mock(getattr(self,name), name)
        cb.copy_text('text')
        self.assertEqual(order.mock_calls[1:], [call.open(111),call.close(),call.destroy(111)])
        self.assertEqual(self.create.call_args.args[1],'STATIC')
        self.assertFalse(self.create.call_args.args[3] & 0x10000000)

    def test_owner_failure_does_not_touch_clipboard(self):
        self.create.return_value=0
        with self.assertRaises(OSError):
            cb.copy_text('text')
        self.open.assert_not_called()
        self.destroy.assert_not_called()

    def test_prepare_before_clear(self):
        with self.assertRaises(ValueError):
            cb.copy_text('\0')
        self.alloc.assert_not_called()
        self.lock.return_value=None
        with self.assertRaises(OSError):
            cb.copy_text('test')
        self.open.assert_not_called()
        self.empty.assert_not_called()
        self.free.assert_called_once_with(10)

    def test_busy_then_success(self):
        self.open.side_effect=[False,False,True]
        cb.copy_text('汉字🧩\r\nb\nc')
        self.assertTrue(self.buffer.raw.startswith('汉字🧩\r\nb\r\nc\0'.encode('utf-16-le')))
        self.assertEqual(self.open.call_count,3)
        self.empty.assert_called_once()
        self.set.assert_called_once_with(cb.TEXT,10)
        self.free.assert_called_once_with(30)
        self.close.assert_called_once()

    def test_busy_never_clears(self):
        self.open.return_value=False
        with self.assertRaises(BlockingIOError):
            cb.copy_text('test')
        self.assertEqual(self.open.call_count,4)
        self.destroy.assert_called_once_with(111)
        self.empty.assert_not_called()
        self.close.assert_not_called()
        self.free.assert_called_once_with(10)

    def test_failed_backup_keeps_clipboard(self):
        self.duplicate.return_value=0
        with self.assertRaises(OSError):
            cb.copy_text('test')
        self.empty.assert_not_called()
        self.close.assert_called_once()

    def test_failed_write_restores_text(self):
        self.set.side_effect=[0,30]
        with self.assertRaises(OSError):
            cb.copy_text('test')
        self.assertEqual(self.set.call_args_list,[call(cb.TEXT,10),call(cb.TEXT,30)])
        self.free.assert_called_once_with(10)
        self.close.assert_called_once()

    def test_failed_restore_releases_handles(self):
        self.set.return_value=0
        with self.assertRaises(OSError):
            cb.copy_text('test')
        self.assertEqual(self.free.call_args_list,[call(10),call(30)])
        self.close.assert_called_once()

    def test_nontext_no_snapshot(self):
        self.available.return_value=False
        cb.copy_text('test')
        self.get.assert_not_called()
        self.free.assert_not_called()


class Preview(unittest.TestCase):
    def setUp(self):
        words.language('zh')
        self.root=tk.Tk()
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.center=SimpleNamespace(root=self.root,cfg={})
        self.ask=self.enterContext(patch.object(ui.messagebox,'askokcancel',return_value=False))
        self.copy=self.enterContext(patch.object(cb,'copy_text'))
        self.launch=self.enterContext(patch.object(ui.os,'startfile'))
        self.enterContext(patch.object(tk.Toplevel,'lift'))
        self.show('select')

    def show(self,key):
        self.d=ui.preview(self.center,'demo',key)
        self.d.withdraw()
        self.root.update()
        self.top,self.body,self.status,self.footer=self.d.winfo_children()
        self.combo=self.top.winfo_children()[0]

    def choose(self,name):
        self.combo.current(self.combo['values'].index(name))
        self.combo.event_generate('<<ComboboxSelected>>')
        self.root.update()

    def click(self,label):
        next(b for b in self.top.winfo_children()+self.footer.winfo_children()
             if isinstance(b,ttk.Button) and b['text']==label).invoke()

    def text(self):
        return self.body.get('1.0','end-1c')

    def test_edit_cancel_switch_and_restore(self):
        self.body.insert('end',' edited')
        self.click('翻译选区')
        self.assertEqual(self.combo.get(),'原文')
        self.assertEqual(self.text(),'demo edited')
        self.choose('转换为大写')
        self.assertEqual(self.text(),'demo edited')
        self.click('取消')
        self.assertTrue(self.d.winfo_exists())
        self.assertEqual(self.ask.call_count,3)
        self.ask.return_value=True
        self.click('翻译选区')
        self.assertEqual(self.combo.get(),'翻译选区')
        self.assertEqual(self.text(),ui.smart.transform('translate','demo'))
        self.choose('原文')
        self.assertEqual(self.text(),'demo')

    def test_failure_blocks_stale_output_and_search(self):
        self.click('翻译选区')
        self.body.insert('end',' edited')
        before=self.text()
        self.choose('格式化 JSON')
        self.assertEqual(self.text(),before)
        self.assertEqual(self.combo.current(),-1)
        self.click('复制为纯文本')
        self.click('Bing…')
        self.copy.assert_not_called()
        self.launch.assert_not_called()
        self.ask.assert_not_called()
        self.ask.return_value=True
        self.choose('转换为大写')
        self.click('复制为纯文本')
        self.assertEqual(self.copy.call_args.args[0],'DEMO')

    def test_initial_bad_json_and_copy_retry(self):
        self.d.destroy()
        self.show('json')
        self.click('复制为纯文本')
        self.copy.assert_not_called()
        self.click('原文')
        self.copy.side_effect=[BlockingIOError(),None]
        self.click('复制为纯文本')
        self.assertTrue(self.d.winfo_exists())
        self.assertIn('正忙',self.status['text'])
        self.click('复制为纯文本')
        self.assertFalse(self.d.winfo_exists())

    def test_cancel_search_keeps_draft(self):
        self.body.insert('end',' edited')
        self.click('Bing…')
        self.ask.assert_called_once()
        self.launch.assert_not_called()
        self.assertEqual(self.text(),'demo edited')
