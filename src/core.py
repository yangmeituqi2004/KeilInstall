# -*- coding: utf-8 -*-
"""内核逻辑：资源定位、提权安装、注册表检测、串口枚举、UV4 索引、配置与日志。

界面层只调用这里的函数，不直接碰 ctypes / winreg。
"""
from __future__ import annotations

import ctypes
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

if sys.platform == "win32":
    import winreg
else:  # 便于在非 Windows 上做静态检查
    winreg = None  # type: ignore

APP_NAME = "Keil 装机助手"
APP_VERSION = "2.4.0"
APP_ID = "KeilTool"

# ---------- 路径 ----------
def app_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _resolve_assets(base: Path) -> Path:
    """优先用 exe 自己目录下的 assets；其次上一级；最后退回源码树。

    这样 dist\\KeilTool.exe + dist\\assets 能直接跑，root\\KeilTool.exe 也能跑。
    """
    for cand in (base / "assets", base.parent / "assets"):
        if (cand / "Keil").is_dir() or (cand / "CH340").is_dir():
            return cand
    return base / "assets"


ROOT = app_dir()
ASSETS = _resolve_assets(ROOT)
KEIL_INSTALLER = ASSETS / "Keil" / "MDK524a.EXE"
CH340_INSTALLER = ASSETS / "CH340" / "SETUP.EXE"
FIX_DIR = ASSETS / "CH340" / "安装失败解决办法"
FIX_README = FIX_DIR / "说明.txt"
TOOLS_DIR = ASSETS / "Tools"
DOCS_DIR = ASSETS / "Documents"
PACKS_DIR = ASSETS / "Packs"
UV4_INDEX = ROOT / "uv4_index.json"

FIX_GROUPS = [
    ("WIN8&10-64", "Win8 / 10 / 11 · 64 位"),
    ("Win7-64", "Win7 · 64 位"),
    ("Win7(XP共用)-32", "Win7 / XP · 32 位"),
]

FIX_TEXT = (
    "如果安装过程中，提示：预安装成功 且 无法正常使用USB串口。\n"
    "那么请手动将 serenum.sys 和 serial.sys 这两个文件，拷贝到：\n"
    r"C:\Windows\System32\drivers" "\n"
    "文件夹下。\n"
    "如果该文件夹下本来就有这两个文件，提示无法替换，那么请先删除这两个原有的文件，"
    "再拷贝过去即可。\n然后再试试。\n"
    "一般就可以解决串口无法安装/使用的问题了。\n"
    "Win7(XP共用)-32，适合32位WIN7/XP系统。\n"
    "Win7-64，适合64位WIN7系统。\n"
    "WIN8&10-64，适合64位WIN8/10系统。"
)


# ---------- 配置 ----------
def config_path() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / APP_ID / "config.json"


def today_stamp() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def log_dir() -> Path:
    base = os.environ.get("APPDATA") or str(Path.home())
    return Path(base) / APP_ID / "logs"


SILENT_ARGS = ""

DEFAULT_CONFIG = {
    "assets_dir": "",          # 空 = 用程序自带 assets
    "keil_dir": r"C:\Keil_v5",
    "auto_elevate": True,
    "auto_verify": True,
    "silent_extra": False,
    "minimize_to_tray": True,
    "log_limit": 300,
    # 勾选的 STM32 器件支持包（键对应 packs.FAMILIES 的 key）
    "pack_keys": ["stm32f1xx", "stm32f4xx"],
}


