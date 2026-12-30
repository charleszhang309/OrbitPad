"""Draw the KINE app mark and build the Windows multi-size icon."""
from pathlib import Path
from PIL import Image,ImageDraw
def create():
    im=Image.new('RGBA',(1024,1024))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((14,14,1009,1009),230,fill='#171a21',outline='#364455',width=14)
    for j,h in enumerate((396,692,510,306)):
        x=218+196*j
        d.rounded_rectangle((x-61,512-h//2,x+61,512+h//2),61,fill='#80d5ff')
    return im.resize((256,256),Image.Resampling.LANCZOS)

if __name__=='__main__':
    icon=create()
    icon.save(Path(__file__).parent/'source/kine.ico',sizes=[(n,n) for n in (16,20,24,32,40,48,64,96,128,256)])
    icon.save('simulation/kine-mark.png')
