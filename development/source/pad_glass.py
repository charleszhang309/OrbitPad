from functools import lru_cache
from PIL import Image,ImageDraw,ImageTk
import tkinter as tk
from pad_wheel import blend
BG="#1c1d21"
PANEL="#2c2e34"
TEXT="#f4f5f8"
SUB="#afb3be"
CARD="#25262b"
SIDE='#15161a'
MINT='#80d5ff'
INK='#101923'
@lru_cache(100)
def surface(w,h,tone,r=9,hover=False):
    W,H=w*3,h*3
    im=Image.new('RGB',(W,H))
    g=ImageDraw.Draw(im)
    for y in range(H):
        g.line((0,y,W,y),fill=blend(tone,'#ffffff',.018*(1-y/H)**3+(.07 if hover else 0)))
    mask=Image.new('L',im.size)
    rect=(0,0,W-1,H-1)
    ImageDraw.Draw(mask).rounded_rectangle(rect,r*3,fill=255)
    g.rounded_rectangle(rect,r*3,outline=blend(tone,'#eef4ff',.09),width=2)
    g.line((r*3,1,W-r*3,1),fill=blend(tone,'#ffffff',.13),width=2)
    im.putalpha(mask)
    return im.resize((w,h),Image.Resampling.LANCZOS)

class Pill(tk.Button):
    def __init__(self,parent,title,width,command,primary=False,height=34):
        self.tone=MINT if primary else PANEL
        self.dims=width,height
        bg=parent['bg']
        super().__init__(parent,text=title,command=command,bg=bg,activebackground=bg,
            fg=INK if primary else TEXT,compound='center',relief='flat',overrelief='flat',
            font=('Microsoft YaHei UI',-13,'bold'),cursor='hand2',bd=0,highlightthickness=0,padx=0,pady=0)
        self.bind('<Enter>',lambda e:self.refresh(True))
        self.bind('<Leave>',lambda e:self.refresh(False))
        self.refresh(False)
    def refresh(self,hover):
        self.picture=ImageTk.PhotoImage(surface(*self.dims,self.tone,7,hover))
        super().configure(image=self.picture,activeforeground=self['fg'])
    def configure(self,cnf=None,**kw):
        if 'bg' in kw:self.tone=kw.pop('bg')
        out=super().configure(cnf,**kw)
        if cnf is None:self.refresh(False)
        return out


def card(parent,x,y,w,h):
    image=ImageTk.PhotoImage(surface(w,h,CARD,10))
    back=tk.Label(parent,bg=parent['bg'],image=image,bd=0,highlightthickness=0)
    back.photo=image
    back.place(x=x,y=y,width=w,height=h)
    panel=tk.Frame(parent,bg=CARD)
    panel.place(x=x+6,y=y+6,width=w-12,height=h-12)
    return panel

def switch(parent,var,x,y,command=None):
    images=[]
    for enabled in (False,True):
        im=Image.new('RGBA',(126,66))
        pen=ImageDraw.Draw(im)
        pen.rounded_rectangle((0,0,125,65),32,fill=MINT if enabled else '#373940',outline=MINT if enabled else '#848995',width=3)
        a=69 if enabled else 12
        pen.ellipse((a,12,a+42,54),fill='#132230' if enabled else TEXT)
        images.append(ImageTk.PhotoImage(im.resize((42,22),Image.Resampling.LANCZOS)))
    btn=tk.Checkbutton(parent,variable=var,indicatoron=False,image=images[0],selectimage=images[1],
        bg=parent['bg'],selectcolor=parent['bg'],activebackground=parent['bg'],cursor='hand2',
        bd=0,highlightthickness=0,relief='flat',offrelief='flat',command=command)
    btn.images=images
    btn.place(x=x,y=y,width=44,height=24)
    return btn

def label(parent,x,y,title,size=13,color=SUB,bold=False):
    obj=tk.Label(parent,bg=parent['bg'],text=title,fg=color,font=('Microsoft YaHei UI',-size,'bold' if bold else 'normal'),anchor='w')
    obj.place(x=x,y=y)
    return obj
