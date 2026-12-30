"""Offline host core. JSON lines in, proposed frames out. No hardware access."""

import json, sys

STATES = {
    "idle": (5, 32, 0, 0),
    "running": (4, 100, 150, 225),
    "waiting": (5, 140, 28, 255),
    "done": (5, 80, 85, 255),
    "error": (4, 145, 0, 255),
}


LABELS = {
    "idle": "空闲 · 白色低亮",
    "running": "运行中 · 蓝色呼吸",
    "waiting": "等待审批 · 橙色常亮",
    "done": "已完成 · 绿色常亮",
    "error": "失败 · 红色呼吸",
}


def preview(state):
    if state not in STATES:
        return dict(label="离线 · 无灯光指令", frames=[])
    _, frames = changes({}, state)
    return dict(label=LABELS[state], frames=[p[:5].hex(" ") for p in frames])


def packet(*args):
    return bytes(args).ljust(32, b"\0")


def changes(previous, state):
    mode, brightness, hue, sat = STATES[state]
    new = {4: (hue, sat), 1: (brightness,), 2: (mode,)}
    return new, [
        packet(7, 2, key, *value)
        for key, value in new.items()
        if previous.get(key) != value
    ]


class Bridge:
    def __init__(self):
        self.active = "codex"
        self.last = {}
        self.states = {}

    def update(self, e):
        agent = e["agent"]
        if agent not in ("codex", "claude"):
            raise ValueError(agent)
        if "state" in e:
            assert e["state"] in STATES
            self.states[agent] = e["state"]
        if e.get("select"):
            self.active = agent
        if e.get("reconnect"):
            self.last = {}
        state = self.states.get(self.active, "idle")
        self.last, frames = changes(self.last, state)
        return dict(active=self.active, state=state, preview=[x.hex() for x in frames])


if __name__ == "__main__":
    bridge = Bridge()
    for line in sys.stdin:
        print(json.dumps(bridge.update(json.loads(line))))