def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    try:
        raw = json.loads(config_path().read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k in cfg:
                if k in raw:
                    cfg[k] = raw[k]
    except (OSError, ValueError):
        pass
    return cfg


def save_config(cfg: dict) -> None:
    p = config_path()
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        pass


# ---------- 小工具 ----------
def human_size(n: int) -> str:
    if n <= 0:
        return "—"
    for unit, base in (("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)):
        if n >= base:
            v = n / base
            return f"{v:.0f} {unit}" if v >= 10 else f"{v:.1f} {unit}"
    return f"{n} B"


def read_text_auto(path: Path) -> str:
    data = path.read_bytes()
    for enc in ("utf-8-sig", "gb18030"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def python_runtime() -> str:
    """返回「Python x.y.z · PySide6 a.b.c」形式的运行时描述。"""
    pv = f"Python {sys.version_info.major}.{sys.version_info.minor}." \
         f"{sys.version_info.micro}"
    try:
        import PySide6
        qv = ".".join(str(x) for x in PySide6.__version_info__)
        return f"{pv} · PySide6 {qv}"
    except Exception:               # noqa: BLE001
        return pv


def is_admin() -> bool:
    if sys.platform != "win32":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def windows_label() -> str:
    """Windows 11 23H2 · x64 这样的人类可读串。"""
    if sys.platform != "win32":
        return "非 Windows"
    name, build = "Windows", ""
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\Microsoft\Windows NT\CurrentVersion",
        ) as k:
            def q(n, d=""):
                try:
                    return winreg.QueryValueEx(k, n)[0]
                except OSError:
                    return d
            product = str(q("ProductName", "Windows 10"))
            build = str(q("CurrentBuildNumber", ""))
            disp = str(q("DisplayVersion", "")) or str(q("ReleaseId", ""))
    except OSError:
        product, disp = "Windows", ""
    if product.startswith("Windows 10") and build.isdigit() and int(build) >= 22000:
        product = "Windows 11"
    name = product
    parts = [name]
    if disp:
        parts.append(disp)
    arch = "x64" if sys.maxsize > 2 ** 32 else "x86"
    text = " ".join(parts) + f" · {arch}"
    return text.strip()


# ---------- 提权执行 ----------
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


@dataclass
class RunResult:
    ok: bool
    message: str
    exit_code: int | None = None
    seconds: float = 0.0


def run_elevated(path: Path | str, params: str = "", wait: bool = True) -> RunResult:
    """以管理员权限启动并等待结束（触发 UAC）。"""
    path = Path(path)
    if sys.platform != "win32":
        return RunResult(False, "仅支持 Windows 平台")
    if not path.exists():
        return RunResult(False, f"找不到文件：{path}")
    started = datetime.now()
    sei = SHELLEXECUTEINFOW()
    sei.cbSize = ctypes.sizeof(sei)
    sei.fMask = 0x00000040 if wait else 0x00000000  # SEE_MASK_NOCLOSEPROCESS
    sei.lpVerb = "runas"
    sei.lpFile = str(path)
    sei.lpParameters = params or None
    sei.lpDirectory = str(path.parent)
    sei.nShow = 1
    ok = ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei))
    if not ok:
        err = ctypes.get_last_error()
        if err == 1223:
            return RunResult(False, "已取消管理员授权")
        return RunResult(False, f"启动失败，错误码 {err}")
    if not wait or not sei.hProcess:
        return RunResult(True, "已启动")
    k32 = ctypes.windll.kernel32
    k32.WaitForSingleObject.argtypes = [ctypes.c_void_p, ctypes.c_ulong]
    k32.WaitForSingleObject.restype = ctypes.c_ulong
    k32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    k32.WaitForSingleObject(sei.hProcess, 0xFFFFFFFF)
    code = ctypes.c_ulong(0)
    k32.GetExitCodeProcess(sei.hProcess, ctypes.byref(code))
    k32.CloseHandle(sei.hProcess)
    secs = (datetime.now() - started).total_seconds()
    if code.value == 0:
        return RunResult(True, "安装程序已正常结束（退出码 0）", 0, secs)
    return RunResult(False, f"安装程序退出码 {code.value}，请检查安装窗口中的提示",
                     int(code.value), secs)


def open_path(path: Path) -> RunResult:
    """在资源管理器中打开目录或选中文件。"""
    p = Path(path)
    if not p.exists():
        return RunResult(False, f"路径不存在：{p}")
    try:
        if p.is_dir():
            os.startfile(str(p))          # type: ignore[attr-defined]
        else:
            subprocess.Popen(["explorer", "/select,", str(p)], close_fds=True)
        return RunResult(True, "已打开")
    except OSError as exc:
        return RunResult(False, f"打开失败：{exc}")


def run_plain(path: Path | str, params: str = "") -> RunResult:
    """以当前权限启动外部程序，不等待（用于 Tools 里的附加程序）。"""
    path = Path(path)
    if not path.exists():
        return RunResult(False, f"找不到文件：{path}")
    try:
        subprocess.Popen(
            [str(path), *([params] if params else [])],
            cwd=str(path.parent),
            close_fds=True,
        )
        return RunResult(True, "已启动")
    except OSError as exc:
        return RunResult(False, f"启动失败：{exc}")


def run_shell(path: Path | str) -> RunResult:
    """交给系统默认关联程序：.pack → CMSIS Pack Installer，.pdf → 阅读器。"""
    p = Path(path)
    if not p.exists():
        return RunResult(False, f"找不到文件：{p}")
    try:
        os.startfile(str(p))          # type: ignore[attr-defined]
        return RunResult(True, "已交给系统打开")
    except OSError as exc:
        return RunResult(False, f"打开失败：{exc}")


def open_url(url: str) -> RunResult:
    """用默认浏览器打开网址。"""
    if not url.lower().startswith(("http://", "https://")):
        return RunResult(False, f"不是有效网址：{url}")
    try:
        os.startfile(url)             # type: ignore[attr-defined]
        return RunResult(True, "已在浏览器中打开")
    except OSError as exc:
        return RunResult(False, f"打开失败：{exc}")


# ---------- Keil 检测 ----------
KEIL_KEYS = (
    (r"SOFTWARE\Keil\Products\MDK", "Path"),
    (r"SOFTWARE\WOW6432Node\Keil\Products\MDK", "Path"),
)


def keil_registry() -> tuple[bool, str]:
    """返回 (是否写入注册表, 记录的安装路径)。"""
    if sys.platform != "win32":
        return False, ""
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for sub, val in KEIL_KEYS:
            try:
                with winreg.OpenKey(hive, sub) as k:
                    data, _ = winreg.QueryValueEx(k, val)
                return True, str(data)
            except OSError:
                continue
    return False, ""


def uv4_from_registry() -> list[str]:
    found: list[str] = []
    ok, path = keil_registry()
    if ok and path:
        base = Path(path)
        for cand in (base / "UV4" / "UV4.exe",
                     base.parent / "UV4" / "UV4.exe",
                     base.parent.parent / "UV4" / "UV4.exe"):
            if cand.exists():
                found.append(str(cand))
                break
    return found


def _skip_dirs() -> set[str]:
    return {
        "$Recycle.Bin", "System Volume Information", "Windows", "AppData",
        "node_modules", ".git", "__pycache__", "Recovery", "ProgramData",
        "MSOCache", "Config.Msi", "System32",
    }


def _walk_uv4(roots: list[str], max_depth: int | None) -> list[str]:
    skip = _skip_dirs()
    is_junction = getattr(os.path, "isjunction", lambda _p: False)
    found: set[str] = set()
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(
            root, topdown=True, onerror=lambda _e: None
        ):
            if max_depth is not None:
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


def local_drives() -> list[str]:
    if sys.platform != "win32":
        return []
    bits = ctypes.windll.kernel32.GetLogicalDrives()
    out = []
    for i in range(26):
        if bits & (1 << i):
            root = f"{chr(65 + i)}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(root) in (2, 3):
                out.append(root)
    return out


def find_uv4(quick: bool = True) -> list[str]:
    """quick=True：注册表 + 各盘前 4 层；False：全盘。"""
    found = set(uv4_from_registry())
    drives = local_drives()
    if quick:
        found |= set(_walk_uv4(drives, 4))
    else:
        found |= set(_walk_uv4(drives, None))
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


def uv4_version(exe: str) -> str:
    """从 PE 版本资源读 UV4 版本号，失败返回空串。"""
    if sys.platform != "win32" or not exe:
        return ""
    try:
        size = ctypes.windll.version.GetFileVersionInfoSizeW(exe, None)
        if not size:
            return ""
        buf = ctypes.create_string_buffer(size)
        if not ctypes.windll.version.GetFileVersionInfoW(exe, 0, size, buf):
            return ""
        r = ctypes.c_void_p()
        ln = ctypes.c_uint()
        if not ctypes.windll.version.VerQueryValueW(
            buf, "\\", ctypes.byref(r), ctypes.byref(ln)
        ):
            return ""
        class FIXED(ctypes.Structure):
            _fields_ = [
                ("dwSignature", ctypes.c_ulong),
                ("dwStrucVersion", ctypes.c_ulong),
                ("dwFileVersionMS", ctypes.c_ulong),
                ("dwFileVersionLS", ctypes.c_ulong),
                ("dwProductVersionMS", ctypes.c_ulong),
                ("dwProductVersionLS", ctypes.c_ulong),
                ("dwFileFlagsMask", ctypes.c_ulong),
                ("dwFileFlags", ctypes.c_ulong),
                ("dwFileOS", ctypes.c_ulong),
                ("dwFileType", ctypes.c_ulong),
                ("dwFileSubtype", ctypes.c_ulong),
                ("dwFileDateMS", ctypes.c_ulong),
                ("dwFileDateLS", ctypes.c_ulong),
            ]
        ffi = ctypes.cast(r, ctypes.POINTER(FIXED)).contents
        ms, ls = ffi.dwFileVersionMS, ffi.dwFileVersionLS
        return f"{ms >> 16}.{(ms >> 0) & 0xFFFF}.{ls >> 16}"
    except Exception:
        return ""


# ---------- CH340 / 串口 ----------
CH340_VIDS = {"1A86"}


@dataclass
class PortInfo:
    port: str
    device: str
    vid_pid: str = ""
    status: str = "ok"        # ok / idle / missing
    note: str = ""


def enumerate_ports() -> list[PortInfo]:
    """读 SERIALCOMM 拿串口清单，再扫 USB 枚举补设备名与 CH340 归属。"""
    if sys.platform != "win32":
        return []
    ports: dict[str, PortInfo] = {}
    try:
        with winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM"
        ) as k:
            n = winreg.QueryInfoKey(k)[1]
            for i in range(n):
                try:
                    dev, val, _ = winreg.EnumValue(k, i)
                except OSError:
                    continue
                ports[str(val).upper()] = PortInfo(port=str(val), device=dev)
    except OSError:
        pass

    # 扫 USB 枚举里的 CH340（VID_1A86）
    ch_devices: list[tuple[str, str]] = []
    try:
        base = r"SYSTEM\CurrentControlSet\Enum\USB"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, base) as usb:
            for i in range(winreg.QueryInfoKey(usb)[1]):
                try:
                    name = winreg.EnumKey(usb, i)
                except OSError:
                    continue
                m = re.match(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", name.upper())
                if not m or m.group(1) not in CH340_VIDS:
                    continue
                friendly = ""
                try:
                    with winreg.OpenKey(
                        winreg.HKEY_LOCAL_MACHINE, f"{base}\\{name}"
                    ) as dk:
                        try:
                            friendly = str(winreg.QueryValueEx(dk, "FriendlyName")[0])
                        except OSError:
                            friendly = ""
                        for j in range(winreg.QueryInfoKey(dk)[1]):
                            try:
                                sub = winreg.EnumKey(dk, j)
                                with winreg.OpenKey(
                                    winreg.HKEY_LOCAL_MACHINE, f"{base}\\{name}\\{sub}"
                                ) as sk:
                                    fp = str(winreg.QueryValueEx(sk, "PortName")[0])
                                    ch_devices.append((friendly, fp))
                            except OSError:
                                continue
                except OSError:
                    continue
                if not ch_devices:
                    ch_devices.append((friendly or "USB-SERIAL CH340", ""))
    except OSError:
        pass

    for friendly, port in ch_devices:
        key = port.upper()
        if key in ports:
            ports[key].device = friendly or ports[key].device
            ports[key].vid_pid = "1A86:7523"
            ports[key].status = "ok"

    # 有 SERIALCOMM 但没对上 CH340 的，标注来源
    for p in ports.values():
        if p.device.upper().startswith(r"\DEVICE\SERIAL"):
            p.note = "主板内置"
            if p.status == "ok" and not p.vid_pid:
                p.status = "idle"

    out = sorted(ports.values(), key=lambda p: p.port)
    if not ch_devices:
        out.insert(0, PortInfo("未知", "USB2.0-Serial", "", "missing", "驱动未安装"))
    return out


def ch340_installed() -> bool:
    """驱动服务是否注册（CH341SER / CH343SER / usbser 任一）。"""
    if sys.platform != "win32":
        return False
    for svc in ("CH341SER", "CH343SER", "CH34XSER", "usbser"):
        try:
            with winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Services\{svc}"
            ) as k:
                winreg.QueryValueEx(k, "ImagePath")
            return True
        except OSError:
            continue
    return False


