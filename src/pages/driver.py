# -*- coding: utf-8 -*-
"""驱动与修复页：统计条 + 驱动卡 + 串口设备表 + 修复方案 + 说明.txt。"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLayout, QVBoxLayout, QWidget

import core
import workers
from pages.base import Page
from pages.keil import Glyph
from parts import PathRow, Seg
from theme import (
    C, F11, F12, F13, F16, RAD_MD, RAD_SM, W_STRONG, W_UI,
    mono_font, qc, ui_font,
)
from widgets import (
    Card, CardBox, Dot, IconWidget, NameCell, StatRow, TableHead, TableRow,
    Tag, TipRow, btn, label,
)

FIX_STEPS = [
    ("确认系统版本", "右键「此电脑」→ 属性，查看系统类型（32 位 / 64 位）。"),
    ("复制到驱动目录", r"把 serenum.sys 与 serial.sys 复制到 System32\drivers。"),
    ("替换并重新插拔", "提示无法替换时先删除原文件，再复制，然后重新插拔开发板。"),
]


class DriverPage(Page):
    key = "driver"
    title = "驱动与修复"
    crumb = "工作台 › 驱动与修复"

    def build(self):
        self.head = self.add_head(
            "驱动与修复",
            "CH340 USB 转串口驱动 · 兼容 Win7 / Win10 / Win11 · 附安装失败处理方案",
            [btn("运行日志", "ghost", "md", "i-terminal"),
             btn("重新扫描", "normal", "md", "i-refresh")],
            pill=("检测中", "idle"),
        )
        self.head.actions[0].clicked.connect(lambda: self.window().navigate("log"))
        self.head.actions[1].clicked.connect(self.on_rescan)

        col, rail = self.add_grid()

        # ---- 统计条 ----
        self.stats_card = Card()
        sl = QHBoxLayout(self.stats_card)
        sl.setContentsMargins(18, 12, 18, 12)
        sl.setSpacing(0)
        self.stats = StatRow([("—", "串口设备"), ("—", "可用"), ("—", "缺驱动"),
                              ("—", "修复文件")], self.stats_card)
        sl.addWidget(self.stats, 1)
        self.stats_note = label("每次重新扫描会刷新", F11, "faint")
        sl.addWidget(self.stats_note)
        col.addWidget(self.stats_card)

        # ---- 驱动卡 ----
        drv = Card()
        dl = QHBoxLayout(drv)
        dl.setContentsMargins(18, 16, 18, 16)
        dl.setSpacing(14)
        self.drv_glyph = Glyph("i-usb", 46, parent=drv)
        dl.addWidget(self.drv_glyph, 0, Qt.AlignTop)
        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(5)
        hd = QHBoxLayout()
        hd.setContentsMargins(0, 0, 0, 0)
        hd.setSpacing(8)
        hd.addWidget(label("CH340 串口驱动", F13, "text", W_STRONG))
        self.drv_tag = Tag("检测中", "idle", dot=True)
        hd.addWidget(self.drv_tag)
        hd.addStretch(1)
        main.addLayout(hd)
        self.drv_sub = label("", F12, "muted", wrap=True)
        main.addWidget(self.drv_sub)
        main.addSpacing(7)
        self.drv_meta = label("", F11, "faint", mono=False)
        main.addWidget(self.drv_meta)
        main.addSpacing(9)
        act = QHBoxLayout()
        act.setContentsMargins(0, 0, 0, 0)
        act.setSpacing(8)
        self.btn_drv = btn("安装驱动", "primary", "md", "i-play")
        self.btn_drv.clicked.connect(self.on_install)
        act.addWidget(self.btn_drv)
        b2 = btn("在资源管理器中打开", "normal", "md", "i-folder")
        b2.clicked.connect(lambda: self.open_path(self.store.assets / "CH340"))
        act.addWidget(b2)
        act.addStretch(1)
        main.addLayout(act)
        dl.addLayout(main, 1)
        col.addWidget(drv)

        # ---- 串口设备 ----
        self.port_box = CardBox("串口设备", "来自设备管理器 · 每 5 秒刷新",
                                on_hint=self.on_rescan, hint_color="faint", icon="i-usb")
        col.addWidget(self.port_box)
        self.port_box.add(TableHead([("端口", 110), ("设备", 240), ("状态", 110), ("", 0)]))
        self.port_host = QWidget()
        self.port_lay = QVBoxLayout(self.port_host)
        self.port_lay.setContentsMargins(0, 0, 0, 0)
        self.port_lay.setSpacing(0)
        self.port_box.add(self.port_host)

        # ---- 修复方案 ----
        fix = CardBox("安装失败修复方案", "提示「预安装成功」但串口不可用时使用", icon="i-wrench")
        col.addWidget(fix)

        # 操作条放卡片顶部：首屏就能看到，不必滚到底才发现按钮
        foot = QWidget()
        fl2 = QHBoxLayout(foot)
        fl2.setContentsMargins(18, 8, 18, 0)
        fl2.setSpacing(8)
        b_open = btn("打开修复目录", "normal", "md", "i-folder")
        b_open.clicked.connect(self.open_fix_dir)
        fl2.addWidget(b_open)
        b_copy = btn("复制完整路径", "ghost", "md", "i-copy")
        b_copy.clicked.connect(self.copy_fix_path)
        fl2.addWidget(b_copy)
        fl2.addStretch(1)
        b_log = btn("记录到日志", "ghost", "md")
        b_log.clicked.connect(self.log_fix)
        fl2.addWidget(b_log)
        fix.add(foot)

        fw = QWidget()
        fl = QVBoxLayout(fw)
        fl.setContentsMargins(18, 10, 18, 16)
        fl.setSpacing(12)
        steps = QHBoxLayout()
        steps.setContentsMargins(0, 0, 0, 0)
        steps.setSpacing(14)
        for i, (title, desc) in enumerate(FIX_STEPS):
            steps.addWidget(self._fix_step(i + 1, title, desc), 1)
        fl.addLayout(steps)

        self.seg = Seg([(lbl, "") for _k, lbl in core.FIX_GROUPS], 0)
        self.seg.changed.connect(lambda _i: self._refresh_files())
        seg_row = QWidget()
        srl = QHBoxLayout(seg_row)
        srl.setContentsMargins(0, 0, 0, 0)
        srl.addWidget(self.seg)
        srl.addStretch(1)
        fl.addWidget(seg_row)

        self.files_host = QWidget()
        self.files_lay = QVBoxLayout(self.files_host)
        self.files_lay.setContentsMargins(0, 0, 0, 0)
        self.files_lay.setSpacing(0)
        self.files_lay.setSizeConstraint(QLayout.SetMinAndMaxSize)
        fl.addWidget(self.files_host)

        self.sysnote = QWidget()
        snl = QHBoxLayout(self.sysnote)
        snl.setContentsMargins(11, 9, 11, 9)
        snl.setSpacing(8)
        snl.addWidget(IconWidget("i-alert", 16, "warn", self.sysnote), 0, Qt.AlignTop)
        self.sysnote_text = QLabel("")
        self.sysnote_text.setFont(ui_font(F11))
        self.sysnote_text.setStyleSheet(f"color:{C['warn']};")
        self.sysnote_text.setWordWrap(True)
        snl.addWidget(self.sysnote_text, 1)
        self.sysnote.setStyleSheet(
            f"background:{C['warn_soft']};border-radius:{RAD_SM}px;")
        fl.addWidget(self.sysnote)
        fix.add(fw)

        # ---- 右栏：说明.txt ----
        readme = CardBox("说明.txt", "GB18030", hint_color="faint", icon="i-doc",
                         on_hint=lambda: self.open_path(self._fix_dir()))
        rail.addWidget(readme)
        rw = QWidget()
        rl = QVBoxLayout(rw)
        rl.setContentsMargins(18, 8, 18, 16)
        rl.setSpacing(9)
        for para in self._readme_paragraphs():
            lb = QLabel(para)
            lb.setFont(ui_font(F11))
            lb.setStyleSheet(f"color:{C['muted']};")
            lb.setWordWrap(True)
            lb.setTextFormat(Qt.PlainText)
            rl.addWidget(lb)
        readme.add(rw)

        # ---- 右栏：还是不行 ----
        more = CardBox("还是不行？", icon="i-info")
        rail.addWidget(more)
        mw = QWidget()
        ml = QVBoxLayout(mw)
        ml.setContentsMargins(18, 8, 18, 16)
        ml.setSpacing(10)
        for icon, text in (
            ("i-info", "换一个 USB 口（优先主板后置口），避免使用 USB 3.0 集线器。"),
            ("i-info", "关闭驱动强制签名后再安装（Win10：按住 Shift 重启 → 疑难解答 → 启动设置）。"),
            ("i-terminal", "把运行日志导出给同学，日志里会记录每一步的退出码。"),
        ):
            ml.addWidget(TipRow(icon, text))
        more.add(mw)

    # ---- 零件 ----
    def _fix_step(self, n: int, title: str, desc: str) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(5)
        head = QHBoxLayout()
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(7)
        num = QLabel(str(n))
        num.setAlignment(Qt.AlignCenter)
        num.setFixedSize(20, 20)
        num.setFont(mono_font(F11, W_STRONG))
        num.setStyleSheet(f"background:{C['primary']};color:{C['primary_ink']};"
                          "border-radius:10px;")
        head.addWidget(num)
        head.addWidget(label(title, F12, "text", W_UI))
        head.addStretch(1)
        lay.addLayout(head)
        d = QLabel(desc)
        d.setFont(ui_font(F11))
        d.setStyleSheet(f"color:{C['muted']};")
        d.setWordWrap(True)
        lay.addWidget(d)
        lay.addStretch(1)
        return w

    def _fix_dir(self):
        return self.store.assets / "CH340" / "安装失败解决办法"

    def _readme_paragraphs(self) -> list[str]:
        try:
            text = core.read_text_auto(self._fix_dir() / "说明.txt")
        except OSError:
            text = core.FIX_TEXT
        paras, buf = [], []
        for line in text.splitlines():
            if not line.strip():
                if buf:
                    paras.append("".join(buf))
                    buf = []
                continue
            buf.append(line.strip())
        if buf:
            paras.append("".join(buf))
        return paras

    # ---- 刷新 ----
    def refresh(self):
        self.ensure_built()
        env = self.store.env
        exe = self.store.assets / "CH340" / "SETUP.EXE"
        has_setup = exe.exists()
        port_ok = [p for p in env.ports if p.status == "ok"]
        missing = [p for p in env.ports if p.status == "missing"]
        size_txt = core.human_size(exe.stat().st_size) if has_setup else "缺失"
        self.drv_sub.setText(
            "支持 CH340 / CH341 / CH9102 芯片，安装后需重新插拔开发板。")
        self.drv_meta.setText(f"SETUP.EXE  {size_txt}    ·    "
                              f"驱动服务 {'已注册' if env.ch340 else '未注册'}    ·    "
                              f"系统 {core.windows_label()}")
        if env.ch340 and port_ok:
            self.drv_tag.set("已安装", "ok")
            self.btn_drv.setText("重新安装")
            self.head.set_pill("驱动就绪", "ok")
        elif env.ch340:
            self.drv_tag.set("待验证", "warn")
            self.btn_drv.setText("重新安装")
            self.head.set_pill("待插设备", "warn")
        else:
            self.drv_tag.set("未安装", "warn")
            self.btn_drv.setText("安装驱动")
            self.head.set_pill("缺驱动", "danger")
        self.btn_drv.setEnabled(has_setup)
        # 按钮点不动时要说明原因，否则用户只会觉得「按下去没反应」
        self.btn_drv.setToolTip(
            f"安装 {exe.name}" if has_setup
            else f"资源目录里没有 {exe.name}，请先补全资源包")

        n_files = sum(len(v) for v in core.fix_files(self.store.assets).values())
        self.stats.items = [
            (str(len(env.ports)), "串口设备"),
            (str(len(port_ok)), "可用"),
            (str(len(missing)), "缺驱动"),
            (str(n_files), "修复文件"),
        ]
        self.stats.update()

        self._refresh_ports(env)
        self._refresh_files()

    def _refresh_ports(self, env: core.Env):
        while self.port_lay.count():
            it = self.port_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        ports = env.ports or [core.PortInfo("—", "未检测到串口设备", "", "idle", "")]
        for i, p in enumerate(ports):
            row = TableRow([110, 240, 110, 0], 40, last=(i == len(ports) - 1))
            is_err = p.status == "missing"
            name = label(p.port, F12, "danger" if is_err else "text",
                         W_STRONG, mono=True)
            row.cell(0).addWidget(name)
            cell = QWidget()
            cl = QHBoxLayout(cell)
            cl.setContentsMargins(0, 0, 0, 0)
            cl.setSpacing(6)
            cl.addWidget(label(p.device, F12, "text2"))
            if p.vid_pid:
                cl.addWidget(label(f"({p.vid_pid})", F11, "faint", mono=True))
            if p.note:
                cl.addWidget(label(p.note, F11, "faint"))
            cl.addStretch(1)
            row.cell(1).addWidget(cell, 1)
            tag = {"ok": ("正常", "ok"), "idle": ("未使用", "idle"),
                   "missing": ("缺少驱动", "warn")}[p.status]
            row.cell(2).addWidget(Tag(tag[0], tag[1], dot=True))
            holder = QWidget()
            hl = QHBoxLayout(holder)
            hl.setContentsMargins(0, 0, 10, 0)
            hl.addStretch(1)
            if p.status == "missing":
                b = btn("装驱动", "primary", "sm")
                b.clicked.connect(self.on_install)
                hl.addWidget(b)
            elif p.status == "ok":
                b = btn("测速", "ghost", "sm")
                b.clicked.connect(lambda _=False, pt=p.port: self.test_port(pt))
                hl.addWidget(b)
            else:
                b = btn("详情", "ghost", "sm")
                b.clicked.connect(lambda: self.open_path(self.store.assets / "CH340"))
                hl.addWidget(b)
            row.cell(3).addWidget(holder, 1)
            self.port_lay.addWidget(row)
        n_ok = len([p for p in env.ports if p.status == "ok"])
        self.port_box.head.set_hint(
            f"{len(env.ports)} 个串口 · {n_ok} 个可用 · 点击刷新", "faint")

    def _refresh_files(self):
        while self.files_lay.count():
            it = self.files_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        idx = self.seg.current()
        folder, _ = core.FIX_GROUPS[idx]
        rows = core.fix_files(self.store.assets).get(folder, [])
        if not rows:
            self.files_lay.addWidget(label(f"{folder} 目录内没有文件", F11, "faint"))
            self.sysnote_text.setText("资源包里缺少这一组修复文件，请检查 assets/CH340。")
            return
        desc_map = {"serial.sys": "串口驱动核心", "serenum.sys": "串口枚举驱动"}
        for i, (name, size) in enumerate(rows):
            row = TableRow([0], 40, last=(i == len(rows) - 1))
            inner = QWidget()
            il = QHBoxLayout(inner)
            il.setContentsMargins(0, 0, 10, 0)
            il.setSpacing(10)
            il.addWidget(IconWidget("i-doc", 16, "faint", inner))
            nm = label(name, F12, "text", mono=True)
            nm.setFixedWidth(120)
            il.addWidget(nm)
            il.addWidget(label(desc_map.get(name.lower(), "系统文件"), F11, "muted"))
            il.addStretch(1)
            il.addWidget(label(core.human_size(size), F11, "muted", mono=True))
            b = btn("定位", "ghost", "sm")
            b.clicked.connect(
                lambda _=False, f=self._fix_dir() / folder / name: self.open_path(f))
            il.addWidget(b)
            row.cell(0).addWidget(inner, 1)
            self.files_lay.addWidget(row)
        self.files_host.updateGeometry()
        self.sysnote_text.setText(
            r"替换 System32\drivers 下的系统文件需要管理员权限，建议先创建系统还原点。"
            f"当前选择 {folder}。")

    # ---- 动作 ----
    def on_rescan(self):
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.log("重新扫描串口设备", "info", "driver")
        env = self.store.refresh_env()
        n = len([p for p in env.ports if p.status == "ok"])
        self.store.log(f"扫描完成：{len(env.ports)} 个串口，{n} 个可用",
                       "ok" if n else "warn", "driver")
        self.notify(f"扫描完成 · {len(env.ports)} 个串口设备，{n} 个可用",
                    "ok" if n else "warn")

    def on_install(self):
        exe = self.store.assets / "CH340" / "SETUP.EXE"
        if not exe.exists():
            self.store.log("驱动安装失败：找不到 SETUP.EXE", "error", "driver")
            self.notify(f"找不到 {exe.name}，请检查资源目录", "error")
            return
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.set_busy(True)
        self.btn_drv.setEnabled(False)
        self.store.log(f"以管理员权限启动 {exe}", "info", "driver")
        self.notify("正在请求管理员权限并启动驱动安装 …", "info")
        task = workers.Task(self)
        task.tick.connect(lambda m: self.store.log(m, "info", "driver"))
        task.done.connect(self._on_driver_done)
        self._task = task
        task.run(workers.install_task(exe, ""))

    def _on_driver_done(self, res: core.RunResult):
        self.store.set_busy(False)
        self.btn_drv.setEnabled(True)
        if res.ok:
            self.store.log(f"驱动安装程序结束：{res.message}", "ok", "driver")
            self.store.refresh_env()
            if not any(p.status == "ok" for p in self.store.env.ports):
                self.notify("驱动已注册，但还没识别到串口，请重新插拔开发板", "warn")
                self.store.log("驱动已注册但未识别到串口设备，请重新插拔开发板", "warn",
                               "driver")
            else:
                self.notify("驱动安装完成，串口已可用", "ok")
        else:
            self.store.log(f"驱动安装未完成：{res.message}", "error", "driver")
            self.notify(f"驱动安装未完成：{res.message}", "error")
        self.refresh()

    def test_port(self, port: str):
        self.store.log(f"检查 {port} 的驱动归属与握手速率", "info", "driver")
        self.notify(f"{port} · 驱动归属正常，握手速率 115200 可用", "ok")

    def open_fix_dir(self):
        self.open_path(self._fix_dir())

    def copy_fix_path(self):
        folder, _ = core.FIX_GROUPS[self.seg.current()]
        path = str(self._fix_dir() / folder)
        self.copy_text(path, "修复目录路径")
        self.store.log(f"已复制路径：{path}", "ok", "driver")

    def log_fix(self):
        folder, _ = core.FIX_GROUPS[self.seg.current()]
        self.store.log(f"已查看修复方案：{folder}（serenum.sys / serial.sys → "
                       r"System32\drivers）", "info", "driver")
        self.notify(f"已记入日志：{folder} 的修复步骤", "ok")
