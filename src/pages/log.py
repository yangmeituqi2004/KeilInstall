# -*- coding: utf-8 -*-
"""运行日志页：深色终端 + 会话统计 + 导出/复制/清空。"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QHBoxLayout, QLabel, QScrollArea, QVBoxLayout, QWidget,
)

import core
from pages.base import Page
from parts import LogRow, SearchBox, Seg
from state import LogRec
from theme import (
    C, F11, F12, F16, RAD_LG, W_STRONG, W_UI, mono_font, qc, rgba, ui_font,
)
from widgets import (
    Card, CardBox, CheckLine, Dot, IconWidget, StatRow, Tag, TermHead, btn,
    hline, label,
)

FILTERS = [("全部", ""), ("错误", "error"), ("安装", "install"), ("驱动", "driver")]


class TermBox(QWidget):
    """深色终端容器：标题条 + 滚动区 + 底栏。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setMinimumHeight(400)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        self.head = TermHead("运行输出 · session", self)
        self.pill = QLabel("LIVE")
        self.pill.setFont(mono_font(F11, W_STRONG))
        self.pill.setFixedHeight(18)
        self.pill.setStyleSheet(
            f"color:{C['lime400']};background:rgba(198,242,78,0.14);"
            "border-radius:9px;padding:0 8px;")
        self.head.right.addWidget(self.pill)
        lay.addWidget(self.head)

        self.area = QScrollArea(self)
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.NoFrame)
        self.area.setStyleSheet("QScrollArea{background:transparent;border:none;}")
        inner = QWidget()
        inner.setStyleSheet("background:transparent;")
        self.rows = QVBoxLayout(inner)
        self.rows.setContentsMargins(0, 8, 0, 12)
        self.rows.setSpacing(0)
        self.area.setWidget(inner)
        lay.addWidget(self.area, 1)

        self.foot = QWidget(self)
        self.foot.setFixedHeight(30)
        fl = QHBoxLayout(self.foot)
        fl.setContentsMargins(14, 0, 14, 0)
        fl.setSpacing(8)
        self.dot = Dot("ok", 6, self.foot)
        fl.addWidget(self.dot)
        self.state = label("会话进行中", F11, "term_dim")
        fl.addWidget(self.state)
        fl.addStretch(1)
        self.count = label("", F11, "term_dim", mono=True)
        fl.addWidget(self.count)
        self.foot.paintEvent = self._paint_foot   # type: ignore[assignment]
        lay.addWidget(self.foot)

    def _paint_foot(self, _e):
        p = QPainter(self.foot)
        p.setPen(QPen(rgba("line_dark", .55), 1))
        p.drawLine(QPointF(0, 0.5), QPointF(self.foot.width(), 0.5))
        p.end()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = self.rect()
        path = QPainterPath()
        path.addRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), RAD_LG, RAD_LG)
        p.fillPath(path, qc("ink900"))
        p.setPen(QPen(qc("ink700"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class LogPage(Page):
    key = "log"
    title = "运行日志"
    crumb = "工作台 › 运行日志"
    flush = True

    def build(self):
        self.head = self.add_head("运行日志", "正在准备…", [
            btn("复制全部", "normal", "md", "i-copy"),
            btn("导出 .txt", "normal", "md", "i-doc"),
            btn("清空", "ghost", "md", "i-trash"),
        ], pill=("实时", "live"))
        self.head.actions[0].clicked.connect(self.copy_all)
        self.head.actions[1].clicked.connect(self.export)
        self.head.actions[2].clicked.connect(self.clear)

        # ---- 工具条（照设计稿 .toolbar：通栏 + 下边框，不是卡片）----
        bar = QWidget(self.inner)
        bar.setFixedHeight(58)
        bar.paintEvent = lambda e, w=bar: self._paint_bar(e, w)
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(16, 12, 16, 12)
        bl.setSpacing(10)
        self.seg = Seg([(f"{t}", "") for t, _ in FILTERS], 0)
        self.seg.changed.connect(lambda _i: self._rebuild())
        bl.addWidget(self.seg)
        self.search = SearchBox("搜索路径、退出码…")
        self.search.setFixedWidth(240)
        self.search.textChanged.connect(lambda _t: self._rebuild())
        bl.addWidget(self.search)
        self.count_pill = Tag("0 行", "neutral")
        bl.addWidget(self.count_pill)
        bl.addStretch(1)
        self.live_pill = Tag("自动滚动", "live", dot=True)
        bl.addWidget(self.live_pill)
        self.stat_elapsed = self._stat(bl, "耗时")
        self.stat_err = self._stat(bl, "错误")
        self.stat_warn = self._stat(bl, "警告")
        self.root.addWidget(bar)

        # ---- 终端 + 侧栏（撑满剩余高度）----
        row = QWidget(self.inner)
        rl = QHBoxLayout(row)
        rl.setContentsMargins(0, 0, 0, 0)
        rl.setSpacing(0)

        self.term = TermBox(row)
        rl.addWidget(self.term, 1)

        holder = QWidget(row)
        holder.setFixedWidth(268)
        holder.setAttribute(Qt.WA_StyledBackground, True)
        holder.setStyleSheet(f"background:{C['surface']};")
        side = QVBoxLayout(holder)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(0)
        holder.paintEvent = lambda e, w=holder: self._paint_side(e, w)

        kick = label("本次会话", F11, "faint", W_STRONG)
        kick.setContentsMargins(18, 0, 0, 0)
        k1 = QWidget()
        k1l = QVBoxLayout(k1)
        k1l.setContentsMargins(0, 2, 0, 6)
        k1l.addWidget(kick)
        side.addWidget(k1)

        self.sess_stats = StatRow([("0", "总条数"), ("0", "错误")], holder)
        stat_w = QWidget()
        stl = QVBoxLayout(stat_w)
        stl.setContentsMargins(18, 0, 18, 8)
        stl.setSpacing(0)
        stl.addWidget(self.sess_stats)
        side.addWidget(stat_w)

        self.sess_host = QWidget()
        self.sess_lay = QVBoxLayout(self.sess_host)
        self.sess_lay.setContentsMargins(18, 0, 18, 0)
        self.sess_lay.setSpacing(0)
        side.addWidget(self.sess_host)

        div = hline("line")
        dwra = QWidget()
        dwl = QVBoxLayout(dwra)
        dwl.setContentsMargins(18, 14, 18, 0)
        dwl.setSpacing(8)
        dwl.addWidget(div)
        self.data_hint = label("", F11, "faint", wrap=True)
        dwl.addWidget(self.data_hint)
        b = btn("在资源管理器中打开", "ghost", "sm", "i-folder")
        b.clicked.connect(lambda: self.open_path(core.log_dir()))
        dwl.addWidget(b, 0, Qt.AlignLeft)
        side.addWidget(dwra)
        side.addStretch(1)

        rl.addWidget(holder)
        self.root.addWidget(row, 1)

        # ---- 复制提示 ----
        self.toast = QWidget(self.inner)
        tl = QHBoxLayout(self.toast)
        tl.setContentsMargins(16, 0, 16, 12)
        tl.setSpacing(8)
        tl.addWidget(IconWidget("i-check", 16, "ok", self.toast))
        self.toast_text = label("", F12, "ok", W_STRONG)
        tl.addWidget(self.toast_text)
        self.toast_sub = label("可以直接粘贴到聊天窗口发给同学。", F12, "muted")
        tl.addWidget(self.toast_sub)
        tl.addStretch(1)
        self.toast.setVisible(False)
        self.root.addWidget(self.toast)

        self.store.log_added.connect(lambda _r: self._on_added())
        self.store.logs_cleared.connect(self._rebuild)

    # ---- 自绘：工具条下边框 / 侧栏左边框 ----
    def _paint_bar(self, _e, w=None):
        w = w or self.sender()
        if not isinstance(w, QWidget):
            return
        p = QPainter(w)
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(QPointF(0, w.height() - 0.5),
                   QPointF(w.width(), w.height() - 0.5))
        p.end()

    def _paint_side(self, _e, w=None):
        w = w or self.sender()
        if not isinstance(w, QWidget):
            return
        p = QPainter(w)
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(QPointF(0.5, 0), QPointF(0.5, w.height()))
        p.end()

    def _stat(self, lay: QHBoxLayout, cap: str) -> QLabel:
        w = QWidget()
        wl = QHBoxLayout(w)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(5)
        v = label("0", F12, "text", W_STRONG, mono=True)
        wl.addWidget(v)
        wl.addWidget(label(cap, F11, "faint"))
        lay.addWidget(w)
        return v

    # ---- 数据 ----
    def _filtered(self) -> list[LogRec]:
        idx = self.seg.current() if hasattr(self, "seg") else 0
        key = FILTERS[idx][1]
        q = self.search.text().strip().lower() if hasattr(self, "search") else ""
        out = []
        for r in self.store.logs:
            if key == "error" and r.level != "error":
                continue
            if key in ("install", "driver") and r.tag != key:
                continue
            if q and q not in r.msg.lower():
                continue
            out.append(r)
        return out

    def _rebuild(self):
        while self.term.rows.count():
            it = self.term.rows.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        recs = list(reversed(self._filtered()))
        if not recs:
            self.term.rows.addWidget(label("没有符合条件的记录", F12, "term_dim"))
        for r in recs:
            self.term.rows.addWidget(LogRow(r.clock, r.msg, r.level))
        self.term.rows.addStretch(1)

        total = len(self.store.logs)
        n_err = sum(1 for x in self.store.logs if x.level == "error")
        n_warn = sum(1 for x in self.store.logs if x.level == "warn")
        self.stat_err.setText(str(n_err))
        self.stat_warn.setText(str(n_warn))
        span = 0.0
        if self.store.logs:
            span = (self.store.logs[-1].when
                    - self.store.logs[0].when).total_seconds()
            self.stat_elapsed.setText(
                f"{int(span) // 60}:{int(span) % 60:02d}" if span >= 1 else "—")
        else:
            self.stat_elapsed.setText("—")

        limit = int(self.store.cfg.get("log_limit", 300) or 300)
        self.term.count.setText(f"{total} / {limit} 条")
        self.head.set_sub(
            f"本次会话共 {total} 条 · 保留最近 {limit} 条 · 自动滚动已开启")
        self.head.set_pill("实时" if self.store.logs else "空", "live" if self.store.logs else "idle")

        # 侧栏
        self.sess_stats.items = [(str(total), "总条数"), (str(n_err), "错误"),
                                 (str(n_warn), "警告")]
        self.sess_stats.update()
        while self.sess_lay.count():
            it = self.sess_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        tag_n = {}
        for r in self.store.logs:
            tag_n[r.tag] = tag_n.get(r.tag, 0) + 1
        names = {"scan": "环境检测", "install": "安装", "driver": "驱动",
                 "app": "应用操作", "tools": "工具"}
        first = True
        for k, v in sorted(tag_n.items(), key=lambda kv: -kv[1]):
            self.sess_lay.addWidget(
                CheckLine(names.get(k, k), str(v), True, first=first))
            first = False
        if first:
            self.sess_lay.addWidget(CheckLine("尚无记录", "—", True, first=True))

        lp = core.log_dir()
        self.data_hint.setText(f"日志目录\n{lp}\n当前文件 "
                               f"{core.human_size(_size(lp / 'keiltool.log'))}")
        self.seg.update()

    def _on_added(self):
        if not self.isVisible():
            return
        self._rebuild()
        bar = self.term.area.verticalScrollBar()
        bar.setValue(bar.maximum())

    def refresh(self):
        self.ensure_built()
        self._rebuild()

    def focus_search(self):
        self.search.setFocus()

    # ---- 动作 ----
    def copy_all(self):
        text = self.store.log_text()
        if not text:
            self.notify("还没有日志可复制", "warn")
            return
        self.copy_text(text, f" {len(self.store.logs)} 条日志")
        n = len(self.store.logs)
        self.toast_text.setText(f"已复制 {n} 条日志到剪贴板")
        self.toast.show()
        self.store.log(f"已复制 {n} 条日志到剪贴板", "ok", "app")

    def export(self):
        default = str(Path.home() / f"KeilTool-{datetime.now():%Y%m%d-%H%M}.txt")
        path, _ = QFileDialog.getSaveFileName(self, "导出运行日志", default,
                                              "文本文件 (*.txt)")
        if not path:
            self.notify("已取消导出", "info")
            return
        if self.store.export_log(Path(path)):
            self.store.log(f"日志已导出：{path}", "ok", "app")
            self.notify(f"已导出到 {Path(path).name}", "ok")
        else:
            self.store.log(f"日志导出失败：{path}", "error", "app")
            self.notify("导出失败，请检查目标目录是否可写", "error")

    def clear(self):
        n = len(self.store.logs)
        self.store.clear_logs()
        self._rebuild()
        self.notify(f"已清空 {n} 条日志", "ok")
        self.store.log(f"已清空 {n} 条日志", "info", "app")


def _size(p: Path) -> int:
    try:
        return p.stat().st_size
    except OSError:
        return 0
