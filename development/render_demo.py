import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).parent/'source'))
import pad_profiles as pf,pad_wheel as wheel
out=Path(__file__).resolve().parents[1]/'docs/images'
c=pf.first_run()
c.update(compact=True)
# Translate labels only while rendering the documentation demo.
from unittest.mock import patch
labels={
    0:['New chat','Pin 2','Pending','Reasoning','Model','Review','Find file','Pin 1'],
    1:['Select all','Copy','Paste','Redo','Save','Undo','Cut','Find'],
    6:['Folder','Side chat','Forward','Chat path','Chat link','Directory','Back','New chat'],
}
translations={'编辑':'Edit','项目导航':'Navigation','5 / Enter 确认':'5 / Enter'}
for i,row in labels.items():
    translations.update({c['layers'][i][k][0]:label for k,label in zip(pf.RING,row)})
original_text=ImageDraw.ImageDraw.text
def english_text(self,xy,text,*args,**kwargs):
    return original_text(self,xy,translations.get(text,text),*args,**kwargs)

def frame(idx,key,zh):
    im=Image.new('RGB',(1120,480),'#0e121c')
    g=ImageDraw.Draw(im)
    for r in range(490,0,-2):
        n=1-r/490
        g.ellipse((851-r,240-r,851+r,240+r),fill=(14+int(9*n),18+int(44*n),28+int(67*n)))
    for r in (231,256,308,391):
        g.ellipse((851-r,240-r,851+r,240+r),outline='#25394b')
    def txt(x,y,t,size,col='#edf5fe',face='segoeuib'):
        g.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/'+face+('.ttc' if face.startswith('msyh') else '.ttf'),size),fill=col,anchor='lm')
    for i,h in enumerate([20,36,26,16]):
        x=68+11*i
        g.rounded_rectangle((x,73-h//2,x+6,73+h//2),3,fill='#80d5ff')
    txt(126,72,'ORBITPAD    /    WINDOWS',17,'#80d5ff')
    if zh:
        txt(63,165,'切换应用，',56,'#edf5fe','msyhbd')
        txt(63,241,'圆盘也跟着换。',56,'#8bdcff','msyhbd')
        txt(68,317,'Ctrl + Alt + 空格',23,'#edf5fe','msyhbd')
        txt(288,317,'打开圆盘',22,'#acbbcc','msyh')
        txt(68,365,'滚动后点中心',23,'#edf5fe','msyhbd')
        txt(288,365,'执行选中操作',22,'#acbbcc','msyh')
        dial=wheel.paint(c,idx,key,'Codex',rotated=True)
    else:
        txt(63,164,'One wheel.',60)
        txt(63,235,'For each app.',60,'#8bdcff')
        txt(68,317,'Ctrl + Alt + Space',24)
        txt(303,317,'Open the wheel',22,'#acbbcc','segoeui')
        txt(68,365,'Scroll + click',24)
        txt(303,365,'Confirm in the center',22,'#acbbcc','segoeui')
        with patch.object(ImageDraw.ImageDraw,'text',english_text):
            dial=wheel.paint(c,idx,key,'Codex',rotated=True)
    im.paste(dial,(649,38),dial)
    return im
for zh in (False,True):
    frames=[frame(idx,k,zh) for idx,keys in [(0,'8963'),(1,'7896'),(6,'4789')] for k in keys]
    if not zh:frames[1].save(out/'overview.png')
    frames[0].save(out/('demo.zh-CN.gif' if zh else 'demo.gif'),save_all=True,append_images=frames[1:],duration=[900,650,650,900]*3,loop=0,optimize=True)
