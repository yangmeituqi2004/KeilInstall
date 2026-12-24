# -*- coding: utf-8 -*-
"""工具与资料页：assets/Tools 下的小工具 + assets/Documents 里的手册资料。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

import core
import workers
from pages.base import Page
from parts import Seg
from theme import F11, F12, W_STRONG, W_UI, mono_font
from widgets import (
    Card, CardBox, ElideLabel, IconWidget, NameCell, StatRow, TableHead,
    TableRow, Tag, TipRow, btn, label,
)

RUN_LOG: list[tuple[str, str, str, str]] = []

VIEWS = [("工具", "tool"), ("资料", "doc")]


class ToolsPage(Page):
    key = "tools"
    title = "工具与资料"
    crumb = "维护 › 工具与资料"

    def build(self):
        self.head = self.add_head(
            "工具与资料",
            "正在扫描…",
            [btn("打开工具目录", "normal", "md", "i-folder"),
             btn("重新扫描", "ghost", "md", "i-refresh")],
            pill=("扫描中", "idle"),
        )
        self.head.actions[0].clicked.connect(lambda: self.open_path(self._tools_dir()))
        self.head.actions[1].clicked.connect(self.rescan)

        # ---- 统计条 ----
        stat = Card(self.inner)
        sl = QHBoxLayout(stat)
        sl.setContentsMargins(18, 10, 18, 10)
        sl.setSpacing(18)
        self.stats = StatRow([("0", "工具"), ("0", "资料"),
                              ("0 B", "合计大小"), ("0", "本次运行")], stat)
        sl.addWidget(self.stats)
        sl.addStretch(1)
        sl.addWidget(label("以当前用户权限直接启动", F11, "faint"))
        self.root.addWidget(stat)
        self.root.addSpacing(16)

        col, rail = self.add_grid()

        # ---- 视图切换 ----
        bar = QWidget(self.inner)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(10)
        self.seg = Seg([(t, "") for t, _ in VIEWS], 0)
        self.seg.changed.connect(lambda _i: self.refresh())
        bl.addWidget(self.seg)
        self.view_note = label("", F11, "faint")
        bl.addWidget(self.view_note)
        bl.addStretch(1)
        col.addWidget(bar)

        # ---- 列表 ----
        self.list_box = CardBox("可运行的工具", "来自 assets/Tools", icon="i-wrench")
        col.addWidget(self.list_box)
        self.list_head = TableHead([("工具", 0), ("大小", 92),
                                    ("最近运行", 118), ("", 168)])
        self.list_box.add(self.list_head)
        self.list_host = QWidget()
        self.list_lay = QVBoxLayout(self.list_host)
        self.list_lay.setContentsMargins(0, 0, 0, 0)
        self.list_lay.setSpacing(0)
        self.list_box.add(self.list_host)
        foot = QWidget()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(18, 10, 18, 16)
        fl.setSpacing(8)
        fl.addWidget(IconWidget("i-info", 16, "faint", foot))
        self.foot_note = label("直接运行可执行文件，不会修改系统服务或注册表。",
                               F11, "faint")
        fl.addWidget(self.foot_note)
        fl.addStretch(1)
        self.count_tag = Tag("0 个", "idle")
        fl.addWidget(self.count_tag)
        self.list_box.add(foot)

        # ---- 运行记录 ----
        self.log_box = CardBox("运行记录", "只保留本次会话", icon="i-clock")
        col.addWidget(self.log_box, 1)
        self.log_box.add(TableHead([("时间", 104), ("工具", 0),
                                    ("退出码", 96), ("耗时", 88)]))
        self.run_host = QWidget()
        self.run_lay = QVBoxLayout(self.run_host)
        self.run_lay.setContentsMargins(0, 0, 0, 0)
        self.run_lay.setSpacing(0)
        self.log_box.add(self.run_host)

        # ---- 右栏 ----
        what = CardBox("这两个目录是什么", icon="i-folder")
        rail.addWidget(what)
        w = QWidget()
        wl = QVBoxLayout(w)
        wl.setContentsMargins(18, 8, 18, 16)
        wl.setSpacing(9)
        for para in ("assets/Tools 放单独运行的小程序：ISP 下载器、串口工具、注册机等，不参与一键安装。",
                     "assets/Documents 放手册与说明：STC 数据手册、C51 发行说明、烧录排错文档。",
                     "工具以当前用户权限直接启动；资料交给系统默认程序打开。"):
            wl.addWidget(label(para, F11, "muted", wrap=True))
        what.add(w)

        content = CardBox("目录内容", "Tools · Documents", icon="i-doc",
                          hint_color="lime700", on_hint=self._open_docs_dir)
        rail.addWidget(content)
        self.tree_host = QWidget()
        self.tree_lay = QVBoxLayout(self.tree_host)
        self.tree_lay.setContentsMargins(18, 8, 18, 16)
        self.tree_lay.setSpacing(6)
        content.add(self.tree_host)

        note = CardBox("注意", icon="i-shield")
        rail.addWidget(note)
        nw = QWidget()
        nl = QVBoxLayout(nw)
        nl.setContentsMargins(18, 8, 18, 16)
        nl.setSpacing(10)
        for icon, text in (
            ("i-shield", "只放你信任的程序，本工具不会校验它们的来源。"),
            ("i-clock", "运行记录只保留本次会话，导出请到运行日志页。"),
        ):
            nl.addWidget(TipRow(icon, text))
        note.add(nw)

    # ---------- 目录 ----------
    def _tools_dir(self) -> Path:
        return self.store.assets / "Tools"

    def _docs_dir(self) -> Path:
        return core.DOCS_DIR if self.store.assets == core.ASSETS else self.store.assets / "Documents"

    def _open_docs_dir(self):
        self.open_path(self._docs_dir())

    def view(self) -> str:
        i = max(0, min(self.seg.current(), len(VIEWS) - 1))
        return VIEWS[i][1]

    def rescan(self):
        self.store.log("重新扫描 Tools 与 Documents", "info", "tools")
        self.refresh()
        n1 = len(core.list_tools(self.store.assets))
        n2 = len(core.list_docs(self.store.assets))
        self.notify(f"扫描完成：{n1} 个工具，{n2} 份资料",
                    "ok" if (n1 or n2) else "warn")

    # ---------- 刷新 ----------
    def refresh(self):
        self.ensure_built()
        tools = core.list_tools(self.store.assets)
        docs = core.list_docs(self.store.assets)
        mode = self.view()
        self._fill_tools(tools, docs, mode)

        total = sum(t.size for t in tools) + sum(d.size for d in docs)
        self.stats.items = [(str(len(tools)), "工具"), (str(len(docs)), "资料"),
                            (core.human_size(total), "合计大小"),
                            (str(len(RUN_LOG)), "本次运行")]
        self.stats.update()
        n_show = len(tools) if mode == "tool" else len(docs)
        self.head.set_pill(f"{len(tools)} 工具 · {len(docs)} 资料",
                           "ok" if (tools or docs) else "idle")
        self.head.set_sub(f"assets/Tools {len(tools)} 个可执行文件 · "
                          f"assets/Documents {len(docs)} 份资料")
        self.count_tag.set(f"{n_show} 个", "ok" if n_show else "idle")
        self.view_note.setText(
            "双击行也能直接打开" if mode == "doc" else "运行记录见下方")
        self._refresh_runs()
        self._refresh_tree(tools, docs)

    def _clear(self, lay):
        while lay.count():
            it = lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.deleteLater()

    def _fill_tools(self, tools, docs, mode: str):
        self._clear(self.list_lay)
        if mode == "tool":
            self.list_box.set_title("可运行的工具", "来自 assets/Tools", "i-wrench")
            self.list_head.set_cols([("工具", 0), ("大小", 84),
                                     ("最近运行", 96), ("", 150)])
            self.foot_note.setText("直接运行可执行文件，不会修改系统服务或注册表。")
            self.log_box.show()
            self._fill_tool_rows(tools)
        else:
            self.list_box.set_title("手册与资料", "来自 assets/Documents", "i-book")
            self.list_head.set_cols([("资料", 0), ("类型", 72),
                                     ("大小", 84), ("", 150)])
            self.foot_note.setText("用系统默认程序打开，不会复制或改写文件。")
            self.log_box.show()
            self._fill_doc_rows(docs)

    def _fill_tool_rows(self, tools):
        if not tools:
            self.list_lay.addWidget(_empty(
                "这个目录还是空的",
                "把 .exe 放进 assets/Tools，再点右上角重新扫描。",
                "打开目录", lambda: self.open_path(self._tools_dir())))
            return
        for i, t in enumerate(tools):
            row = TableRow([0, 84, 96, 150], 44, last=(i == len(tools) - 1))
            name = t.name if not t.folder else f"{t.name}"
            sub = t.path.name if t.folder else ""
            row.cell(0).addWidget(NameCell("i-wrench", name, sub or t.path.name), 1)
            row.cell(1).addWidget(label(core.human_size(t.size), F12, "muted",
                                        mono=True))
            last = next((c for c, n, *_ in reversed(RUN_LOG) if n == t.path.name), "—")
            row.cell(2).addWidget(label(last, F11, "faint", mono=True))
            holder = QWidget()
            hl2 = QHBoxLayout(holder)
            hl2.setContentsMargins(0, 0, 4, 0)
            hl2.setSpacing(6)
            hl2.addStretch(1)
            b1 = btn("运行", "primary", "sm", "i-play")
            b1.clicked.connect(lambda _=False, p=t.path: self.run_tool(p))
            hl2.addWidget(b1)
            b2 = btn("定位", "ghost", "sm")
            b2.clicked.connect(lambda _=False, p=t.path: self.open_path(p))
            hl2.addWidget(b2)
            row.cell(3).addWidget(holder, 1)
            self.list_lay.addWidget(row)

    def _fill_doc_rows(self, docs):
        if not docs:
            self.list_lay.addWidget(_empty(
                "还没有任何资料",
                "把 PDF / Word / 说明放进去 assets/Documents 即可。",
                "打开目录", self._open_docs_dir))
            return
        for i, d in enumerate(docs):
            row = TableRow([0, 72, 84, 150], 46, last=(i == len(docs) - 1))
            sub = f"{d.path.name}"
            row.cell(0).addWidget(NameCell("i-book", d.title, sub), 1)
            row.cell(1).addWidget(Tag(d.kind or "文件",
                                      "neutral" if d.topic != "STC" else "lime"))
            row.cell(2).addWidget(label(core.human_size(d.size), F12, "muted",
                                        mono=True))
            holder = QWidget()
            hl2 = QHBoxLayout(holder)
            hl2.setContentsMargins(0, 0, 4, 0)
            hl2.setSpacing(6)
            hl2.addStretch(1)
            b1 = btn("打开", "primary", "sm", "i-doc")
            b1.clicked.connect(lambda _=False, p=d.path: self.open_doc(p))
            hl2.addWidget(b1)
            b2 = btn("定位", "ghost", "sm")
            b2.clicked.connect(lambda _=False, p=d.path: self.open_path(p))
            hl2.addWidget(b2)
            row.cell(3).addWidget(holder, 1)
            self.list_lay.addWidget(row)

    def _refresh_tree(self, tools, docs):
        self._clear(self.tree_lay)
        groups = [("i-wrench", "Tools", [t.path.name for t in tools]),
                  ("i-book", "Documents", [d.title for d in docs])]
        for icon, title, names in groups:
            head = QWidget()
            hl = QHBoxLayout(head)
            hl.setContentsMargins(0, 0, 0, 0)
            hl.setSpacing(7)
            hl.addWidget(IconWidget(icon, 16, "lime700", head))
            hl.addWidget(label(title, F12, "text2", W_UI))
            hl.addStretch(1)
            hl.addWidget(label(f"{len(names)}", F11, "faint", mono=True))
            self.tree_lay.addWidget(head)
            if not names:
                self.tree_lay.addWidget(label("（空）", F11, "faint", mono=True))
                continue
            for n in names[:4]:
                self.tree_lay.addWidget(
                    ElideLabel("· " + n, F11, "muted", mono=True))
            if len(names) > 4:
                self.tree_lay.addWidget(label(f"还有 {len(names) - 4} 个", F11, "faint"))

    def _refresh_runs(self):
        self._clear(self.run_lay)
        if not RUN_LOG:
            h = QWidget()
            hl = QHBoxLayout(h)
            hl.setContentsMargins(18, 20, 18, 22)
            hl.setSpacing(8)
            hl.addWidget(IconWidget("i-clock", 16, "faint", h))
            hl.addWidget(label("还没有运行记录", F12, "faint"))
            hl.addStretch(1)
            self.run_lay.addWidget(h)
            return
        tail = RUN_LOG[-6:]
        for i, (clock, name, code, secs) in enumerate(reversed(tail)):
            row = TableRow([104, 0, 96, 88], 40, last=(i == len(tail) - 1))
            row.cell(0).addWidget(label(clock, F11, "muted", mono=True))
            row.cell(1).addWidget(label(name, F12, "text2"))
            okc = code in ("", "0")
            row.cell(2).addWidget(Tag("0" if okc else code, "ok" if okc else "danger"))
            row.cell(3).addWidget(label(secs, F11, "muted", mono=True))
            self.run_lay.addWidget(row)

    # ---------- 动作 ----------
    def open_doc(self, path: Path):
        res = core.run_shell(path)
        if res.ok:
            self.store.log(f"打开资料 {path.name}", "info", "tools")
            self.notify(f"已打开 {path.name}", "info")
        else:
            self.notify(res.message, "error")

    def run_tool(self, path: Path):
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        if not path.exists():
            self.notify(f"找不到 {path.name}", "error")
            return
        self.store.set_busy(True)
        self.store.log(f"启动 {path.name}", "info", "tools")
        self.notify(f"已启动 {path.name}", "ok")
        started = datetime.now()
        task = workers.Task(self)
        task.done.connect(lambda res, p=path: self._done(p, res, started))
        self._task = task
        task.run(workers.plain_task(path))

    def _done(self, path: Path, res: core.RunResult, started: datetime):
        self.store.set_busy(False)
        secs = f"{(datetime.now() - started).total_seconds():.1f}s"
        code = "" if res.exit_code in (None, 0) else str(res.exit_code)
        RUN_LOG.append((started.strftime("%H:%M:%S"), path.name, code, secs))
        self.store.log(f"{path.name} 退出：{res.message}", "ok" if res.ok else "error",
                       "tools")
        self.refresh()


def _empty(title: str, sub: str, action: str, on_action) -> QWidget:
    holder = QWidget()
    hl = QVBoxLayout(holder)
    hl.setContentsMargins(20, 28, 20, 30)
    hl.setSpacing(7)
    hl.addWidget(label(title, F12, "text", W_STRONG), 0, Qt.AlignHCenter)
    hl.addWidget(label(sub, F11, "muted"), 0, Qt.AlignHCenter)
    b = btn(action, "normal", "sm", "i-folder", clicked=lambda: on_action())
    hl.addWidget(b, 0, Qt.AlignHCenter)
    return holder
