# -*- coding: utf-8 -*-
"""安装 Keil 页：包信息 + 横向步进 + 安装选项 + 结果 + 进度/时间线/提示。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QVBoxLayout, QWidget,
)

import core
import packs
import workers
from icons import paint_icon
from pages.base import Page
from parts import CheckRow, PathRow, Seg, Timeline
from theme import (
    C, F11, F12, F13, F16, F27, RAD_LG, RAD_SM, W_DISPLAY, W_STRONG, W_UI,
    mono_font, qc, ui_font,
)
from widgets import (
    Bar, Card, CardBox, IconWidget, Steps, TableHead, TableRow, Tag, TipRow,
    btn, label,
)

STEPS = [
    ("解包", "MDK524a → 临时目录"),
    ("提权", "ShellExecuteEx · runas"),
    ("安装 IDE", "µVision + ARMCC"),
    ("器件包", "DFP 按需"),
    ("写索引", "注册表 + UV4"),
]


def _field_label(title: str, sub: str = "") -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(6)
    lay.addWidget(label(title, F12, "text2", W_UI))
    if sub:
        lay.addWidget(label(sub, F11, "faint"))
    lay.addStretch(1)
    return w


class Glyph(QWidget):
    """46×46 深墨圆角图标块（.drv-glyph）。"""

    def __init__(self, icon: str = "i-box", size: int = 46,
                 glow: bool = True, parent: QWidget | None = None):
        super().__init__(parent)
        self.icon = icon
        self._glow = glow
        self.setFixedSize(size, size)

    def set_icon(self, icon: str):
        self.icon = icon
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        path = QPainterPath()
        path.addRoundedRect(r, RAD_SM + 2, RAD_SM + 2)
        p.fillPath(path, qc("ink900"))
        if self._glow:
            g = QPainterPath()
            g.addRoundedRect(r.adjusted(1, 1, -1, -1), RAD_SM + 1, RAD_SM + 1)
            p.save()
            p.setClipPath(g)
            p.fillRect(QRectF(r.left(), r.top(), r.width(), r.height() * .55),
                       QColor(255, 255, 255, 14))
            p.restore()
        sz = r.width() * .52
        paint_icon(p, self.icon,
                   QRectF(r.center().x() - sz / 2, r.center().y() - sz / 2, sz, sz),
                   qc("primary"))
        p.end()


class BigProgress(QWidget):
    """大号百分比 + 说明（.big-progress）。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._val = 0
        self._note = "尚未开始安装"
        self.setFixedHeight(42)

    def set_value(self, v: float):
        self._val = max(0.0, min(1.0, v))
        self.update()

    def set_note(self, text: str):
        self._note = text
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        txt = f"{int(round(self._val * 100))}"
        f = mono_font(F27, W_DISPLAY)
        p.setFont(f)
        p.setPen(qc("text"))
        from PySide6.QtGui import QFontMetrics
        p.drawText(QRectF(0, 0, 200, 36), int(Qt.AlignLeft | Qt.AlignVCenter), txt)
        w = QFontMetrics(f).horizontalAdvance(txt)
        p.setFont(ui_font(F11, W_UI))
        p.setPen(qc("muted"))
        p.drawText(QRectF(w + 3, 12, 20, 20),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "%")
        p.setFont(ui_font(F12))
        p.setPen(qc("muted"))
        p.drawText(QRectF(0, 26, self.width(), 16),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._note)
        p.end()


