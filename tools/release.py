# -*- coding: utf-8 -*-
"""发布：把 dist\\KeilTool.exe 收进 release\\，并链接资源目录。

    python tools/release.py            # 用已构建好的 exe
    python tools/release.py --build    # 先 PyInstaller 再发布

assets 有 800 MB，不做复制：在 release\\ 下建目录联接（junction）指回项目
assets，双击 release\\KeilTool.exe 就能直接跑；要把整个文件夹发给别人时，
再手动把 assets 一起拷过去即可。
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DIST_EXE = ROOT / "dist" / "KeilTool.exe"
RELEASE = ROOT / "release"


def build() -> int:
    spec = ROOT / "build" / "KeilTool.spec"
    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
           "--distpath", str(ROOT / "dist"), "--workpath",
           str(ROOT / "build_temp2"), str(spec)]
    return subprocess.call(cmd)


def link_assets() -> None:
    src = ROOT / "assets"
    dst = RELEASE / "assets"
    if dst.exists():
        return
    try:
        subprocess.check_call(["cmd", "/c", "mklink", "/J", str(dst), str(src)],
                              stdout=subprocess.DEVNULL)
        print(f"已建立目录联接：{dst}  ->  {src}")
    except subprocess.CalledProcessError:
        print("目录联接失败，改为直接使用项目根目录的 assets/")


def main(argv: list[str]) -> int:
    if "--build" in argv:
        code = build()
        if code != 0:
            print("构建失败")
            return code
    if not DIST_EXE.exists():
        print(f"找不到 {DIST_EXE}，先运行 python tools/release.py --build")
        return 1
    RELEASE.mkdir(exist_ok=True)
    target = RELEASE / "KeilTool.exe"
    shutil.copy2(DIST_EXE, target)
    print(f"已复制 {target.name}  {target.stat().st_size / 1024 / 1024:.1f} MB")
    link_assets()
    idx = ROOT / "uv4_index.json"
    if idx.exists():
        shutil.copy2(idx, RELEASE / "uv4_index.json")
    print("发布完成：", RELEASE)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
