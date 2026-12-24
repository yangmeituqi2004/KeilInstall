# -*- coding: utf-8 -*-
"""器件包页：STM32 器件支持包（DFP）目录、下载与安装。

数据来自 Arm Keil 官方站点：
    https://www.keil.arm.com/devices/   器件检索
    https://www.keil.arm.com/packs/     器件包检索
每族的下载地址由 https://www.keil.arm.com/packs/<key>_dfp-keil/ 页面给出，
固化在 src/packs.py；这一页只负责呈现、下载到 assets/Packs、交给系统
默认程序（CMSIS Pack Installer）安装。
"""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

import core
import packs
import workers
from pages.base import Page
from parts import SearchBox, Seg
from theme import C, F11, F12, F13, RAD_MD, W_STRONG, W_UI, mono_font
from widgets import (
    Card, CardBox, Cbx, Chip, ElideLabel, IconWidget, Tag, TableHead, TableRow,
    TipRow, btn, label,
)

FILTERS = [("全部", ""), ("已下载", "local"), ("未下载", "remote")]

COLS = [("", 40), ("资源包", 0), ("版本", 66), ("大小", 78), ("状态", 92), ("", 138)]


class PackRow(TableRow):
    """一行器件包：勾选 + 名称/说明 + 版本 + 大小 + 状态 + 操作。"""

    def __init__(self, fam: packs.PackFamily, local: Path | None,
                 installed: bool, parent: QWidget | None = None, last: bool = False):
        super().__init__([w for _, w in COLS], 46, parent, last)
        self.fam = fam
        self.local = local
        self.installed = installed

        self.cbx = Cbx(bool(local) or installed)
        self.cell(0).addWidget(self.cbx, 0, Qt.AlignLeft | Qt.AlignVCenter)

        name = ElideLabel(fam.pack.rsplit(".", 1)[0], F13, "text", W_UI,
                          mono=True, parent=self)
        sub = ElideLabel(f"{fam.title} · {fam.series} · {fam.cores}", F11,
                         "muted", parent=self)
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(1)
        box.addWidget(name)
        box.addWidget(sub)
        holder = QWidget()
        holder.setLayout(box)
        self.cell(1).addWidget(holder, 1)

        self.cell(2).addWidget(label(fam.version, F12, "text2", mono=True))
        self.cell(3).addWidget(label(packs.human(fam.size), F12, "muted", mono=True))

        if installed:
            self.tag = Tag("已装载", "ok", dot=True)
        elif local:
            self.tag = Tag("已下载", "lime", dot=True)
        else:
            self.tag = Tag("未下载", "neutral")
        self.cell(4).addWidget(self.tag)

        act = QWidget()
        al = QHBoxLayout(act)
        al.setContentsMargins(0, 0, 10, 0)
        al.setSpacing(6)
        al.addStretch(1)
        self.btn_main = btn("安装" if local else "下载",
                            "primary" if not local else "normal", "sm",
                            "i-check" if local else "i-download")
        self.btn_web = btn("", "ghost", "sm", "i-up-right")
        self.btn_web.setFixedWidth(34)
        self.btn_web.setToolTip("在浏览器中打开这个器件包的官方页面")
        al.addWidget(self.btn_main)
        al.addWidget(self.btn_web)
        self.cell(5).addWidget(act)