# ---------- 资源校验 ----------
@dataclass
class AssetItem:
    label: str
    path: Path
    note: str = ""


def asset_inventory(assets: Path) -> list[AssetItem]:
    return [
        AssetItem("MDK524a.EXE", assets / "Keil" / "MDK524a.EXE", "Keil 官方安装包"),
        AssetItem("c51v960a.exe", assets / "Keil" / "c51v960a.exe", "C51 编译器安装包"),
        AssetItem("SETUP.EXE", assets / "CH340" / "SETUP.EXE", "CH340 驱动"),
        AssetItem("PL23XX_v200.exe", assets / "CH340" / "PL23XX_v200.exe", "PL2303 驱动"),
        AssetItem("serenum.sys / serial.sys",
                  assets / "CH340" / "安装失败解决办法", "安装失败修复文件"),
        AssetItem("Tools 目录", assets / "Tools", "附加工具，自行放置"),
        AssetItem("Documents 目录", assets / "Documents", "手册与说明文档"),
        AssetItem("Packs 目录", packs_dir(assets), "已下载的 STM32 器件支持包"),
    ]


def fix_files(assets: Path) -> dict[str, list[tuple[str, int]]]:
    out: dict[str, list[tuple[str, int]]] = {}
    root = assets / "CH340" / "安装失败解决办法"
    for folder, _label in FIX_GROUPS:
        rows = []
        d = root / folder
        if d.is_dir():
            for f in sorted(d.iterdir()):
                if f.is_file():
                    rows.append((f.name, f.stat().st_size))
        out[folder] = rows
    return out


