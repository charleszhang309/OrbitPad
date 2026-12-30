# Lightroom Classic only. One outstanding request, never retry a write.
import os, time, secrets
from pathlib import Path

PLUGIN=Path(os.environ.get('APPDATA',''))/'Adobe/Lightroom/Modules/KINEBridge.lrplugin'
PARAMS='Exposure Contrast Highlights Shadows Whites Blacks Temperature Tint Clarity Vibrance'.split()
SINGLE='P X U 0 1 2 3 4 5 6 7 8 9 G D R M K Q Y Z'.split()
ACTIONS={'LR:'+a for a in PARAMS+SINGLE+['Off']}
# 8 9 6 3 2 1 4 7 5 0 / *
ROWS={
 '智能选片':'留用:P|拒绝:X|下一张:Ctrl+Right|三星:3|取消旗标:U|一星:1|上一张:Ctrl+Left|五星:5|放大查看:Z|清除星级:0|红标:6|绿标:8',
 '基础调色':'曝光:Exposure|对比度:Contrast|高光:Highlights|白色色阶:Whites|阴影:Shadows|黑色色阶:Blacks|色温:Temperature|色调:Tint|退出调节:Off|清晰度:Clarity|撤销:Ctrl+Z|自然饱和度:Vibrance',
 '局部调整':'裁剪:R|蒙版:Shift+W|线性渐变:M|径向渐变:Shift+M|画笔:K|颜色范围:Shift+J|移除:Q|明亮度范围:Shift+Q|前后对比:Y|修改照片:D|撤销:Ctrl+Z|重做:Ctrl+Shift+Z',
 '工作流程':'修改照片:D|复制设置:Ctrl+Shift+C|粘贴设置:Ctrl+Shift+V|同步设置:Ctrl+Shift+S|导出:Ctrl+Shift+E|创建预设:Ctrl+Shift+N|网格视图:G|创建快照:Ctrl+N|前后对比:Y|放大查看:Z|撤销:Ctrl+Z|重做:Ctrl+Shift+Z'
}
def layout(title):
    out={}
    for key,slot in zip('8963214750/*',ROWS[title].split('|'),strict=True):
        label,action=slot.split(':')
        out[key]=[label,action if '+' in action else 'LR:'+action]
    return out

def install(pf,cfg):
    indices=[]
    for title in ROWS:
        if title in pf.names(cfg):
            raise ValueError('已有同名圆盘 '+title)
        i=pf.add_ring(cfg,'lightroom',title)
        cfg['layers'][i]=layout(title)
        indices.append(i)
    cfg['rules']['lightroom']=[False,indices[0]]
    cfg['extras']['lightroom']=indices[1:]
    return pf.validate(cfg)

def hint(action):
    if action.startswith('OP:'):
        if action.startswith('OP:P') or action=='OP:skill':return '仅填入草稿'
        return '执行动作'
    if action[3:] in PARAMS and action.startswith('LR:'):
        return '滚轮 ±0.10 EV' if action=='LR:Exposure' else '滚轮微调'
    return '恢复默认滚轮' if action=='LR:Off' else action.removeprefix('LR:')

class Dial:
    def __init__(self,folder=PLUGIN):
        self.folder=folder
        self.target=None
    def stop(self):
        if self.target:
            try:(self.folder/'request').unlink(missing_ok=True)
            except OSError:pass
        self.target=None
    def start(self,target,key):
        assert key in PARAMS
        self.target=target
        self.key=key
        self.pending=0
        self.token='0'
        self.offset=0
        self.deadline=time.monotonic()+15
        self.send(0)
    def send(self,n):
        self.sent=time.monotonic()
        self.req=secrets.token_hex(8)
        stamp=(self.sent+self.offset) if n else 0
        tmp=self.folder/'request.tmp'
        tmp.write_text(f'{self.req} {self.key} {n} {self.token} {stamp:.4f}',encoding='ascii')
        tmp.replace(self.folder/'request')
    def roll(self,step):
        if self.token!='0':
            self.pending=max(-12,min(12,self.pending-step))
            self.deadline=time.monotonic()+15
    def read(self,name):
        try:return (self.folder/name).read_text(encoding='ascii').strip()
        except OSError:return ''
    def tick(self,window):
        if not self.target:return
        now=time.monotonic()
        if self.target!=window or now>=self.deadline or self.read('ended')==self.token:
            self.stop()
            return
        if self.req:
            parts=self.read('response').split()
            if len(parts)<2 or parts[0]!=self.req:
                if now-self.sent>1.5:raise ValueError('请检查 Lightroom 增效工具 KINE Bridge')
                return
            if parts[1] not in ('ready','ok'):
                raise ValueError({'develop':'请先按 D 进入修改照片模块','single':'请只选择一张照片','changed':'照片已切换，调节已停止','unsupported':'此照片不支持该参数'}.get(parts[1],'调节已停止，请重新选择参数'))
            if len(parts)!=4:return
            float(parts[2])
            self.offset=float(parts[3])-now
            if self.token=='0':self.token=self.req
            self.req=None
        if self.pending:
            self.send(self.pending)
            self.pending=0