class PackagesPage(Page):
    key = "packages"
    title = "器件包"
    crumb = "工作台 › 器件包"

    def build(self):
        self.head = self.add_head(
            "STM32 器件包",
            "Arm Keil 官方 DFP · 下载到资源目录后交给 Pack Installer 安装",
            [btn("打开目录", "normal", "md", "i-folder"),
             btn("打开器件检索", "ghost", "md", "i-up-right")],
            pill=("检测中", "idle"),
        )
        self.head.actions[0].clicked.connect(self.open_packs_dir)
        self.head.actions[1].clicked.connect(self.open_devices)

        # ---- 工具条：筛选 + 搜索（照设计稿 .toolbar，通栏不是卡片）----
        bar = QWidget(self.inner)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(10)
        self.search = SearchBox("筛选系列 / 内核，如 F4、M7")
        self.search.setFixedWidth(300)
        self.search.textChanged.connect(lambda _t: self._rebuild_rows())
        bl.addWidget(self.search)
        self.seg = Seg([(t, "") for t, _ in FILTERS], 0)
        self.seg.changed.connect(lambda _i: self._rebuild_rows())
        bl.addWidget(self.seg)
        bl.addStretch(1)
        self.chip_total = Chip(f"共 {len(packs.FAMILIES)} 族", "")
        self.chip_total.setEnabled(False)
        bl.addWidget(self.chip_total)
        self.root.addWidget(bar)
        self.root.addSpacing(12)

        col, rail = self.add_grid()

        # ---- 器件包表 ----
        self.table_box = CardBox(
            "器件支持包", "勾选后可一次安装多个", icon="i-download")
        col.addWidget(self.table_box)
        self.table_box.add(TableHead([("", 40), ("资源包", 0), ("版本", 66),
                                      ("大小", 78), ("状态", 92), ("", 138)]))
        self.rows_host = QWidget()
        self.rows_lay = QVBoxLayout(self.rows_host)
        self.rows_lay.setContentsMargins(0, 0, 0, 0)
        self.rows_lay.setSpacing(0)
        self.table_box.add(self.rows_host)

        # ---- 底部选择条 ----
        self.selbar = QWidget()
        sl = QHBoxLayout(self.selbar)
        sl.setContentsMargins(18, 8, 18, 12)
        sl.setSpacing(8)
        self.sel_count = label("未选择", F12, "muted")
        sl.addWidget(self.sel_count)
        sl.addStretch(1)
        self.btn_all = btn("全选已下载", "ghost", "sm", "i-check")
        self.btn_all.clicked.connect(self.select_downloaded)
        sl.addWidget(self.btn_all)
        self.btn_verify = btn("校验完整性", "ghost", "sm", "i-refresh")
        self.btn_verify.clicked.connect(self.verify)
        sl.addWidget(self.btn_verify)
        self.btn_install = btn("安装所选", "primary", "sm", "i-play")
        self.btn_install.clicked.connect(self.install_selected)
        sl.addWidget(self.btn_install)
        self.table_box.add(self.selbar)

        # ---- 右栏：来源 / 已下载 / 已装载 ----
        src = CardBox("从哪里来", "Arm Keil 官方站点", icon="i-info")
        rail.addWidget(src)
        wb = QWidget()
        wl = QVBoxLayout(wb)
        wl.setContentsMargins(18, 8, 18, 16)
        wl.setSpacing(9)
        for text in (
            "器件包（Device Family Pack）是 Keil 的器件支持库，含器件定义、启动文件、外设例程。",
            "本页地址与版本取自 keil.arm.com 的器件与包检索页，下载仍走 keil.com 官方 CDN。",
        ):
            t = label(text, F11, "muted", wrap=True)
            wl.addWidget(t)
        row = QHBoxLayout()
        row.setContentsMargins(0, 2, 0, 0)
        row.setSpacing(8)
        b1 = btn("器件检索", "normal", "sm", "i-search")
        b1.clicked.connect(self.open_devices)
        b2 = btn("包检索", "ghost", "sm", "i-up-right")
        b2.clicked.connect(lambda: self.open_url(packs.KEIL_PACKS))
        row.addWidget(b1)
        row.addWidget(b2)
        row.addStretch(1)
        wl.addLayout(row)
        src.add(wb)

        self.local_box = CardBox("已下载", "assets/Packs", icon="i-folder",
                                 hint_color="lime700",
                                 on_hint=self.open_packs_dir)
        rail.addWidget(self.local_box)
        self.local_host = QWidget()
        self.local_lay = QVBoxLayout(self.local_host)
        self.local_lay.setContentsMargins(18, 6, 18, 14)
        self.local_lay.setSpacing(0)
        self.local_box.add(self.local_host)

        inst = CardBox("已装载", "Keil 的 Pack 目录", icon="i-shield")
        rail.addWidget(inst)
        ib = QWidget()
        il = QVBoxLayout(ib)
        il.setContentsMargins(18, 8, 18, 16)
        il.setSpacing(8)
        self.inst_sub = label("", F11, "muted", wrap=True)
        il.addWidget(self.inst_sub)
        il.addWidget(TipRow("i-info", "把 .pack 交给系统默认程序即可完成安装，装完 UV4 里就能选到器件。"))
        inst.add(ib)

    # ---------- 联网 / 落盘 ----------
    def open_packs_dir(self):
        d = core.packs_dir(self.store.assets)
        try:
            d.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass
        self.open_path(d)

    def open_devices(self):
        self.open_url(packs.KEIL_DEVICES)

    def open_url(self, url: str):
        res = core.open_url(url)
        if res.ok:
            self.notify(f"已在浏览器中打开 {url.split('//')[-1][:42]}", "info")
        else:
            self.notify(res.message, "error")

    # ---------- 刷新 ----------
    def refresh(self):
        local = core.local_packs(self.store.assets)
        installed = core.installed_packs()
        n_local = len(local)
        n_inst = len(installed)
        self.head.set_pill(f"{n_local} 个已下载" if n_local else "尚未下载", 
                           "lime" if n_local else "neutral")
        self.head.set_sub(
            f"{len(packs.FAMILIES)} 族 STM32 器件包 · 已下载 {n_local} 个 · "
            f"Keil 已装载 {n_inst} 个 · 全量 {packs.human(packs.total_size())}")
        self.chip_total.set_text(f"共 {len(packs.FAMILIES)} 族")

        root = core.installed_dfp_dir()
        self.inst_sub.setText(
            f"Pack 目录：{root}" if root
            else "还没有检测到 Keil 的 Pack 目录，装完 MDK 并启动一次 µVision 后再回来。")

        self._rebuild_rows()
        self._rebuild_local(local)

    def _kept(self) -> list[tuple[packs.PackFamily, Path | None, bool]]:
        local = core.local_packs(self.store.assets)
        inst = " ".join(core.installed_packs()).lower()
        q = self.search.text().strip().lower()
        mode = FILTERS[max(0, min(self.seg.current(), len(FILTERS) - 1))][1]
        out = []
        for fam in packs.FAMILIES:
            path = local.get(fam.pack)
            is_inst = fam.key.replace("xx", "") in inst or fam.title.lower() in inst
            if mode == "local" and not (path or is_inst):
                continue
            if mode == "remote" and (path or is_inst):
                continue
            if q and q not in f"{fam.title} {fam.key} {fam.cores} {fam.series}".lower():
                continue
            out.append((fam, path, is_inst))
        return out

    def _rebuild_rows(self):
        while self.rows_lay.count():
            it = self.rows_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        self._cbxs: list[Cbx] = []
        items = self._kept()
        if not items:
            empty = label("没有符合条件的器件包，换个关键词试试。", F12, "muted")
            empty.setContentsMargins(18, 14, 18, 18)
            self.rows_lay.addWidget(empty)
            self._update_selbar()
            return
        for i, (fam, path, is_inst) in enumerate(items):
            row = PackRow(fam, path, is_inst, self.rows_host, last=(i == len(items) - 1))
            row.btn_main.clicked.connect(
                lambda _c=False, f=fam, p=path: self._row_main(f, p))
            row.btn_web.clicked.connect(
                lambda _c=False, f=fam: self.open_url(f.page))
            row.cbx.changed.connect(lambda _on: self._update_selbar())
            self.rows_lay.addWidget(row)
            self._cbxs.append(row.cbx)
        self._update_selbar()

    def _rebuild_local(self, local: dict[str, Path]):
        while self.local_lay.count():
            it = self.local_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()
        if not local:
            t = label("还没有下载任何器件包。", F12, "muted")
            t.setContentsMargins(0, 4, 0, 6)
            self.local_lay.addWidget(t)
            return
        for name, p in sorted(local.items()):
            r = QWidget()
            rl = QHBoxLayout(r)
            rl.setContentsMargins(0, 6, 0, 6)
            rl.setSpacing(8)
            rl.addWidget(IconWidget("i-box", 16, "lime700", r))
            col = QVBoxLayout()
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(1)
            col.addWidget(ElideLabel(name, F12, "text2", W_UI, mono=True))
            try:
                sz = core.human_size(p.stat().st_size)
            except OSError:
                sz = "—"
            col.addWidget(label(sz, F11, "faint", mono=True))
            rl.addLayout(col, 1)
            b = btn("安装", "ghost", "sm")
            b.clicked.connect(lambda _c=False, pp=p: self._install_file(pp))
            rl.addWidget(b)
            self.local_lay.addWidget(r)
            self.local_lay.addWidget(_line(r))

    def _update_selbar(self, *_):
        cbxs = getattr(self, "_cbxs", [])
        n = sum(1 for c in cbxs if c.is_on())
        total = 0
        for row in self.rows_host.findChildren(PackRow):
            if row.cbx.is_on():
                total += row.fam.size
        self.sel_count.setText(
            f"已选 {n} 个 · 共 {packs.human(total)}" if n else "未选择")
        self.btn_install.setEnabled(bool(n))

    # ---------- 动作 ----------
    def select_downloaded(self):
        local = core.local_packs(self.store.assets)
        n = 0
        for row in self.rows_host.findChildren(PackRow):
            on = bool(row.local) or row.installed
            row.cbx.set_on(on)
            n += 1 if on else 0
        self._update_selbar()
        self.notify(f"已选中 {n} 个可安装的器件包", "ok" if n else "warn")

    def _row_main(self, fam: packs.PackFamily, path: Path | None):
        if path:
            self._install_file(path)
        else:
            self.download(fam)

    def _install_file(self, path: Path):
        res = core.run_shell(path)
        if res.ok:
            self.store.log(f"交给 Pack Installer：{path.name}", "info", "pack")
            self.notify(f"已用 Pack Installer 打开 {path.name}", "ok")
        else:
            self.notify(res.message, "error")

    def verify(self):
        local = core.local_packs(self.store.assets)
        if not local:
            self.notify("还没有下载任何器件包", "warn")
            return
        bad = []
        for fam in packs.FAMILIES:
            p = local.get(fam.pack)
            if p is None:
                continue
            try:
                size = p.stat().st_size
            except OSError:
                size = 0
            if size != fam.size:
                bad.append((p.name, size, fam.size))
        if bad:
            name, got, want = bad[0]
            self.notify(
                f"{len(bad)} 个文件大小不符，首个 {name}：{packs.human(got)} / 应为 "
                f"{packs.human(want)}，重新下载即可", "error")
            self.store.log(f"校验发现 {len(bad)} 个不完整文件", "warn", "pack")
        else:
            self.notify(f"校验通过，{len(local)} 个器件包大小与官方一致", "ok")
            self.store.log("器件包校验通过", "ok", "pack")

    def install_selected(self):
        local = core.local_packs(self.store.assets)
        rows = [r for r in self.rows_host.findChildren(PackRow) if r.cbx.is_on()]
        if not rows:
            self.notify("先勾选要安装的器件包", "warn")
            return
        ready = [r for r in rows if r.local]
        if not ready:
            need = sum(r.fam.size for r in rows)
            ok = self.confirm(f"所选 {len(rows)} 个器件包还没下载（共 {packs.human(need)}），现在开始下载？")
            if ok:
                for r in rows:
                    self.download(r.fam)
            return
        for r in ready:
            core.run_shell(r.local)
        self.store.log(f"安装所选：{len(ready)} 个器件包", "info", "pack")
        self.notify(
            f"已用 Pack Installer 打开 {len(ready)} 个器件包"
            + (f"，另有 {len(rows) - len(ready)} 个未下载" if len(rows) > len(ready) else ""),
            "ok")

    def confirm(self, text: str) -> bool:
        from PySide6.QtWidgets import QMessageBox
        r = QMessageBox.question(self.window(), "确认", text,
                                 QMessageBox.Yes | QMessageBox.No, QMessageBox.Yes)
        return r == QMessageBox.Yes

    # ---------- 下载 ----------
    def download(self, fam: packs.PackFamily):
        if getattr(self, "_task", None) is not None:
            self.notify("正在下载上一个器件包，请稍候", "warn")
            return
        dest = core.packs_dir(self.store.assets) / fam.pack
        try:
            dest.parent.mkdir(parents=True, exist_ok=True)
        except OSError as exc:
            self.notify(f"无法创建下载目录：{exc}", "error")
            return
        self.store.set_busy(True)
        self.store.log(f"开始下载 {fam.pack} · {packs.human(fam.size)}", "info", "pack")
        self.notify(f"开始下载 {fam.title} 器件包 · {packs.human(fam.size)}", "info")
        task = workers.Task(self)
        self._task = task
        self._task_fam = fam.pack
        task.tick.connect(lambda m: self.store.log(m, "info", "pack"))
        task.done.connect(lambda res, f=fam: self._on_download_done(f, res))
        task.run(workers.download_task(fam.url, dest))

    def _on_download_done(self, fam: packs.PackFamily, res: core.RunResult):
        self._task = None
        self.store.set_busy(False)
        if res.ok:
            self.store.log(f"下载完成：{fam.pack}", "ok", "pack")
            self.notify(f"{fam.title} 器件包已下载到 assets/Packs", "ok")
            self.refresh()
        else:
            self.store.log(f"下载失败：{res.message}", "error", "pack")
            self.notify(f"下载未完成：{res.message}", "error")


def _line(w: QWidget) -> QWidget:
    """一条极淡分隔线，叠在列表项之间。"""
    s = QLabel(w)
    s.setFixedHeight(1)
    s.setStyleSheet(f"background:{C['line']};")
    s.setAttribute(Qt.WA_TransparentForMouseEvents, True)
    return s