# ---------- 附加工具 ----------
TOOL_EXTS = (".exe",)


@dataclass
class ToolItem:
    """assets/Tools 里的一个可执行文件（含子目录里的）。"""

    path: Path
    name: str          # 显示名，去掉扩展名
    folder: str = ""   # 子目录名，根目录为空
    size: int = 0

    @property
    def ext(self) -> str:
        return self.path.suffix.lower()


def list_tools(assets: Path, recursive: bool = True) -> list[ToolItem]:
    """扫 assets/Tools（含一级子目录）里的可执行文件。

    原来只扫根目录，导致 Mcuisp/mcuisp.exe 这类工具被漏掉。
    """
    d = assets / "Tools"
    if not d.is_dir():
        return []
    out: list[ToolItem] = []
    walker = d.rglob("*") if recursive else d.glob("*")
    for p in walker:
        if not p.is_file() or p.suffix.lower() not in TOOL_EXTS:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        rel = p.parent.relative_to(d)
        out.append(ToolItem(p, p.stem, "" if rel == Path(".") else rel.as_posix(), size))
    out.sort(key=lambda t: (t.folder, t.name.lower()))
    return out


# ---------- 文档 ----------
DOC_KINDS = {
    ".pdf": "PDF",
    ".doc": "Word",
    ".docx": "Word",
    ".txt": "文本",
    ".chm": "帮助",
    ".xls": "表格",
    ".xlsx": "表格",
    ".ppt": "幻灯片",
    ".pptx": "幻灯片",
    ".zip": "压缩包",
    ".rar": "压缩包",
}


