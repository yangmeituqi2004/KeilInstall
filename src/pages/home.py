# -*- coding: utf-8 -*-
"""概览页：Hero 状态卡 + 组件状态 + 资源清单 + 环境体检 + 最近活动。"""
from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFontMetrics, QLinearGradient, QPainter, QPainterPath, QPen,
    QRadialGradient,
)
from PySide6.QtWidgets import QHBoxLayout, QVBoxLayout, QWidget

import core
import workers
from pages.base import Page
from theme import (
    C, F11, F12, F13, F16, F27, RAD_XL, W_DISPLAY, W_STRONG, W_UI,
    mono_font, qc, rgba, ui_font,
)
from widgets import ActLine, CardBox, CheckLine, CompRow, Tag, btn, label


class HeroCard(QWidget):
    """深墨 Hero：点阵底 + 青柠光斑 + 标题区 + CTA + 右侧健康分。

    照设计稿 .hero：三列 —— .hero-main(弹性) / .hero-cta(竖排两个 sm 按钮)
    / .hero-score(152 宽 + 左侧 1px 分隔)。
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._score = 0
        self._title = "Keil MDK"
        self._ver = ""
        self._sub = ""
        self._tag = "正在检测"
        self._path = ""

        lay = QHBoxLayout(self)
        lay.setContentsMargins(22, 18, 22, 18)
        lay.setSpacing(24)

        # ---- 左：标签 / 标题 / 说明 ----
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(0)
        self._tag_host = QWidget(self)
        self._tag_host.setFixedHeight(22)
        self._tag_host.setMinimumWidth(120)
        self._tag_host.paintEvent = lambda _e, w=self._tag_host: self._paint_tag(w)
        row0 = QHBoxLayout()
        row0.setContentsMargins(0, 0, 0, 0)
        row0.addWidget(self._tag_host)
        row0.addStretch(1)
        left.addLayout(row0)
        left.addSpacing(12)
        self._title_host = QWidget(self)
        self._title_host.setFixedHeight(24)
        self._title_host.paintEvent = lambda _e, w=self._title_host: self._paint_title(w)
        left.addWidget(self._title_host)
        left.addSpacing(7)
        self._sub_host = QWidget(self)
        self._sub_host.setFixedHeight(40)
        self._sub_host.paintEvent = lambda _e, w=self._sub_host: self._paint_sub(w)
        left.addWidget(self._sub_host)
        left.addStretch(1)
        lay.addLayout(left, 1)

        # ---- 中：竖排 CTA（贴右，垂直居中）----
        cta = QVBoxLayout()
        cta.setContentsMargins(0, 0, 0, 0)
        cta.setSpacing(8)
        cta.addStretch(1)
        self.btn_run = btn("打开 µVision", "primary", "sm", "i-play")
        self.btn_log = btn("运行日志", "onDark", "sm", "i-terminal")
        cta.addWidget(self.btn_run, 0, Qt.AlignLeft)
        cta.addWidget(self.btn_log, 0, Qt.AlignLeft)
        cta.addStretch(1)
        lay.addLayout(cta, 0)

        # ---- 右：健康分 ----
        self.score_host = QWidget(self)
        self.score_host.setFixedWidth(152)
        self.score_host.paintEvent = lambda _e, w=self.score_host: self._paint_score(w)
        lay.addWidget(self.score_host, 0)

    # ---- 数据 ----
    def set_data(self, title: str, ver: str, sub: str, tag: str,
                 path: str = "", score: int = 0):
        self._title, self._ver, self._sub = title, ver, sub
        self._tag, self._path, self._score = tag, path, score
        for w in (self._tag_host, self._title_host, self._sub_host, self.score_host):
            w.update()
        self.update()

    # ---- 底板 ----
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(self.rect())
        body = QPainterPath()
        body.addRoundedRect(r, RAD_XL, RAD_XL)
        p.fillPath(body, qc("ink900"))

        p.save()
        p.setClipPath(body)
        # 点阵：照设计稿 ::before 的 115deg 遮罩，从左下往右上淡出
        step = 14
        p.setPen(Qt.NoPen)
        span = self.width() * 0.906 + self.height() * 0.423
        y = 8
        while y < self.height():
            x = 8
            while x < self.width():
                t = (x * 0.906 + y * 0.423) / span
                k = (0.60 - t) / 0.46
                if k > 0:
                    p.setBrush(QColor(255, 255, 255, int(20 * min(1.0, k))))
                    p.drawEllipse(QPointF(x, y), .85, .85)
                x += step
            y += step
        # 照设计稿 .hero::after：right:-70 / top:-90 的 300×300 方块，
        # radial-gradient(circle, rgba(198,242,78,.17), transparent 66%)
        cx, cy = r.right() - 80, 60
        glow = QRadialGradient(QPointF(cx, cy), 150)
        glow.setColorAt(0.0, QColor(198, 242, 78, 43))
        glow.setColorAt(0.66, QColor(198, 242, 78, 0))
        glow.setColorAt(1.0, QColor(198, 242, 78, 0))
        p.setBrush(glow)
        p.drawEllipse(QPointF(cx, cy), 150, 150)
        p.restore()

        p.setPen(QPen(qc("ink700"), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(body)
        p.end()

    # ---- 三块自绘 ----
    def _paint_tag(self, w: QWidget):
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing, True)
        f = ui_font(F11, W_UI)
        fm = QFontMetrics(f)
        tw = fm.horizontalAdvance(self._tag) + 24
        r = QRectF(0, 0.5, tw, 21)
        path = QPainterPath()
        path.addRoundedRect(r, 11, 11)
        p.fillPath(path, QColor(198, 242, 78, 36))
        p.setPen(QPen(QColor(198, 242, 78, 61), 1))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(qc("lime400"))
        p.drawEllipse(QPointF(9, 11), 2.5, 2.5)
        p.setFont(f)
        p.setPen(qc("lime400"))
        p.drawText(QRectF(16, 0, tw - 22, 21),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._tag)
        p.end()

    def _paint_title(self, w: QWidget):
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing, True)
        f = ui_font(F16, W_DISPLAY)
        p.setFont(f)
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(0, 0, w.width(), 24),
                   int(Qt.AlignLeft | Qt.AlignVCenter), self._title)
        if self._ver:
            x = QFontMetrics(f).horizontalAdvance(self._title) + 8
            vf = mono_font(F11, W_UI)
            vfm = QFontMetrics(vf)
            vw = vfm.horizontalAdvance(self._ver) + 14
            r = QRectF(x, 3, vw, 18)
            path = QPainterPath()
            path.addRoundedRect(r, 5, 5)
            p.fillPath(path, QColor(255, 255, 255, 18))
            p.setPen(QPen(QColor(255, 255, 255, 22), 1))
            p.setBrush(Qt.NoBrush)
            p.drawPath(path)
            p.setFont(vf)
            p.setPen(qc("on_dark2"))
            p.drawText(r, int(Qt.AlignCenter), self._ver)
        p.end()

    def _paint_sub(self, w: QWidget):
        p = QPainter(w)
        p.setFont(ui_font(F12))
        p.setPen(qc("on_dark2"))
        text = self._sub
        if self._path:
            text = f"{self._sub} · {self._path}" if self._sub else self._path
        p.drawText(QRectF(0, 0, w.width(), 40),
                   int(Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap), text)
        p.end()

    def _paint_score(self, w: QWidget):
        p = QPainter(w)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setPen(QPen(rgba("line_dark", .9), 1))
        p.drawLine(QPointF(0.5, 2), QPointF(0.5, w.height() - 2))

        p.setFont(mono_font(F27, W_DISPLAY))
        num = str(self._score)
        fm = QFontMetrics(mono_font(F27, W_DISPLAY))
        nw = fm.horizontalAdvance(num)
        # 整组垂直居中：数字 34 + 标签 16 + track 4 + 间距
        top = max(2.0, (w.height() - (34 + 8 + 15 + 10 + 4)) / 2.0)
        p.setPen(qc("primary"))
        p.drawText(QRectF(24, top, nw + 6, 34),
                   int(Qt.AlignLeft | Qt.AlignVCenter), num)
        p.setFont(ui_font(F11, W_UI))
        p.setPen(QColor("#8A93A3"))
        p.drawText(QRectF(24 + nw + 3, top + 12, 40, 20),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "/100")
        p.setFont(ui_font(F11))
        p.setPen(QColor("#8A93A3"))
        p.drawText(QRectF(24, top + 34 + 8, w.width() - 24, 15),
                   int(Qt.AlignLeft | Qt.AlignVCenter), "环境健康分")
        tr = QRectF(24, top + 34 + 8 + 15 + 10, w.width() - 24, 4)
        tp = QPainterPath()
        tp.addRoundedRect(tr, 2, 2)
        p.fillPath(tp, QColor(255, 255, 255, 26))
        if self._score > 0:
            fp = QPainterPath()
            fp.addRoundedRect(QRectF(tr.left(), tr.top(),
                                     tr.width() * self._score / 100.0, 4), 2, 2)
            p.fillPath(fp, qc("primary"))
        p.end()


class HomePage(Page):
    key = "home"
    title = "概览"
    crumb = "工作台 › 概览"

    def build(self):
        self.head = self.add_head(
            "概览",
            "本机 ARM 开发环境准备情况 · 正在读取…",
            [btn("重新检查", "ghost", "md", "i-refresh"),
             btn("开始安装", "primary", "md", "i-play")],
            pill=("检测中", "idle"),
        )
        self.head.actions[0].clicked.connect(self.on_rescan)
        self.head.actions[1].clicked.connect(self.on_install_keil)

        # ---- Hero ----
        self.hero = HeroCard(self.inner)
        self.hero.btn_run.clicked.connect(self.on_open_uv4)
        self.hero.btn_log.clicked.connect(lambda: self.window().navigate("log"))
        self.root.addWidget(self.hero)
        self.root.addSpacing(16)

        col, rail = self.add_grid()

        # ---- 组件状态 ----
        comp = CardBox("组件状态", "逐个核对安装路径与版本号", icon="i-box")
        comp.head.hint.setCursor(Qt.PointingHandCursor)
        col.addWidget(comp)
        self.comp_rows: dict[str, CompRow] = {}
        self.comp_tags: dict[str, Tag] = {}
        specs = [
            ("keil", "i-shield", "Keil MDK", "编译器与 µVision IDE", ""),
            ("uv4", "i-search", "UV4.exe 索引", "定位 µVision 可执行文件", ""),
            ("ch340", "i-usb", "CH340 串口驱动", "开发板 USB 转串口", ""),
            ("pack", "i-folder", "器件资源包", "从 assets 目录装载", ""),
        ]
        body = QWidget()
        bl = QVBoxLayout(body)
        bl.setContentsMargins(18, 6, 18, 14)
        bl.setSpacing(0)
        for i, (key, icon, name, meta, tone) in enumerate(specs):
            tag = Tag("检测中", "idle", dot=True)
            row = CompRow(icon, name, meta, tag, tone, body, first=(i == 0))
            bl.addWidget(row)
            self.comp_rows[key] = row
            self.comp_tags[key] = tag
        comp.add(body)

        # ---- 资源清单 ----
        self.pack_box = CardBox("资源清单", "", hint_color="faint",
                                on_hint=lambda: self.open_path(self.store.assets),
                                icon="i-folder")
        col.addWidget(self.pack_box)
        self._pack_body = QWidget()
        self._pack_lay = QVBoxLayout(self._pack_body)
        self._pack_lay.setContentsMargins(18, 6, 18, 14)
        self._pack_lay.setSpacing(0)
        self.pack_box.add(self._pack_body)

        # ---- 体检 ----
        self.check_box = CardBox("环境体检", "", icon="i-shield")
        rail.addWidget(self.check_box)
        self._check_body = QWidget()
        self._check_lay = QVBoxLayout(self._check_body)
        self._check_lay.setContentsMargins(18, 6, 18, 16)
        self._check_lay.setSpacing(0)
        self.check_box.add(self._check_body)

        # ---- 最近活动 ----
        act = CardBox("最近活动", "全部 ›", on_hint=lambda: self.window().navigate("log"),
                      hint_color="lime700", icon="i-clock")
        rail.addWidget(act)
        self._act_body = QWidget()
        self._act_lay = QVBoxLayout(self._act_body)
        self._act_lay.setContentsMargins(18, 6, 18, 14)
        self._act_lay.setSpacing(0)
        act.add(self._act_body)
        self._act_lines: list[ActLine] = []

    # ---------- 刷新 ----------
    def refresh(self):
        env = self.store.env
        assets = self.store.assets
        packs = core.asset_inventory(assets)
        n_ok = sum(1 for it in packs if it.path.exists())
        local_pk = core.local_packs(assets)
        packs_bytes = sum(p.stat().st_size for p in local_pk.values())

        checks = [
            ("Keil MDK 已安装", "是" if env.keil_ok else "否", env.keil_ok),
            ("编译器已注册", f"{1 if env.uv4 else 0} 个", bool(env.uv4)),
            ("资源包完整", f"{n_ok} / {len(packs)}", n_ok == len(packs)),
            ("CH340 驱动就绪", "是" if env.ch340 else "否", bool(env.ch340)),
            ("管理员权限", "是" if env.admin else "否", bool(env.admin)),
        ]
        passed = sum(1 for _, _, ok in checks if ok)
        score = int(round(passed / len(checks) * 100))
        ready = bool(env.keil_ok and env.ch340 and env.uv4)
        pending = len(checks) - passed

        self.head.set_pill("环境就绪" if ready else f"{pending} 项待处理",
                           "ok" if ready else "warn")
        when = env.checked_at.strftime("%H:%M")
        self.head.set_sub(
            f"Keil MDK {'已安装' if env.keil_ok else '未安装'} · "
            f"UV4 索引 {len(env.uv4)} 处 · 资源包 {n_ok}/{len(packs)} 完整 · "
            f"{when} 检测")

        self.hero.set_data(
            title=("Keil MDK 已就绪" if env.keil_ok else "Keil MDK 待安装"),
            ver=(f"v{env.uv4_ver}" if env.uv4_ver else ""),
            sub=(f"注册表指向 {env.keil_path}" if env.keil_path
                 else "尚未检测到 Keil 安装，可在「安装 Keil」页开始。"),
            tag=f"检查完成 · {when}",
            path="", score=score)

        self._set_comp("keil", env.keil_ok, "已安装" if env.keil_ok else "未安装",
                       env.keil_path or "未在注册表中找到")
        self._set_comp("uv4", bool(env.uv4), f"{len(env.uv4)} 处",
                       env.uv4[0] if env.uv4 else "尚未建立索引")
        self._set_comp("ch340", bool(env.ch340),
                       "已安装" if env.ch340 else "未安装",
                       "CH341SER 驱动服务")
        n_pack = len(core.local_packs(assets))
        self._set_comp("pack", n_pack > 0 or n_ok == len(packs),
                       f"{n_pack} 个已下载" if n_pack else f"{n_ok}/{len(packs)}",
                       f"{n_pack} 个器件包 · {core.human_size(packs_bytes)}"
                       if n_pack else str(assets))

        self._rebuild_packs(packs)
        self._rebuild_checks(checks)
        self._rebuild_activity()
        self.check_box.head.set_hint(f"{passed}/{len(checks)} 通过 · {score} 分",
                                     "ok" if passed == len(checks) else "warn")

    def _set_comp(self, key: str, ok: bool, text: str, meta: str):
        tag = self.comp_tags.get(key)
        if tag:
            tag.set(text, "ok" if ok else "warn")
        row = self.comp_rows.get(key)
        if row is not None:
            row.set_meta(meta)

    def _rebuild_packs(self, packs):
        while self._pack_lay.count():
            it = self._pack_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        n_ok = sum(1 for it in packs if it.path.exists())
        self.pack_box.head.set_hint(f"{n_ok} / {len(packs)} 完整 ›", "faint")
        for i, item in enumerate(packs):
            row = QWidget()
            row.setFixedHeight(40)
            rl = QHBoxLayout(row)
            rl.setContentsMargins(0, 0, 0, 0)
            rl.setSpacing(10)
            rl.addWidget(label(item.label, F12, "text", W_UI))
            rl.addStretch(1)
            if item.path.is_dir():
                files = [f for f in item.path.rglob("*") if f.is_file()]
                size = sum(f.stat().st_size for f in files)
                rl.addWidget(label(f"{len(files)} 个", F11, "faint", mono=True))
            else:
                size = item.path.stat().st_size if item.path.exists() else 0
                rl.addWidget(label(core.human_size(size), F11, "faint", mono=True))
            rl.addWidget(Tag("完整" if item.path.exists() else "缺失",
                             "ok" if item.path.exists() else "warn"))
            if i:
                _row_line(row, True)
            self._pack_lay.addWidget(row)

    def _rebuild_checks(self, checks):
        while self._check_lay.count():
            it = self._check_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        for i, (name, val, ok) in enumerate(checks):
            self._check_lay.addWidget(CheckLine(name, val, ok, first=(i == 0)))

    def _rebuild_activity(self):
        while self._act_lay.count():
            it = self._act_lay.takeAt(0)
            if it.widget():
                it.widget().deleteLater()
        recs = list(reversed(self.store.logs[-5:]))
        if not recs:
            self._act_lay.addWidget(label("还没有活动记录", F12, "faint"))
            return
        for i, r in enumerate(recs):
            self._act_lay.addWidget(
                ActLine(r.clock, r.msg, first=(i == 0)))

    # ---------- 动作 ----------
    def on_rescan(self):
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.log("重新检测本机环境", "info", "scan")
        env = self.store.refresh_env()
        n_ok = sum(1 for p in env.ports if p.status == "ok")
        self.notify(f"检测完成 · Keil {'已装' if env.keil_ok else '未装'} · "
                    f"串口 {n_ok} 个可用", "ok")

    def on_rescan_uv4(self):
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.set_busy(True)
        self.store.log("开始索引 UV4.exe", "info", "scan")
        self.notify("正在后台索引 UV4.exe …", "info")
        task = workers.Task(self)
        task.done.connect(self._on_index_done)
        self._task = task
        task.run(workers.index_task(quick=True))

    def _on_index_done(self, res):
        self.store.set_busy(False)
        n = res.exit_code if isinstance(res.exit_code, int) else 0
        self.store.refresh_env()
        self.store.log(f"UV4 索引完成：{n} 处", "ok" if res.ok else "error", "scan")
        self.notify(f"UV4 索引完成，共 {n} 处", "ok" if res.ok else "error")

    def on_install_keil(self):
        self.window().navigate("keil")

    def on_install_driver(self):
        self.window().navigate("driver")

    def on_open_uv4(self):
        env = self.store.env
        if env.uv4:
            if self.run_plain(env.uv4[0]):
                self.store.log(f"启动 {env.uv4[0]}", "info", "app")
        else:
            self.notify("没有可用的 UV4.exe，先安装 Keil 或建立索引", "warn")
            self.store.log("没有可用的 UV4.exe，请先安装 Keil 或建立索引", "warn", "app")
            self.window().navigate("settings")


def _row_line(row: QWidget, draw: bool = True):
    """给普通 QWidget 行补一条上边框。"""
    def paint(_e):
        if not draw:
            return
        p = QPainter(row)
        p.setPen(QPen(qc("line"), 1))
        p.drawLine(QPointF(0, 0.5), QPointF(row.width(), 0.5))
        p.end()
    row.paintEvent = paint
    return paint
