"""Bounded Codex composer actions. No clipboard, submission or prompt logging."""
import ctypes as C
import time
import pad_win as win

class Composer:
    def __init__(self,target):
        import comtypes.client as client
        self.u=client.GetModule('UIAutomationCore.dll')
        self.api=client.CreateObject(self.u.CUIAutomation,interface=self.u.IUIAutomation)
        self.target=target

    def unique(self,kind,predicate):
        u=self.u
        root=self.api.ElementFromHandle(self.target[0])
        if root.CurrentProcessId!=self.target[1]:return None
        cond=self.api.CreatePropertyCondition(u.UIA_ControlTypePropertyId,kind)
        items=root.FindAll(u.TreeScope_Descendants,cond)
        hit=None
        for i in range(items.Length):
            el=items.GetElement(i)
            if el.CurrentIsEnabled and not el.CurrentIsOffscreen and predicate(el):
                if hit is not None:return None
                hit=el
        return hit

    def editor(self):
        return self.unique(self.u.UIA_EditControlTypeId,lambda el:(el.CurrentClassName or '').startswith('ProseMirror'))
    def button(self,*names):
        return self.unique(self.u.UIA_ButtonControlTypeId,lambda el:el.CurrentName in names)
    def value(self,el):
        pattern=el.GetCurrentPattern(self.u.UIA_ValuePatternId).QueryInterface(self.u.IUIAutomationValuePattern)
        if pattern.CurrentIsReadOnly:raise ValueError()
        return pattern.CurrentValue.rstrip('\r\n')
    def ready(self):
        return win.foreground()==self.target and win.codex_app(self.target[1]) and not any(
            win.u.GetAsyncKeyState(k)&0x8000 for k in (16,17,18,91,92))
    def prepare(self):
        if not self.ready():return None
        el=self.editor()
        if el is None or self.value(el)!='':return None
        if not el.CurrentHasKeyboardFocus and self.ready():
            el.SetFocus()
            time.sleep(.06)
        again=self.editor()
        if again is not None and self.api.CompareElements(el,again) and again.CurrentHasKeyboardFocus and self.value(again)=='' and self.ready():
            return again
        return None
    def fill(self,text,cancel=None):
        if not text or not text.isprintable():return '提示词仅支持单行文本'
        data=text.encode('utf-16-le')
        inputs=(win.Input*len(data))()
        for i in range(0,len(data),2):
            unit=int.from_bytes(data[i:i+2],'little')
            for j in (0,1):
                inputs[i+j].type=1
                inputs[i+j].value.kb=win.KBD(0,unit,4|2*j,0,0)
        el=self.prepare()
        if el is None:return '请打开单个空白 Codex 输入框，已有草稿会保留'
        if cancel is not None and cancel.is_set():return '已取消填入'
        if win.u.SendInput(len(inputs),inputs,C.sizeof(win.Input))!=len(inputs):return '请检查输入框，未发送'
        for _ in range(10):
            time.sleep(.04)
            if not self.ready():break
            if self.value(el)==text:return '提示词已填入，等待手动发送'
        return '请核对草稿，未自动重试'
    def start(self,cancel):
        if self.button('听写','Dictate') is None or self.prepare() is None or cancel.is_set():return False
        return win.send_keys(self.target,[17,16,68])
    def stop(self):
        for _ in range(12):
            time.sleep(.09)
            stop=self.button('停止听写','结束听写','Stop dictation')
            if stop is not None:
                stop.GetCurrentPattern(self.u.UIA_InvokePatternId).QueryInterface(self.u.IUIAutomationInvokePattern).Invoke()
                return '已请求结束听写，请核对草稿'
            if self.ready() and self.button('转录并发送','转写并发送','Transcribe and send','完成听写并提交','Finish dictation and submit') is not None:
                # Never invoke a send button. Repeat the desktop dictation shortcut.
                if self.button('听写','Dictate') is None and win.send_keys(self.target,[17,16,68]):
                    return '已请求转写，请核对草稿'
        return '未确认听写已停止，请检查麦克风并手动结束'

def perform(target,text,cancel,notify):
    import comtypes
    comtypes.CoInitialize()
    try:
        editor=Composer(target)
        if text is not None:
            if not cancel.is_set():notify(editor.fill(text,cancel))
            return
        if not editor.start(cancel):
            notify('听写未开始，请检查 Codex 空白输入框和听写按钮')
            return
        try:
            notify('已请求听写，松开结束')
            end=time.monotonic()+180
            while not cancel.wait(.08) and time.monotonic()<end and win.foreground()==target:pass
        finally:notify(editor.stop())
    except Exception:
        notify('请检查 Codex 听写状态，必要时手动停止' if text is None else '无法核对输入框，请检查草稿')
    finally:comtypes.CoUninitialize()
