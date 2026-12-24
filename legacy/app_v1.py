# -*- coding: utf-8 -*-
"""Keil 装机助手：柔光玻璃界面，一键安装 Keil / CH340 驱动。"""
from __future__ import annotations

import ctypes
import json
import os
import sys
if sys.platform == "win32":
    import winreg
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal, QRectF
from PySide6.QtGui import QColor, QFont, QPainter, QBrush, QCursor, QRadialGradient
from PySide6.QtWidgets import (
    QApplication, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QPlainTextEdit, QGraphicsDropShadowEffect, QMessageBox,
    QSizePolicy, QDialog,
)


# ---------- 资源路径 ----------
def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


ROOT = app_dir()
ASSETS = ROOT / "assets"
KEIL_INSTALLER = ASSETS / "Keil" / "MDK524a.EXE"
CH340_INSTALLER = ASSETS / "CH340" / "SETUP.EXE"
FIX_DIR = ASSETS / "CH340" / "安装失败解决办法"
FIX_README = FIX_DIR / "说明.txt"
FIX_TEXT = (
    "如果安装过程中，提示：预安装成功 且 无法正常使用USB串口。\n"
    "那么将，请手动将serenum.sys和serial.sys这两个文件，拷贝到："
    r"C:\Windows\System32\drivers" " 文件夹下。\n"
    "如果该文件夹下本来就有这两个文件，提示无法替换，那么请先删除这两个原有的文件，再拷贝过去即可。\n"
    "然后再试试。\n"
    "一般就可以解决串口无法安装/使用的问题了。\n"
    "Win7(XP共用)-32，适合32位WIN7/XP系统。\n"
    "Win7-64，适合64位WIN7系统。"
)
TOOLS_DIR = ASSETS / "Tools"
UV4_INDEX = ROOT / "uv4_index.json"


def read_text_auto(path: Path) -> str:
    """自动识别 UTF-8 / GB18030 编码的文本文件。"""
    data = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


# ---------- Windows 亚克力模糊 ----------
class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_uint),
        ("AnimationId", ctypes.c_int),
    ]


class WINDOW_COMPOSITION_ATTRIBUTE(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("pvData", ctypes.c_void_p),
        ("cbData", ctypes.c_int),
    ]


def enable_acrylic(hwnd: int) -> None:
    if sys.platform != "win32":
        return
    try:
        policy = ACCENT_POLICY(4, 2, 0x20F7FAFF, 0)
        attr = WINDOW_COMPOSITION_ATTRIBUTE(
            19, ctypes.addressof(policy), ctypes.sizeof(policy)
        )
        fn = ctypes.windll.user32.SetWindowCompositionAttribute
        fn.argtypes = [ctypes.c_void_p, ctypes.POINTER(WINDOW_COMPOSITION_ATTRIBUTE)]
        fn.restype = ctypes.c_bool
        fn(ctypes.c_void_p(int(hwnd)), ctypes.byref(attr))
    except Exception:
        pass


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


# ---------- 提权运行 ----------
class SHELLEXECUTEINFOW(ctypes.Structure):
    _fields_ = [
        ("cbSize", ctypes.c_ulong),
        ("fMask", ctypes.c_ulong),
        ("hwnd", ctypes.c_void_p),
        ("lpVerb", ctypes.c_wchar_p),
        ("lpFile", ctypes.c_wchar_p),
        ("lpParameters", ctypes.c_wchar_p),
        ("lpDirectory", ctypes.c_wchar_p),
        ("nShow", ctypes.c_int),
        ("hInstApp", ctypes.c_void_p),
        ("lpIDList", ctypes.c_void_p),
        ("lpClass", ctypes.c_wchar_p),
        ("hkeyClass", ctypes.c_void_p),
        ("dwHotKey", ctypes.c_ulong),
        ("hIcon", ctypes.c_void_p),
        ("hProcess", ctypes.c_void_p),
    ]


