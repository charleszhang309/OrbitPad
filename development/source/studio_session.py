"""Persistent configuration with all-or-nothing edits and independent master switches."""
from __future__ import annotations
import copy
from datetime import datetime
from pathlib import Path
import hashlib
import json
import shutil
import os
import pad_profiles as pf
import studio_schema as model

def system_language():
    if os.name=='nt':
        import ctypes
        return 'zh' if ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3ff==4 else 'en'
    return 'en'

def load():
    fresh=not pf.CONFIG.is_file()
    cfg=pf.validate(model.migrate(pf.load(),fresh=fresh))
    if fresh and system_language()=='en':
        from studio_words import EN
        cfg['language']='en'
        for prompt in cfg['prompts'].values():
            prompt[1]=EN.get(prompt[1],prompt[1])
    return cfg

def fingerprint():
    return hashlib.sha256(pf.CONFIG.read_bytes()).digest() if pf.CONFIG.is_file() else None

def backup():
    if not pf.CONFIG.is_file():return None
    folder=pf.CONFIG.parent/'backups'
    folder.mkdir(exist_ok=True)
    path=folder/('pad-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')+'.json')
    shutil.copy2(pf.CONFIG,path)
    return path

def persist(cfg):
    if pf.CONFIG.is_file():
        old=json.loads(pf.CONFIG.read_text('utf8'))
        if old.get('schema_version',0)<4:backup()
    return pf.save(cfg)

class Draft:
    def __init__(self,cfg,write=True):
        self.write=write
        self.stamp=fingerprint() if write else None
        self.cfg=copy.deepcopy(cfg)
        self.base=copy.deepcopy(cfg)
        self.undo=[];self.redo=[]
    def save(self,value):
        result=pf.validate(copy.deepcopy(value))
        if self.write:
            if fingerprint()!=self.stamp:raise ValueError('配置文件已在其他位置修改，请先导出草稿再重新打开')
            result=persist(result)
            self.stamp=fingerprint()
        self.base=copy.deepcopy(result)
        return result
    def record(self,old):
        if old==self.cfg:return
        self.undo=(self.undo+[old])[-40:]
        self.redo.clear()
    def step(self,redo=False):
        src,dst=(self.redo,self.undo) if redo else (self.undo,self.redo)
        if not src:return False
        dst.append(self.cfg)
        self.cfg=src.pop()
        return True
    def master(self,key,value):
        if key not in ('keyboard_enabled','mouse_enabled') or type(value) is not bool:
            raise ValueError('输入开关配置无效')
        self.save(dict(self.base,**{key:value}))
        for cfg in (self.cfg,*self.undo,*self.redo):cfg[key]=value
    def replace(self,obj):
        cfg=pf.validate(model.migrate(pf.validate(copy.deepcopy(obj))))
        # Immediate device switches are independent of the undo stack.
        for k in ('keyboard_enabled','mouse_enabled'):cfg[k]=self.base[k]
        self.cfg=cfg
    def apply(self):
        self.cfg=self.save(self.cfg)
        self.undo.clear();self.redo.clear()
    def discard(self):
        self.cfg=copy.deepcopy(self.base)
        self.undo.clear();self.redo.clear()
