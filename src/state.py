# -*- coding: utf-8 -*-
"""应用状态：配置、环境快照、日志流。所有页面共享一个 Store。"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QObject, Signal

import core

LEVELS = ("info", "ok", "warn", "error", "done")


@dataclass
class LogRec:
    when: datetime
    msg: str
    level: str = "info"
    tag: str = "app"

    @property
    def clock(self) -> str:
        return self.when.strftime("%H:%M:%S")

    @property
    def level_text(self) -> str:
        return {"info": "信息", "ok": "完成", "warn": "警告",
                "error": "错误", "done": "完成"}[self.level]


class Store(QObject):
    log_added = Signal(object)
    logs_cleared = Signal()
    env_changed = Signal()
    config_changed = Signal()
    busy_changed = Signal(bool)
    # 全局轻提示：(文本, 级别 ok|warn|error)
    notified = Signal(str, str)

    def __init__(self):
        super().__init__()
        self.cfg = core.load_config()
        self.env = core.Env()
        self.logs: list[LogRec] = []
        self.busy = False
        self.started_at = datetime.now()
        self.last_scan: datetime | None = None

    # ---- 资源目录 ----
    @property
    def assets(self) -> Path:
        custom = str(self.cfg.get("assets_dir") or "").strip()
        if custom:
            p = Path(custom)
            if p.is_dir():
                return p
        return core.ASSETS

    # ---- 日志 ----
    def log(self, msg: str, level: str = "info", tag: str = "app") -> LogRec:
        rec = LogRec(datetime.now(), msg, level if level in LEVELS else "info", tag)
        self.logs.append(rec)
        limit = int(self.cfg.get("log_limit", 300) or 300)
        if len(self.logs) > limit:
            del self.logs[: len(self.logs) - limit]
        self.log_added.emit(rec)
        return rec

    def clear_logs(self):
        self.logs.clear()
        self.logs_cleared.emit()

    def notify(self, text: str, level: str = "ok"):
        """弹一条全局 toast（同时写一条日志，保证可回溯）。"""
        self.notified.emit(text, level if level in LEVELS else "ok")

    def export_log(self, path: Path) -> bool:
        try:
            lines = [f"{r.when:%Y-%m-%d %H:%M:%S} [{r.level_text}] {r.msg}"
                     for r in self.logs]
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return True
        except OSError:
            return False

    def log_text(self) -> str:
        return "\n".join(f"{r.when:%H:%M:%S} [{r.level_text}] {r.msg}"
                         for r in self.logs)

    # ---- 环境 ----
    @property
    def uv4_count(self) -> int:
        return len(self.env.uv4)

    def refresh_env(self, with_ports: bool = True) -> core.Env:
        self.env = core.probe_env(self.assets, with_ports)
        self.last_scan = datetime.now()
        self.env_changed.emit()
        return self.env

    def set_busy(self, busy: bool):
        if busy != self.busy:
            self.busy = busy
            self.busy_changed.emit(busy)

    # ---- 待处理项 ----
    def pending(self) -> list[str]:
        items = []
        if not self.env.keil_ok:
            items.append("Keil MDK")
        if not self.env.uv4:
            items.append("UV4 索引")
        if not self.env.ch340:
            items.append("CH340 驱动")
        missing = [p.port for p in self.env.ports if p.status == "missing"]
        if missing:
            items.append("串口设备")
        return items

    def save(self):
        core.save_config(self.cfg)
        self.config_changed.emit()
