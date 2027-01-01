"""Ephemeral plain-text preview. User confirmation is required for every output."""
import os
import tkinter as tk
from tkinter import ttk, messagebox
from urllib.parse import quote

import pad_clipboard
import pad_smart as smart
from studio_words import tr


def preview(center, source, initial):
    en = center.cfg.get('language') == 'en'
    dialog = tk.Toplevel(center.root)
    dialog.title('OrbitPad · ' + tr('本地预览'))
    dialog.minsize(500, 280)
    dialog.columnconfigure(0, weight=1)
    dialog.rowconfigure(1, weight=1)
    top = ttk.Frame(dialog)
    top.grid(row=0, column=0, sticky='ew', padx=14, pady=12)
    body = tk.Text(dialog, wrap='word', font=('Microsoft YaHei UI', 11), width=66, height=13,
                   undo=True, maxundo=50, exportselection=False, padx=10, pady=10)
    body.grid(row=1, column=0, sticky='nsew', padx=14)
    status = ttk.Label(dialog, wraplength=460)
    status.grid(row=2, column=0, sticky='w', padx=14, pady=(10,0))
    footer = ttk.Frame(dialog)
    footer.grid(row=3, column=0, sticky='ew', padx=14, pady=10)
    active = 'select'
    baseline = source
    valid = True
    body.insert('1.0', source)
    body.edit_reset()
    body.mark_set('insert','1.0')

    def value():
        return body.get('1.0','end-1c')

    def discard():
        return value() == baseline or messagebox.askokcancel(
            'OrbitPad', tr('放弃手动编辑的内容？取消可保留编辑。'), parent=dialog, default='cancel')

    def close(event=None):
        if discard():
            dialog.destroy()
        return 'break'

    dialog.bind('<Escape>', close)
    dialog.protocol('WM_DELETE_WINDOW', close)

    def enable_outputs(enabled):
        nonlocal valid
        valid = enabled
        for button in outputs:
            button.configure(state='normal' if enabled else 'disabled')

    def edit(key):
        nonlocal active, baseline
        # A combobox selection changes before this callback. Restore the actual
        # action first, including while a confirmation dialog is on screen.
        combo.current(keys.index(active))
        try:
            result = smart.transform(key, source, en)
        except (ValueError, RecursionError):
            enable_outputs(False)
            combo.set(tr('请重新选择操作'))
            reason = ('JSON 无效或结果过长。' if key in ('json','compact') else
                      '内容不适用或超过 32768 字符。')
            status.configure(text=tr(reason)+' '+tr('已保留上次内容，请重新选择后再输出。'))
            return
        if result != value() and not discard():
            if not valid:
                combo.set(tr('请重新选择操作'))
            return
        if result != value():
            body.delete('1.0','end')
            body.insert('1.0', result)
            body.edit_reset()
            body.mark_set('insert','1.end')
        active, baseline = key, result
        combo.current(keys.index(active))
        enable_outputs(True)
        status.configure(text=tr('仅预览，不会自动发送'))
        if key == 'ask':
            body.focus_set()

    def output(search=False):
        if not valid:
            return
        try:
            text = smart.bounded(value())
            if search:
                query = quote(text, safe='')
                if len(query)>1800:
                    status.configure(text=tr('搜索内容过长'))
                    return
                if messagebox.askokcancel('OrbitPad',tr('将预览内容发送至 Bing 搜索？'),parent=dialog):
                    os.startfile('https://www.bing.com/search?q='+query)
                return
            pad_clipboard.copy_text(text)
            dialog.destroy()
        except BlockingIOError:
            status.configure(text=tr('剪贴板正忙，请稍后再试。'))
        except ValueError:
            status.configure(text=tr('内容不适用或超过 32768 字符。'))
        except Exception:
            status.configure(text=tr('操作失败，请检查内容或权限。'))

    keys = ['select'] + [k for k in smart.ACTIONS if k not in ('clip','select','search')]
    choices = [tr('原文')] + [smart.ACTIONS[k][en] for k in keys[1:]]
    combo = ttk.Combobox(top, state='readonly', values=choices, width=21)
    combo.bind('<<ComboboxSelected>>',lambda _:edit(keys[combo.current()]))
    combo.pack(side='left')
    ttk.Button(top,text=tr('原文'),command=lambda:edit('select')).pack(side='left',padx=4)
    for key in smart.recommend(source):
        if key == initial:
            continue
        ttk.Button(top, text=smart.ACTIONS[key][en], command=lambda k=key:edit(k)).pack(side='left',padx=4)
    outputs = [ttk.Button(footer,text=tr('复制为纯文本'),command=output)]
    outputs[0].pack(side='right')
    ttk.Button(footer,text=tr('取消'),command=close).pack(side='right',padx=5)
    if initial in ('select','search'):
        outputs.append(ttk.Button(footer,text='Bing…',command=lambda:output(True)))
        outputs[-1].pack(side='right')
    edit('select' if initial in ('clip','search') else initial)
    dialog.lift()
    return dialog