def run_elevated(path: Path, params: str = "") -> tuple[bool, str]:
    """以管理员权限启动并等待结束。返回 (是否成功启动并正常退出, 说明)。"""
    if sys.platform != "win32":
        return False, "仅支持 Windows 平台"
    if not path.exists():
        return False, f"找不到文件：{path}"
    sei = SHELLEXECUTEINFOW()
    sei.cbSize = ctypes.sizeof(sei)
    sei.fMask = 0x00000040  # SEE_MASK_NOCLOSEPROCESS
    sei.lpVerb = "runas"
    sei.lpFile = str(path)
    sei.lpParameters = params or None
    sei.lpDirectory = str(path.parent)
    sei.nShow = 1
    ok = ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei))
    if not ok:
        err = ctypes.get_last_error()
        if err == 1223:
            return False, "已取消管理员授权"
        return False, f"启动失败，错误码 {err}"
    if not sei.hProcess:
        return True, "已启动"
    kernel32 = ctypes.windll.kernel32
    kernel32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    kernel32.WaitForSingleObject.restype = ctypes.c_ulong
    kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    kernel32.WaitForSingleObject(sei.hProcess, 0xFFFFFFFF)
    code = ctypes.c_ulong(0)
    kernel32.GetExitCodeProcess(sei.hProcess, ctypes.byref(code))
    kernel32.CloseHandle(sei.hProcess)
    if code.value == 0:
        return True, "安装程序已正常结束（退出码 0）"
    return False, f"安装程序退出码 {code.value}，请检查安装窗口中的提示"


class InstallWorker(QThread):
    message = Signal(str)
    done = Signal(bool, str)

    def __init__(self, path: Path, label: str, params: str = ""):
        super().__init__()
        self.path, self.label, self.params = path, label, params

    def run(self):
        self.message.emit(f"正在启动：{self.label}")
        ok, detail = run_elevated(self.path, self.params)
        self.message.emit(detail)
        self.done.emit(ok, detail)


# ---------- UV4.exe 全盘索引 ----------
def local_drives() -> list[str]:
    """返回本机固定磁盘和可移动磁盘根目录。"""
    if sys.platform != "win32":
        return ["/"]
    bits = ctypes.windll.kernel32.GetLogicalDrives()
    result = []
    for i in range(26):
        if bits & (1 << i):
            root = f"{chr(65 + i)}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(root) in (2, 3):  # 可移动 / 固定
                result.append(root)
    return result


def registry_uv4() -> list[str]:
    """从注册表读取 Keil 安装路径，推导 UV4.exe 位置。"""
    found = []
    if sys.platform != "win32":
        return found
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for sub in (
            r"SOFTWARE\Keil\Products\MDK",
            r"SOFTWARE\WOW6432Node\Keil\Products\MDK",
        ):
            try:
                key = winreg.OpenKey(hive, sub)
                value, _ = winreg.QueryValueEx(key, "Path")
                root = Path(value).parent.parent / "UV4" / "UV4.exe"
                if root.exists():
                    found.append(str(root))
            except (OSError, ValueError):
                continue
    return found


def quick_scan_uv4(max_depth: int = 4) -> list[str]:
    """浅层快速定位：注册表 + 各磁盘前若干层目录。"""
    skip = {
        "$Recycle.Bin", "System Volume Information", "Windows", "AppData",
        "node_modules", ".git", "__pycache__", "Recovery",
    }
    is_junction = getattr(os.path, "isjunction", lambda _p: False)
    found = set(registry_uv4())
    for root in local_drives():
        for dirpath, dirnames, filenames in os.walk(root, topdown=True, onerror=lambda _e: None):
            try:
                depth = len(Path(dirpath).relative_to(root).parts)
            except ValueError:
                dirnames[:] = []
                continue
            if depth >= max_depth:
                dirnames[:] = []
            else:
                dirnames[:] = [
                    d for d in dirnames
                    if d not in skip and not is_junction(os.path.join(dirpath, d))
                ]
            if os.path.basename(dirpath).upper() == "UV4":
                for name in filenames:
                    if name.lower() == "uv4.exe":
                        found.add(str(Path(dirpath) / name))
    return sorted(found)