@dataclass
class DocItem:
    path: Path
    title: str         # 去掉扩展名的文件名
    kind: str = ""     # PDF / Word / 文本 …
    size: int = 0
    topic: str = ""    # 粗分类：STC / Keil / 通用

    @property
    def ext(self) -> str:
        return self.path.suffix.lower()


def doc_topic(path: Path) -> str:
    n = path.name.lower()
    if "stc" in n or "宏晶" in path.name:
        return "STC"
    if "c51" in n or "keil" in n or "uv" in n:
        return "Keil"
    return "通用"


def list_docs(assets: Path) -> list[DocItem]:
    """扫 assets/Documents 里的资料（一级子目录也算）。"""
    d = assets / "Documents"
    if not d.is_dir():
        return []
    out: list[DocItem] = []
    for p in d.rglob("*"):
        if not p.is_file():
            continue
        kind = DOC_KINDS.get(p.suffix.lower())
        if not kind:
            continue
        try:
            size = p.stat().st_size
        except OSError:
            size = 0
        out.append(DocItem(p, p.stem, kind, size, doc_topic(p)))
    out.sort(key=lambda x: (x.topic != "STC", x.topic, x.title.lower()))
    return out


# ---------- 器件支持包 ----------
def packs_dir(assets: Path) -> Path:
    """已下载的 .pack 放在 assets/Packs 里，随资源目录一起搬走。"""
    return assets / "Packs"


