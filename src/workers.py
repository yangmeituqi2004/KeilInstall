# -*- coding: utf-8 -*-
"""后台任务：提权安装、索引扫描都放线程里跑，主线程只收信号。

提权对话框（UAC）必须由后台线程自己弹，主线程保持响应；
因此这里用 QThread + 普通 python 线程都可以，这里用 threading 最简单。
"""
from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QObject, Signal

import core


class Task(QObject):
    done = Signal(object)      # core.RunResult
    tick = Signal(str)         # 过程消息

    def __init__(self, parent=None):
        super().__init__(parent)
        self._thread: threading.Thread | None = None

    def run(self, fn: Callable[[Callable[[str], None]], core.RunResult]):
        def body():
            try:
                res = fn(lambda m: self.tick.emit(m))
            except Exception as exc:                      # noqa: BLE001
                res = core.RunResult(False, f"任务异常：{exc}")
            self.done.emit(res)

        self._thread = threading.Thread(target=body, daemon=True)
        self._thread.start()


def install_task(path: Path, params: str = ""):
    """返回一个可交给 Task.run 的函数。"""
    def fn(emit: Callable[[str], None]) -> core.RunResult:
        emit(f"以管理员权限启动 {path.name}")
        return core.run_elevated(path, params, wait=True)
    return fn


def index_task(quick: bool = True):
    """扫盘找 UV4.exe。返回的 RunResult.exit_code 复用为「找到的处数」。"""
    def fn(emit: Callable[[str], None]) -> core.RunResult:
        emit("扫描各磁盘查找 UV4.exe")
        found = core.find_uv4(quick=quick)
        core.save_uv4_index(found)
        return core.RunResult(True, f"共找到 {len(found)} 处",
                              len(found), 0.0)
    return fn


def plain_task(path: Path, params: str = ""):
    """不提权，直接 Popen，等待退出码。"""
    def fn(emit: Callable[[str], None]) -> core.RunResult:
        emit(f"启动 {path.name}")
        return core.run_plain(path, params)
    return fn


def download_task(url: str, dest: Path):
    """下载一个 .pack 到 dest，过程中持续 emit 进度。"""
    def fn(emit: Callable[[str], None]) -> core.RunResult:
        emit(f"开始下载 {dest.name}")
        return core.download_pack(url, dest, emit)
    return fn