def scan_uv4(drives: list[str] | None = None) -> list[str]:
    """遍历本地磁盘，查找 UV4 目录下的 UV4.exe。"""
    skip = {
        "$Recycle.Bin", "System Volume Information", "Windows", "AppData",
        "node_modules", ".git", "__pycache__", "Recovery",
    }
    is_junction = getattr(os.path, "isjunction", lambda _p: False)
    found: set[str] = set()
    for root in (drives if drives is not None else local_drives()):
        for dirpath, dirnames, filenames in os.walk(root, topdown=True, onerror=lambda _e: None):
            dirnames[:] = [
                d for d in dirnames
                if d not in skip and not is_junction(os.path.join(dirpath, d))
            ]
            if os.path.basename(dirpath).upper() == "UV4":
                for name in filenames:
                    if name.lower() == "uv4.exe":
                        found.add(str(Path(dirpath) / name))
    return sorted(found)


def save_uv4_index(paths: list[str]) -> None:
    try:
        UV4_INDEX.write_text(
            json.dumps(
                {"updated": datetime.now().isoformat(timespec="seconds"), "paths": paths},
                ensure_ascii=False, indent=2,
            ),
            encoding="utf-8",
        )
    except OSError:
        pass


class SearchWorker(QThread):
    message = Signal(str)
    result = Signal(list)

    def run(self):
        self.message.emit("正在全盘索引 UV4/UV4.exe，请稍候…")
        paths = set(scan_uv4()) | set(quick_scan_uv4())
        merged = sorted(paths)
        save_uv4_index(merged)
        self.message.emit(f"索引完成，共 {len(merged)} 个 UV4.exe，已写入 uv4_index.json")
        self.result.emit(merged)


# ---------- 界面组件 ----------
class Deco(QWidget):
    """背景柔光斑点，不拦截鼠标。"""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        for cx, cy, r, color in (
            (0.08, 0.02, 260, (168, 199, 255, 105)),
            (0.94, 0.30, 300, (196, 178, 255, 95)),
            (0.52, 1.02, 320, (160, 226, 220, 80)),
        ):
            x, y = self.width() * cx, self.height() * cy
            g = QRadialGradient(x, y, r)
            g.setCenter(x, y)
            g.setFocalPoint(x, y)
            g.setRadius(r)
            g.setColorAt(0, QColor(*color))
            g.setColorAt(1, QColor(color[0], color[1], color[2], 0))
            p.setBrush(QBrush(g))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QRectF(x - r, y - r, r * 2, r * 2))


class Card(QFrame):
    def __init__(self, title: str, desc: str, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setColor(QColor(45, 65, 110, 32))
        shadow.setOffset(0, 5)
        self.setGraphicsEffect(shadow)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 12, 18, 12)
        lay.setSpacing(5)
        row = QHBoxLayout()
        t = QLabel(title)
        t.setObjectName("cardTitle")
        self.status = QLabel("就绪")
        self.status.setObjectName("status")
        row.addWidget(t)
        row.addStretch(1)
        row.addWidget(self.status)
        lay.addLayout(row)
        d = QLabel(desc)
        d.setObjectName("cardDesc")
        d.setWordWrap(True)
        lay.addWidget(d)
        self.buttons = QHBoxLayout()
        self.buttons.setSpacing(8)
        lay.addLayout(self.buttons)

    def add_button(self, text: str, callback, primary: bool = False, width: int = None):
        b = QPushButton(text)
        b.setObjectName("primary" if primary else "ghost")
        b.setCursor(QCursor(Qt.PointingHandCursor))
        b.clicked.connect(callback)
        if width:
            b.setFixedWidth(width)
        self.buttons.addWidget(b)
        self.buttons.addStretch(1)
        return b

    def set_status(self, text: str, kind: str = "idle"):
        self.status.setText(text)
        self.status.setProperty("kind", kind)
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)


class GlassWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowSystemMenuHint)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setFixedSize(960, 650)
        self.setFont(QFont("Microsoft YaHei UI", 10))
        self._drag = None
        self.worker = None
        self.searcher = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(14, 14, 14, 14)
        self.content = QFrame(self)
        self.content.setObjectName("content")
        outer.addWidget(self.content)

        c = QVBoxLayout(self.content)
        c.setContentsMargins(0, 0, 0, 0)
        c.setSpacing(0)
        self.deco = Deco(self.content)

        header = QWidget(self.content)
        header.setObjectName("header")
        h = QHBoxLayout(header)
        h.setContentsMargins(28, 18, 20, 10)
        title_box = QVBoxLayout()
        title = QLabel("Keil 装机助手")
        title.setObjectName("title")
        sub = QLabel("ARM 开发环境 · 一键部署")
        sub.setObjectName("subtitle")
        title_box.addWidget(title)
        title_box.addWidget(sub)
        h.addLayout(title_box)
        h.addStretch(1)
        self.admin_tag = QLabel()
        self.admin_tag.setObjectName("adminTag")
        h.addWidget(self.admin_tag)
        min_btn = QPushButton("—")
        min_btn.setObjectName("winbtn")
        min_btn.setFixedSize(30, 30)
        min_btn.clicked.connect(self.showMinimized)
        close_btn = QPushButton("×")
        close_btn.setObjectName("winbtn")
        close_btn.setFixedSize(30, 30)
        close_btn.clicked.connect(self.close)
        h.addWidget(min_btn)
        h.addWidget(close_btn)
        c.addWidget(header)

        body = QWidget(self.content)
        b = QHBoxLayout(body)
        b.setContentsMargins(28, 8, 28, 8)
        b.setSpacing(18)
        left = QVBoxLayout()
        left.setSpacing(10)
        self.keil_card = Card("安装 Keil MDK", "内置 MDK524a.EXE，点击后以管理员权限启动官方安装程序。")
        self.keil_card.add_button("一键安装 Keil", self.install_keil, True)
        self.keil_card.add_button("检查安装状态", self.check_keil)
        self.ch_card = Card("安装 CH340 驱动", "内置开发板串口驱动；安装失败时可使用内置修复方案。")
        self.ch_card.add_button("一键安装驱动", self.install_ch340, True)
        self.ch_card.add_button("打开失败解决办法", self.show_fix_readme)
        self.fix_card = Card("驱动修复文件", "内置 serenum.sys / serial.sys，可在文件资源管理器中按说明替换。")
        self.fix_card.add_button("打开修复目录", self.open_fix_dir)
        self.tools_card = Card("其他工具", "打开 assets/Tools 目录，自行管理与使用附加工具。")
        self.tools_card.add_button("打开工具目录", self.open_tools_dir)
        for card in (self.keil_card, self.ch_card, self.fix_card, self.tools_card):
            left.addWidget(card)
        b.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(8)
        log_panel = QWidget()
        log_panel.setFixedWidth(270)
        log_panel.setLayout(right)
        log_title = QLabel("运行日志")
        log_title.setObjectName("logTitle")
        right.addWidget(log_title)
        self.log = QPlainTextEdit()
        self.log.setObjectName("log")
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(300)
        right.addWidget(self.log, 1)
        b.addWidget(log_panel, 0)
        c.addWidget(body, 1)

        footer = QWidget(self.content)
        f = QHBoxLayout(footer)
        f.setContentsMargins(28, 0, 28, 14)
        note = QLabel("提示：安装过程中请在弹出的窗口中完成操作；本工具不会修改第三方程序内部逻辑。")
        note.setObjectName("footerNote")
        f.addWidget(note)
        c.addWidget(footer)

        self.log.appendPlainText(f"[{self.now()}] 工具已就绪，资源目录：{ASSETS}")
        if is_admin():
            self.admin_tag.setText("管理员权限")
            self.admin_tag.setProperty("ok", True)
        else:
            self.admin_tag.setText("标准权限 · 安装时将请求提权")
            self.admin_tag.setProperty("ok", False)
        self.admin_tag.style().unpolish(self.admin_tag)
        self.admin_tag.style().polish(self.admin_tag)

    @staticmethod
    def now() -> str:
        return datetime.now().strftime("%H:%M:%S")

    def write_log(self, text: str):
        self.log.appendPlainText(f"[{self.now()}] {text}")

    # 窗口拖拽
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event):
        if self._drag is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event):
        self._drag = None

    def showEvent(self, event):
        super().showEvent(event)
        enable_acrylic(int(self.winId()))

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = self.rect().adjusted(14, 14, -14, -14)
        for i in range(8, 0, -1):
            p.setBrush(QBrush(QColor(38, 58, 96, 8)))
            p.setPen(Qt.NoPen)
            p.drawRoundedRect(QRectF(r.adjusted(-i, -i + 2, i, i + 2)), 24 + i, 24 + i)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.deco.setGeometry(self.content.rect())
        self.deco.lower()

    def _start(self, path: Path, label: str, card: Card, params: str = ""):
        if self.worker and self.worker.isRunning():
            QMessageBox.information(self, "请稍候", "已有安装任务正在运行。")
            return
        if not path.exists():
            self.write_log(f"资源缺失：{path}")
            card.set_status("资源缺失", "error")
            return
        self.worker = InstallWorker(path, label, params)
        self.worker.message.connect(self.write_log)
        self.worker.done.connect(lambda ok, msg: self._on_done(ok, msg, card))
        self.worker.start()
        card.set_status("安装中…", "busy")

    def _on_done(self, ok: bool, msg: str, card: Card):
        card.set_status("已完成" if ok else "未完成", "ok" if ok else "error")
        self.write_log(("完成：" if ok else "失败：") + msg)

    def install_keil(self):
        self._start(KEIL_INSTALLER, "Keil MDK 5.24a", self.keil_card)

    def install_ch340(self):
        self._start(CH340_INSTALLER, "CH340 串口驱动", self.ch_card)

    def check_keil(self):
        """读取注册表并浅层扫描，定位 UV4.exe。"""
        self.write_log("正在定位 UV4.exe…")
        quick = quick_scan_uv4()
        if quick:
            self.keil_card.set_status(f"已找到 {len(quick)} 处", "ok")
            self._log_uv4_paths(quick)
            QMessageBox.information(
                self, "UV4.exe 定位结果",
                "已定位到以下位置：\n\n" + "\n".join(quick),
            )
        else:
            self.keil_card.set_status("未检测到", "error")
            self.write_log("未找到 UV4\\UV4.exe，请确认 Keil 安装位置。")

    def _log_uv4_paths(self, paths: list[str]):
        self.write_log("UV4.exe 索引结果：")
        for p in paths:
            self.write_log("  " + p)

    def _on_uv4_result(self, paths: list[str]):
        if paths:
            self.keil_card.set_status(f"已找到 {len(paths)} 处", "ok")
            self._log_uv4_paths(paths)
            QMessageBox.information(
                self, "UV4.exe 全盘索引结果",
                "已找到以下位置：\n\n" + "\n".join(paths)
                + f"\n\n索引已保存至：{UV4_INDEX}",
            )
        else:
            self.keil_card.set_status("未检测到", "error")
            self.write_log("全盘未找到 UV4\\UV4.exe，请确认 Keil 安装位置。")

    def open_fix_dir(self):
        if FIX_DIR.exists():
            os.startfile(str(FIX_DIR))
        else:
            self.write_log(f"修复目录不存在：{FIX_DIR}")

    def open_tools_dir(self):
        TOOLS_DIR.mkdir(parents=True, exist_ok=True)
        self.write_log(f"已打开工具目录：{TOOLS_DIR}")
        os.startfile(str(TOOLS_DIR))

    def show_fix_readme(self):
        if not FIX_README.exists():
            self.write_log(f"说明文件不存在：{FIX_README}")
            return
        text = FIX_TEXT
        self.write_log("已打开 CH340 安装失败解决办法")
        dlg = QDialog(self)
        dlg.setWindowTitle("CH340 安装失败解决办法")
        dlg.setMinimumSize(620, 360)
        lay = QVBoxLayout(dlg)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(12)
        view = QPlainTextEdit()
        view.setObjectName("fixText")
        view.setReadOnly(True)
        view.setPlainText(text)
        view.setAlignment(Qt.AlignLeft)
        lay.addWidget(view, 1)
        btn = QPushButton("知道了")
        btn.setObjectName("ghost")
        btn.setFixedWidth(100)
        btn.clicked.connect(dlg.accept)
        lay.addWidget(btn, 0, Qt.AlignRight)
        dlg.exec()