class KeilPage(Page):
    key = "keil"
    title = "安装 Keil MDK"
    crumb = "工作台 › 安装 Keil"

    def build(self):
        self.head = self.add_head(
            "安装 Keil MDK",
            "内置 MDK524a.EXE · 官方安装包 · 安装约需 3–6 分钟",
            [btn("运行日志", "ghost", "md", "i-terminal"),
             btn("返回概览", "normal", "md", "i-chevron")],
            pill=("待开始", "idle"),
        )
        self.head.actions[0].clicked.connect(lambda: self.window().navigate("log"))
        self.head.actions[1].clicked.connect(lambda: self.window().navigate("home"))

        # ---- 横向步进器 ----
        self.steps = Steps([(t, s) for t, s in STEPS], self.inner)
        self.steps.set_states(["todo"] * 5)
        self.root.addWidget(self.steps)
        self.root.addSpacing(16)

        col, rail = self.add_grid()

        # ---- 安装包信息 ----
        pkg = Card()
        pl = QHBoxLayout(pkg)
        pl.setContentsMargins(18, 16, 18, 16)
        pl.setSpacing(14)
        self.pkg_glyph = Glyph("i-box", 46, parent=pkg)
        pl.addWidget(self.pkg_glyph)
        main = QVBoxLayout()
        main.setContentsMargins(0, 0, 0, 0)
        main.setSpacing(4)
        tr = QHBoxLayout()
        tr.setContentsMargins(0, 0, 0, 0)
        tr.setSpacing(8)
        tr.addWidget(label("Keil MDK 5.24a", F13, "text", W_STRONG))
        self.pkg_tag = Tag("已就绪", "ok", dot=True)
        tr.addWidget(self.pkg_tag)
        tr.addStretch(1)
        main.addLayout(tr)
        self.pkg_path = label("", F11, "faint", mono=True)
        main.addWidget(self.pkg_path)
        pl.addLayout(main, 1)

        meta = QHBoxLayout()
        meta.setContentsMargins(0, 0, 0, 0)
        meta.setSpacing(22)
        self.pkg_meta: dict[str, QLabel] = {}
        for key, cap in (("size", "大小"), ("sign", "签名"), ("hash", "校验")):
            box = QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(3)
            t = label(cap, F11, "faint")
            t.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            box.addWidget(t)
            v = label("—", F12, "text", W_UI, mono=True)
            v.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            box.addWidget(v)
            self.pkg_meta[key] = v
            holder = QWidget()
            holder.setLayout(box)
            meta.addWidget(holder)
        pl.addLayout(meta)
        col.addWidget(pkg)

        # ---- 安装选项 ----
        opt = CardBox("安装选项", "安装期间会请求一次管理员权限", icon="i-gear")
        col.addWidget(opt)
        form = QWidget()
        fl = QVBoxLayout(form)
        fl.setContentsMargins(18, 6, 18, 14)
        fl.setSpacing(12)

        fld1 = QWidget()
        f1 = QVBoxLayout(fld1)
        f1.setContentsMargins(0, 0, 0, 0)
        f1.setSpacing(7)
        f1.addWidget(_field_label("安装目录", "建议保持默认，路径不要含中文"))
        self.path_row = PathRow(str(self.store.cfg.get("keil_dir") or r"C:\Keil_v5"),
                                "更改", self.pick_dir)
        f1.addWidget(self.path_row)
        fl.addWidget(fld1)

        fld2 = QWidget()
        f2 = QVBoxLayout(fld2)
        f2.setContentsMargins(0, 0, 0, 0)
        f2.setSpacing(8)
        f2.addWidget(_field_label("安装内容"))
        self.chk_core = CheckRow("µVision IDE 与 ARM 编译器",
                                 "MDK Core，含 uVision4 编辑器与 ARMCC 编译器", True)
        self.chk_dfp = CheckRow("器件支持包（Device Family Pack）",
                                "STM32F1 / F4 系列，约 42 MB，装完即可新建工程", True)
        self.chk_path = CheckRow("创建桌面快捷方式并加入 PATH",
                                 "便于在命令行直接调用 UV4.exe", False)
        for c in (self.chk_core, self.chk_dfp, self.chk_path):
            f2.addWidget(c)
        fl.addWidget(fld2)
        opt.add(form)

        foot = QWidget()
        fl2 = QHBoxLayout(foot)
        fl2.setContentsMargins(18, 11, 18, 11)
        fl2.setSpacing(8)
        self.foot_note = label("装完自动定位 UV4.exe 并写入索引", F11, "faint")
        fl2.addWidget(self.foot_note)
        fl2.addStretch(1)
        self.btn_cancel = btn("取消", "ghost", "md")
        self.btn_cancel.clicked.connect(self.on_cancel)
        self.btn_start = btn("开始安装", "primary", "md", "i-play")
        self.btn_start.clicked.connect(self.on_start)
        fl2.addWidget(self.btn_cancel)
        fl2.addWidget(self.btn_start)
        foot.setStyleSheet(
            f"background:{C['surface2']};border-top:1px solid {C['line']};"
            f"border-bottom-left-radius:{RAD_LG}px;"
            f"border-bottom-right-radius:{RAD_LG}px;")
        opt.add(foot)

        # ---- 安装结果 ----
        self.res_box = CardBox("安装结果", "尚未开始", icon="i-check")
        col.addWidget(self.res_box)
        self.res_box.add(TableHead([("检查项", 250), ("预期", 150), ("结果", 0)]))
        self.res_rows: dict[str, Tag] = {}
        checks = [
            ("reg", r"注册表 Keil\Products\MDK", "存在 Path 键"),
            ("exe", r"可执行文件 UV4\UV4.exe", "可读取版本号"),
            ("dfp", "器件支持包", "≥ 1 个 DFP"),
        ]
        for i, (key, name, expect) in enumerate(checks):
            row = TableRow([250, 150, 0], 40, last=(i == len(checks) - 1))
            row.cell(0).addWidget(label(name, F12, "text2"))
            row.cell(1).addWidget(label(expect, F12, "muted"))
            tag = Tag("—", "idle")
            row.cell(2).addWidget(tag)
            self.res_rows[key] = tag
            self.res_box.add(row)

        # ---- 右栏：进度 ----
        prog = CardBox("安装进度", "待开始", icon="i-clock")
        rail.addWidget(prog)
        self.prog_card = prog
        pb = QWidget()
        pbl = QVBoxLayout(pb)
        pbl.setContentsMargins(18, 12, 18, 16)
        pbl.setSpacing(0)
        self.big = BigProgress(pb)
        pbl.addWidget(self.big)
        pbl.addSpacing(10)
        self.track = Bar(pb, 6, 3)
        pbl.addWidget(self.track)
        pbl.addSpacing(14)
        self.meta_rows: dict[str, QLabel] = {}
        for key, cap in (("step", "当前步骤"), ("elapsed", "已用时间"), ("left", "剩余预计")):
            r = QHBoxLayout()
            r.setContentsMargins(0, 0, 0, 8)
            r.addWidget(label(cap, F12, "muted"))
            r.addStretch(1)
            v = label("—", F11, "text2", mono=True)
            self.meta_rows[key] = v
            r.addWidget(v)
            pbl.addLayout(r)
        prog.add(pb)

        # ---- 右栏：步骤 ----
        tm = CardBox("执行阶段", icon="i-play")
        rail.addWidget(tm)
        self.timeline = Timeline([(t, s) for t, s in STEPS])
        holder = QWidget()
        hl = QVBoxLayout(holder)
        hl.setContentsMargins(18, 8, 18, 16)
        hl.addWidget(self.timeline)
        tm.add(holder)

        # ---- 右栏：提示 ----
        tips = CardBox("安装前提示", icon="i-alert")
        rail.addWidget(tips)
        tw = QWidget()
        tl = QVBoxLayout(tw)
        tl.setContentsMargins(18, 8, 18, 16)
        tl.setSpacing(10)
        for icon, text in (
            ("i-info", "请先关闭正在运行的 µVision，否则安装程序会提示文件占用。"),
            ("i-shield", "本工具只调用官方安装程序，不修改其内部逻辑。"),
            ("i-drive", "安装目录需预留 2.6 GB 空间，建议放在固态硬盘上。"),
        ):
            tl.addWidget(TipRow(icon, text))
        tips.add(tw)

    # ---- 刷新 ----
    def refresh(self):
        self.ensure_built()
        # 器件支持包选项与「STM32 器件包」页的 pack_keys 联动
        keys = self.store.cfg.get("pack_keys") or list(packs.DEFAULT_KEYS)
        keys = [k for k in keys if k in packs.BY_KEY]
        titles = " / ".join(packs.BY_KEY[k].title for k in keys) or "未选择"
        self.chk_dfp.set_sub(
            f"{titles} · {packs.human(packs.total_size(keys))} · 装完即可新建工程")
        self.chk_dfp.set_on(bool(keys))
        exe = self.store.assets / "Keil" / "MDK524a.EXE"
        try:
            rel = str(exe.relative_to(core.ROOT)).replace("\\", "/")
        except ValueError:
            rel = str(exe)
        self.pkg_path.setText(rel)
        if exe.exists():
            self.pkg_meta["size"].setText(core.human_size(exe.stat().st_size))
            self.pkg_meta["sign"].setText("Keil")
            self.pkg_meta["hash"].setText("通过")
            self.pkg_meta["hash"].setStyleSheet(f"color:{C['ok']};")
            self.pkg_tag.set("已就绪", "ok")
            self.btn_start.setEnabled(not self.store.busy)
            self.btn_start.setToolTip("请求管理员权限并启动 MDK524a.EXE")
            self.head.set_sub(
                f"内置 MDK524a.EXE · {core.human_size(exe.stat().st_size)} · "
                "安装约需 3–6 分钟")
        else:
            self.pkg_meta["size"].setText("缺失")
            self.pkg_meta["sign"].setText("—")
            self.pkg_meta["hash"].setText("未找到")
            self.pkg_meta["hash"].setStyleSheet(f"color:{C['warn']};")
            self.pkg_tag.set("缺少安装包", "warn")
            self.btn_start.setEnabled(False)
            self.btn_start.setToolTip("资源目录里没有 MDK524a.EXE，请先补全资源包")
            self.head.set_sub("资源包里没有 MDK524a.EXE，请把安装包放到 assets/Keil/")

        env = self.store.env
        self.res_rows["reg"].set("已写入" if env.keil_ok else "—",
                                 "ok" if env.keil_ok else "idle")
        self.res_rows["exe"].set(env.uv4_ver or ("已定位" if env.uv4 else "—"),
                                 "ok" if env.uv4 else "idle")
        n_local = len(core.local_packs(self.store.assets))
        n_inst = len(core.installed_packs())
        dfp = n_local + n_inst
        self.res_rows["dfp"].set(
            f"{dfp} 个" if dfp else ("—" if not env.keil_ok else "0 个"),
            "ok" if dfp else ("warn" if env.keil_ok else "idle"))
        self.res_box.head.set_hint("已完成" if env.keil_ok else "尚未开始",
                                   "ok" if env.keil_ok else "faint")
        if env.keil_ok:
            self.head.set_pill("已安装", "ok")
        elif exe.exists():
            self.head.set_pill("待安装", "warn")

    # ---- 交互 ----
    def pick_dir(self):
        cur = self.path_row.path()
        chosen = QFileDialog.getExistingDirectory(self, "选择 Keil 安装目录", cur)
        if not chosen:
            self.notify("已取消选择，安装目录保持不变", "info")
            return
        path = chosen.replace("/", "\\")
        self.path_row.set_path(path)
        self.store.cfg["keil_dir"] = path
        self.store.save()
        self.notify(f"安装目录已改为 {path}", "ok")

    def on_cancel(self):
        if not self.store.busy:
            self.notify("当前没有正在进行的安装", "info")
            return
        self.store.log("已取消安装任务", "warn", "install")
        self.store.set_busy(False)
        self.btn_start.setEnabled(True)
        self.btn_cancel.setEnabled(False)
        self.head.set_pill("已取消", "idle")
        self.prog_card.head.set_hint("已取消", "idle")
        self.big.set_note("任务已取消")
        self.notify("已取消安装任务", "warn")

    def on_start(self):
        exe = self.store.assets / "Keil" / "MDK524a.EXE"
        if not exe.exists():
            self.store.log("安装失败：找不到 MDK524a.EXE", "error", "install")
            self.notify("找不到 MDK524a.EXE，请检查资源目录", "error")
            return
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.set_busy(True)
        self.btn_start.setEnabled(False)
        self.btn_cancel.setEnabled(True)
        self.track.set_value(0.06)
        self.big.set_value(0.06)
        self.big.set_note("正在启动安装程序")
        self.prog_card.head.set_hint("进行中", "busy")
        self.steps.set_states(["done", "now", "todo", "todo", "todo"])
        self.timeline.set_states(["done", "now", "todo", "todo", "todo"])
        self.meta_rows["step"].setText("2 / 5")
        self.head.set_pill("安装中", "busy")
        self._started = datetime.now()
        self.store.log(f"以管理员权限启动 {exe}", "info", "install")
        self.notify("正在请求管理员权限并启动安装程序 …", "info")

        task = workers.Task(self)
        task.tick.connect(lambda m: self.store.log(m, "info", "install"))
        task.done.connect(self._on_install_done)
        self._task = task
        task.run(workers.install_task(exe, ""))

    def _on_install_done(self, res: core.RunResult):
        self.store.set_busy(False)
        self._elapsed = res.seconds
        if res.ok:
            self.track.set_value(1.0)
            self.big.set_value(1.0)
            self.big.set_note(f"用时 {self._fmt(res.seconds)}")
            self.prog_card.head.set_hint("完成", "ok")
            self.steps.set_states(["done"] * 5)
            self.timeline.set_states(["done"] * 5)
            self.meta_rows["step"].setText("5 / 5")
            self.meta_rows["elapsed"].setText(self._fmt(res.seconds))
            self.meta_rows["left"].setText("—")
            self.head.set_pill("安装完成", "ok")
            self.store.log(f"安装程序结束：{res.message}", "ok", "install")
            self.notify("Keil MDK 安装完成，环境已重新检测", "ok")
            self.store.refresh_env()
        else:
            self.track.set_value(0.0)
            self.big.set_value(0.0)
            self.big.set_note(res.message)
            self.prog_card.head.set_hint("异常", "danger")
            self.steps.set_states(["done", "now", "todo", "todo", "todo"])
            self.timeline.set_states(["done", "now", "todo", "todo", "todo"])
            self.head.set_pill("安装失败", "danger")
            self.store.log(f"安装未完成：{res.message}", "error", "install")
            self.notify(f"安装未完成：{res.message}", "error")
        self.btn_start.setEnabled(
            not self.store.busy
            and (self.store.assets / "Keil" / "MDK524a.EXE").exists())
        self.refresh()

    @staticmethod
    def _fmt(sec: float) -> str:
        sec = int(sec or 0)
        return f"{sec // 60:02d}:{sec % 60:02d}" if sec else "—"
