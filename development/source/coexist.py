"""Coexistence check for the previously installed Windows KINE controller."""
import json, os, time
from pathlib import Path

def check_controller(raw_path, *, home=None, local=None, resident=False):
    local = local or os.environ.get("LOCALAPPDATA")
    if not local:
        return
    home = Path(home or Path.home())
    hooks = Path(os.environ.get("CODEX_HOME") or home/".codex")/"hooks.json"
    status = Path(local)/"LK-KINE-Codex"/"data"/"status.json"
    try:
        beat = Path(local)/"KINEBridge03"/"data"/"heartbeat"
        if (not resident and "VID_36B0&PID_3124" in os.fsdecode(raw_path).upper()
                and beat.exists() and time.time()-beat.stat().st_mtime < 7):
            raise RuntimeError("桌面常驻联动正在运行，请先暂停联动")
        if hooks.exists() and "lk-kine-codex.exe" in hooks.read_text(encoding="utf-8-sig").lower():
            raise RuntimeError("旧版 LK-KINE-Codex Hook 已启用，暂停写灯")
        if status.exists() and time.time()-status.stat().st_mtime < 60:
            data = json.loads(status.read_text(encoding="utf-8-sig"))
            path = data.get("hardware",{}).get("path") or ""
            if path.casefold()==os.fsdecode(raw_path).casefold() and data.get("channel")==2:
                raise RuntimeError("过去 60 秒旧控制器仍访问同一状态灯，暂停写灯")
    except (OSError,ValueError,AttributeError) as e:
        raise RuntimeError("无法核实旧控制器状态，暂停写灯") from e