STYLE = """
#content { background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
    stop:0 rgba(255,255,255,240), stop:1 rgba(243,247,255,228));
    border: 1px solid rgba(255,255,255,200); border-radius: 22px; }
#title { font-size: 22px; font-weight: 700; color: #24304a; }
#subtitle { font-size: 11px; color: #7b87a3; margin-top: 2px; }
#adminTag { font-size: 10px; color: #9a6a3a; background: rgba(255,238,210,190);
    border: 1px solid rgba(245,205,150,180); border-radius: 10px; padding: 4px 10px; }
#adminTag[ok="true"] { color: #2b7a58; background: rgba(224,248,236,200);
    border-color: rgba(160,220,185,180); }
#winbtn { border: none; background: transparent; color: #73809b; font-size: 18px; border-radius: 8px; }
#winbtn:hover { background: rgba(220,228,245,180); color: #2a3550; }
#card { background: rgba(255,255,255,178); border: 1px solid rgba(255,255,255,225); border-radius: 16px; }
#cardTitle { font-size: 14px; font-weight: 700; color: #26314a; }
#cardDesc { font-size: 10px; color: #7d89a3; }
#status { font-size: 10px; color: #8d99b0; }
#status[kind="busy"] { color: #b48325; }
#status[kind="ok"] { color: #2d8a5c; }
#status[kind="error"] { color: #c15b5b; }
QPushButton#primary { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
    stop:0 #5b8def, stop:1 #7b6ddb); color: white; border: none;
    border-radius: 9px; padding: 7px 16px; font-size: 11px; font-weight: 600; }
QPushButton#primary:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:0,
    stop:0 #6d9bf3, stop:1 #8b7de7); }
QPushButton#primary:pressed { background: #5269c9; }
QPushButton#ghost { background: rgba(247,249,255,210); color: #4c5c7e;
    border: 1px solid rgba(198,210,235,190); border-radius: 9px;
    padding: 6px 14px; font-size: 11px; }
QPushButton#ghost:hover { background: rgba(232,239,255,235); color: #3550a0; }
#logTitle { font-size: 12px; font-weight: 700; color: #3d4a66; }
#log { background: rgba(255,255,255,168); border: 1px solid rgba(255,255,255,220);
    border-radius: 14px; color: #52617e; font-family: 'Consolas','Microsoft YaHei UI';
    font-size: 10px; padding: 10px; }
#fixText { background: rgba(255,255,255,235); border: 1px solid rgba(198,210,235,190);
    border-radius: 10px; color: #33405c; font-size: 12px; padding: 12px; }
#footerNote { font-size: 10px; color: #8a96ad; }
"""


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLE)
    w = GlassWindow()
    w.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
