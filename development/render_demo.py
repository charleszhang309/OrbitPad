import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(Path(__file__).parent/'source'))
import pad_profiles as pf,pad_wheel as wheel
out=Path(__file__).resolve().parents[1]/'docs/images'
c=pf.first_run()
c.update(compact=True)
def frame(idx,key):
    im=Image.new('RGB',(1120,480),'#0e121c')
    g=ImageDraw.Draw(im)
    for r in range(490,0,-2):
        n=1-r/490
        g.ellipse((851-r,240-r,851+r,240+r),fill=(14+int(9*n),18+int(44*n),28+int(67*n)))
    for r in (231,256,308,391):
        g.ellipse((851-r,240-r,851+r,240+r),outline='#25394b')
    def txt(x,y,t,size,col='#edf5fe',face='segoeuib'):
        g.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/'+face+'.ttf',size),fill=col,anchor='lm')
    for i,h in enumerate([20,36,26,16]):
        x=68+11*i
        g.rounded_rectangle((x,73-h//2,x+6,73+h//2),3,fill='#80d5ff')
    txt(126,72,'ORBITPAD    /    WINDOWS',17,'#80d5ff')
    txt(63,164,'One dial.',62)
    txt(63,235,'Every app.',62,'#8bdcff')
    txt(68,317,'Ctrl + Alt + Space',24)
    txt(288,317,'Open the wheel',22,'#acbbcc','segoeui')
    txt(68,365,'Scroll + click',24)
    txt(288,365,'Choose an action',22,'#acbbcc','segoeui')
    dial=wheel.paint(c,idx,key,'Codex',rotated=True)
    im.paste(dial,(649,38),dial)
    return im
frames=[frame(idx,k) for idx,keys in [(0,'8963'),(1,'7896'),(6,'4789')] for k in keys]
frames[1].save(out/'overview.png')
frames[0].save(out/'demo.gif',save_all=True,append_images=frames[1:],duration=[900,650,650,900]*3,loop=0,optimize=True)