def local_packs(assets: Path) -> dict[str, Path]:
    """返回 {文件名: 路径}，用于判断某族是否已经下过。"""
    d = packs_dir(assets)
    if not d.is_dir():
        return {}
    return {p.name: p for p in d.iterdir() if p.is_file() and p.suffix.lower() == ".pack"}


def installed_dfp_dir() -> Path | None:
    """Keil 的 Pack 安装目录（%LOCALAPPDATA%\\Arm\\Packs 或注册表里的 RTE 路径）。"""
    cands = []
    la = os.environ.get("LOCALAPPDATA")
    if la:
        cands.append(Path(la) / "Arm" / "Packs")
    for p in cands:
        if p.is_dir():
            return p
    return None


def installed_packs() -> list[str]:
    """列出 Keil 已安装的 DFP 目录名（形如 Keil.STM32F1xx_DFP.2.4.1）。"""
    root = installed_dfp_dir()
    if root is None:
        return []
    out: list[str] = []
    try:
        for vendor in root.iterdir():
            if not vendor.is_dir():
                continue
            for pkg in vendor.iterdir():
                if pkg.is_dir() and "_DFP" in pkg.name.upper():
                    out.append(pkg.name)
    except OSError:
        pass
    return sorted(out)


def download_pack(url: str, dest: Path, emit=None) -> RunResult:
    """把 .pack 下载到 dest（分块写，边下边回调进度）。"""
    import urllib.request

    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    started = datetime.now()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "KeilTool/2.4"})
        with urllib.request.urlopen(req, timeout=30) as resp, \
                open(tmp, "wb") as fh:
            total = int(resp.headers.get("Content-Length") or 0)
            got = 0
            last = -1
            while True:
                chunk = resp.read(262144)
                if not chunk:
                    break
                fh.write(chunk)
                got += len(chunk)
                if emit and total:
                    pct = int(got * 100 / total)
                    if pct != last and pct % 5 == 0:
                        last = pct
                        emit(f"{dest.name}  {pct}%  {human_size(got)} / {human_size(total)}")
        if total and got < total:
            tmp.unlink(missing_ok=True)
            return RunResult(False, f"下载不完整：{human_size(got)} / {human_size(total)}")
        tmp.replace(dest)
    except Exception as exc:                                  # noqa: BLE001
        tmp.unlink(missing_ok=True)
        return RunResult(False, f"下载失败：{exc}")
    secs = (datetime.now() - started).total_seconds()
    return RunResult(True, f"已保存 {dest.name}（{human_size(dest.stat().st_size)}）",
                     None, secs)


# ---------- 环境快照 ----------
@dataclass
class Env:
    keil_ok: bool = False
    keil_path: str = ""
    uv4: list[str] = field(default_factory=list)
    uv4_ver: str = ""
    ch340: bool = False
    admin: bool = False
    ports: list[PortInfo] = field(default_factory=list)
    checked_at: datetime = field(default_factory=datetime.now)


def probe_env(assets: Path, with_ports: bool = True) -> Env:
    ok, path = keil_registry()
    env = Env()
    env.keil_ok = ok
    env.keil_path = path
    env.uv4 = uv4_from_registry() if ok else []
    if env.uv4:
        env.uv4_ver = uv4_version(env.uv4[0])
    if not env.uv4 and UV4_INDEX.exists():
        try:
            data = json.loads(UV4_INDEX.read_text(encoding="utf-8"))
            env.uv4 = [p for p in data.get("paths", []) if Path(p).exists()]
            if env.uv4:
                env.uv4_ver = uv4_version(env.uv4[0])
        except (OSError, ValueError):
            pass
    env.ch340 = ch340_installed()
    env.admin = is_admin()
    if with_ports:
        env.ports = enumerate_ports()
    return env
