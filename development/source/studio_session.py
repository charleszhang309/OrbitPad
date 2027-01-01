"""Persistent configuration with all-or-nothing edits and independent master switches."""
from __future__ import annotations
import copy
from datetime import datetime
from pathlib import Path
import hashlib
import json
import shutil
import os
import re
from tempfile import NamedTemporaryFile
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

SNAPSHOT_LIMIT=10

def snapshots():
    """List only files managed by Studio, separate from user and migration backups."""
    folder=pf.CONFIG.parent/'snapshots'
    if not folder.is_dir() or folder.is_symlink() or folder.is_junction():return []
    return sorted((p for p in folder.iterdir()
        if re.fullmatch(r'auto-[0-9]{8}-[0-9]{6}-[0-9]{6}\.json',p.name)
        and not p.is_symlink() and p.is_file()),reverse=True)

def snapshot(stamp):
    folder=pf.CONFIG.parent/'snapshots'
    folder.mkdir(exist_ok=True)
    if folder.is_symlink() or folder.is_junction():raise OSError(str(folder))
    # A retry after a failed save must not crowd earlier versions out of history.
    previous=snapshots()
    created=None
    if not (previous and previous[0].stat().st_size==pf.CONFIG.stat().st_size
            and hashlib.sha256(previous[0].read_bytes()).digest()==stamp):
        path=folder/datetime.now().strftime('auto-%Y%m%d-%H%M%S-%f.json')
        with NamedTemporaryFile(dir=folder,delete=False) as f:
            tmp=Path(f.name)
        try:
            shutil.copyfile(pf.CONFIG,tmp)
            if hashlib.sha256(tmp.read_bytes()).digest()!=stamp:
                raise ValueError('配置文件已在其他位置修改，请先导出草稿再重新打开')
            tmp.rename(path)
            created=path
        finally:
            tmp.unlink(missing_ok=True)
        previous.insert(0,path)
    return created,previous[SNAPSHOT_LIMIT:]

def read_snapshot(path):
    # Managed local history accepts the same profiles as pf.load(). The
    # size limits for external imports do not apply to an existing profile.
    if path not in snapshots():raise ValueError('此快照已不存在')
    with path.open(encoding='utf-8-sig') as source:
        return pf.validate(model.migrate(pf.validate(json.load(source))))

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
    def save(self,value,*,history=True):
        result=pf.validate(copy.deepcopy(value))
        if self.write:
            if fingerprint()!=self.stamp:raise ValueError('配置文件已在其他位置修改，请先导出草稿再重新打开')
            created=None
            expired=[]
            try:
                if history and self.stamp is not None and result!=self.base:
                    created,expired=snapshot(self.stamp)
                    if fingerprint()!=self.stamp:raise ValueError('配置文件已在其他位置修改，请先导出草稿再重新打开')
                result=persist(result)
            except Exception:
                if created is not None and fingerprint()==self.stamp:
                    created.unlink(missing_ok=True)
                raise
            self.stamp=fingerprint()
            # An old snapshot locked by a viewer can be pruned on a later save.
            for old in expired:
                try:old.unlink(missing_ok=True)
                except OSError:pass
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
        self.save(dict(self.base,**{key:value}),history=False)
        for cfg in (self.cfg,*self.undo,*self.redo):cfg[key]=value
    def replace(self,obj):
        cfg=pf.validate(model.migrate(pf.validate(copy.deepcopy(obj))))
        # Immediate device switches are independent of the undo stack.
        for k in ('keyboard_enabled','mouse_enabled'):cfg[k]=self.base[k]
        # A restored or imported file cannot grant address-bar access.
        if cfg.get('site_matching') and not self.cfg.get('site_matching'):
            cfg['site_matching']=False
        self.cfg=cfg
    def apply(self):
        self.cfg=self.save(self.cfg)
        self.undo.clear();self.redo.clear()
    def discard(self):
        self.cfg=copy.deepcopy(self.base)
        self.undo.clear();self.redo.clear()
