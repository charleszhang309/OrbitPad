"""Local image thumbnails. Never retain file paths."""
import base64,io
from functools import lru_cache
from PIL import Image,ImageOps
from pathlib import Path

def encode(path):
    if Path(path).stat().st_size>8000000:raise ValueError('图标文件请小于 8 MB')
    with Image.open(path,formats=['PNG','JPEG','ICO','WEBP']) as src:
        if max(src.size)>4096:raise ValueError('图标尺寸过大')
        icon=ImageOps.contain(src.convert('RGBA'),(64,64),Image.Resampling.LANCZOS)
        data=io.BytesIO()
        icon.save(data,'PNG')
        return base64.b64encode(data.getvalue()).decode('ascii')

@lru_cache(128)
def thumb(value,size):
    if not value or len(value)>40000:return None
    try:
        with Image.open(io.BytesIO(base64.b64decode(value)),formats=['PNG']) as src:
            if max(src.size)>64:return None
            return ImageOps.contain(src.convert('RGBA'),(size,size),Image.Resampling.LANCZOS)
    except (OSError,ValueError):return None
