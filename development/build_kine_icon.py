"""Draw the OrbitPad app mark and build the Windows multi-size icon."""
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

def native(n):
    # Snap stem edges to the device pixel grid. Keep a real gap at 16px.
    profiles={16:(2,2,[8,12,10,6]),20:(3,2,[10,16,12,6]),
              24:(3,3,[12,18,14,8]),32:(4,4,[14,24,18,10]),
              40:(5,5,[18,30,22,12]),48:(6,6,[22,36,26,16])}
    if n not in profiles:return create().resize((n,n),Image.Resampling.LANCZOS)
    width,gap,heights=profiles[n]
    im=Image.new('RGBA',(n,n))
    g=ImageDraw.Draw(im)
    g.rounded_rectangle((0,0,n-1,n-1),n//5,fill='#101922')
    for j,h in enumerate(heights):
        x=(n-4*width-3*gap)//2+j*(width+gap)
        y=(n-h)//2
        g.rounded_rectangle((x,y,x+width-1,y+h-1),(width-1)//2,fill='#8cdeff')
    return im

if __name__=='__main__':
    icon=create()
    ns=(16,20,24,28,32,36,40,48,56,64,72,80,96,128,256)
    icon.save(Path(__file__).parent/'source/kine.ico',sizes=[(n,n) for n in ns],
              append_images=[native(n) for n in ns[:-1]])
    Path('simulation').mkdir(exist_ok=True)
    icon.save('simulation/kine-mark.png')
