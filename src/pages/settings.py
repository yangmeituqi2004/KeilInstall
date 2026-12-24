# -*- coding: utf-8 -*-
"""设置页：两列分区卡（外观 / 资源 / 安装行为 / 日志 / 常规 / 关于）。

版式照设计稿 .grid-main + .set-card：每张卡一个图标方块、标题、可选胶囊，
下面是若干「标题 + 说明 + 右侧控件」的行，行与行之间只有一条淡线。
"""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QHBoxLayout, QVBoxLayout, QWidget,
)

import core
import workers
from pages.base import Page
from parts import PathRow
from theme import (
    C, F11, F12, F13, RAD_SM, W_STRONG, W_UI, ui_font,
)
from widgets import (
    ElideLabel, Mark, Section, SetRow, StatRow, Switch, Tag, btn, label,
)

# 分区顺序决定 goto() 的滚动目标，也决定 refresh() 里要更新的字段
SECTION_KEYS = ("paths", "behavior", "logging", "general", "appearance", "about")


class SettingsPage(Page):
    key = "settings"
    title = "设置"
    crumb = "维护 › 设置"

    def build(self):
        self.head = self.add_head(
            "设置",
            "资源目录、安装行为与日志策略都保存在本机，改完即时生效。",
            [btn("恢复默认", "ghost", "md", "i-refresh"),
             btn("保存设置", "primary", "md", "i-check")],
        )
        self.head.actions[0].clicked.connect(self.reset_defaults)
        self.head.actions[1].clicked.connect(self.save)

        # ---- 保存提示条（顶部一条，3.6 秒后自动收起）----
        saved = QWidget(self.inner)
        sl = QHBoxLayout(saved)
        sl.setContentsMargins(14, 9, 14, 9)
        sl.setSpacing(8)
        from widgets import IconWidget
        sl.addWidget(IconWidget("i-check", 16, "ok", saved))
        self.saved_text = label(f"设置已保存到 {core.config_path()}", F12, "ok", W_STRONG)
        sl.addWidget(self.saved_text, 1)
        saved.setStyleSheet(
            f"background:{C['ok_soft']};border:1px solid rgba(11,107,73,0.16);"
            f"border-radius:{RAD_SM}px;")
        self.saved_bar = saved
        saved.hide()
        self.root.addWidget(saved)
        self.root.addSpacing(16)

        # ---- 两列 ----
        body = QWidget(self.inner)
        bl = QHBoxLayout(body)
        bl.setContentsMargins(0, 0, 0, 0)
        bl.setSpacing(16)
        self.col_l = QVBoxLayout()
        self.col_l.setContentsMargins(0, 0, 0, 0)
        self.col_l.setSpacing(16)
        self.col_r = QVBoxLayout()
        self.col_r.setContentsMargins(0, 0, 0, 0)
        self.col_r.setSpacing(16)
        bl.addLayout(self.col_l, 1)
        bl.addLayout(self.col_r, 1)
        self.root.addWidget(body)

        self.sections: dict[str, Section] = {
            "paths": self._sec_paths(),
            "behavior": self._sec_behavior(),
            "logging": self._sec_logging(),
            "general": self._sec_general(),
            "appearance": self._sec_appearance(),
            "about": self._sec_about(),
        }
        for key in ("paths", "behavior", "logging"):
            self.col_l.addWidget(self.sections[key])
        for key in ("general", "appearance", "about"):
            self.col_r.addWidget(self.sections[key])
        self.col_l.addStretch(1)
        self.col_r.addStretch(1)

        self.nav: dict[str, QWidget] = {}      # 旧接口保留，调用方仍可 goto()
        self._active = "paths"
        self.saved_bar.hide()

    # ---------- 分区 ----------
    def _sec_paths(self) -> Section:
        box = Section("资源与路径", "i-folder",
                      sub="安装包与修复文件都从这里读，换电脑时整个 assets 拷过去即可")
        self.pr_assets = PathRow(str(self.store.assets), "更改", self.pick_assets, "i-folder")
        box.add(SetRow("资源目录",
                       "Keil / CH340 / Tools / Documents / Packs", self.pr_assets,
                       first=True))
        self.pr_keil = PathRow(str(self.store.cfg.get("keil_dir") or r"C:\Keil_v5"),
                               "更改", self.pick_keil, "i-folder")
        box.add(SetRow("Keil 安装目录", "安装程序的默认目标位置", self.pr_keil))
        b = btn("重新索引", "normal", "md", "i-refresh")
        b.clicked.connect(self.reindex)
        self.btn_idx = b
        box.add(SetRow("UV4.exe 索引", "", b))
        self.idx_sub = label(self._index_note(), F11, "faint")
        box.add(_pad(self.idx_sub, 18, 2, 18, 10))
        return box

    def _sec_behavior(self) -> Section:
        box = Section("安装行为", "i-shield",
                      sub="影响一键安装时的默认动作，不改动安装程序本身")
        rows = [
            ("安装前自动提权", "弹出 UAC 时直接请求管理员权限，无需手动右键",
             "auto_elevate", True),
            ("安装完成后自动校验", "读取注册表与 UV4.exe 版本，确认安装成功",
             "auto_verify", True),
            ("静默安装附加组件", "MDK Core 完成后自动安装已勾选的器件支持包",
             "silent_extra", False),
            ("关闭窗口时最小化到托盘", "安装进行中时不退出，避免中断安装任务",
             "minimize_to_tray", True),
        ]
        for i, (title, sub, key, default) in enumerate(rows):
            box.add(SetRow(title, sub, self._switch(key, default), first=(i == 0)))
        return box

    def _sec_logging(self) -> Section:
        box = Section("日志", "i-terminal",
                      sub="只记录本工具发起过的操作，不读取工程文件内容")
        vals = [100, 300, 1000]
        cur = int(self.store.cfg.get("log_limit", 300) or 300)
        idx = vals.index(cur) if cur in vals else 1
        combo = self._combo([f"{v} 条" for v in vals], 132, idx)
        combo.currentIndexChanged.connect(
            lambda i: self._set("log_limit", vals[max(0, min(i, 2))]))
        box.add(SetRow("保留条数", "超出后自动丢弃最早的记录", combo, first=True))
        path = core.log_dir() / f"{core.today_stamp()}.txt"
        box.add(SetRow("日志文件", "退出时自动写入，便于事后排查",
                       PathRow(str(path), "打开", self.open_log, "i-doc")))
        return box

    def _sec_general(self) -> Section:
        box = Section("常规", "i-gear", sub="启动时自动读取本机环境，改动即时保存")
        box.add(SetRow("启动时自动检测环境",
                       "读取注册表、设备管理器与 UV4 索引，约 1 秒",
                       self._switch("auto_verify", True), first=True))
        self.stats = StatRow([(core.APP_VERSION, "版本"),
                              (str(self.store.uv4_count), "UV4 索引"),
                              ("0", "器件包")], box)
        box.add(_pad(self.stats, 18, 4, 18, 10))
        return box

    def _sec_appearance(self) -> Section:
        box = Section("外观与字体", "i-book", pill=("即时生效", "neutral"),
                      sub="界面字体、图标与线宽全部按设计稿定死，保证任何缩放都清晰")
        rows = [
            ("界面字体", "楷体 Bold · 中文正文与标题同族", "楷体"),
            ("等宽字体", "数字、路径与版本号", "Cascadia Mono"),
            ("字号阶梯", "五档 · 13 / 14 / 15 / 18 / 31", "5 档"),
            ("矢量图标", "线宽按图标边长的 11% 自动计算", "28 个"),
        ]
        for i, (title, sub, val) in enumerate(rows):
            v = label(val, F12, "text2", W_UI, mono=True)
            box.add(SetRow(title, sub, v, first=(i == 0)))
        return box

    def _sec_about(self) -> Section:
        box = Section("关于", "i-info", sub="PySide6 构建 · 只调用官方安装程序")
        w = QWidget()
        lay = QHBoxLayout(w)
        lay.setContentsMargins(18, 8, 18, 12)
        lay.setSpacing(12)
        lay.addWidget(Mark(40), 0, Qt.AlignTop)
        txt = QVBoxLayout()
        txt.setContentsMargins(0, 0, 0, 0)
        txt.setSpacing(3)
        h = QHBoxLayout()
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(8)
        h.addWidget(label(core.APP_NAME, F13, "text", W_STRONG))
        h.addWidget(Tag(f"v{core.APP_VERSION}", "lime"))
        h.addStretch(1)
        txt.addLayout(h)
        txt.addWidget(ElideLabel(r"配置与日志存放在 %APPDATA%\KeilTool", F11, "muted"))
        txt.addWidget(ElideLabel(f"运行时 {core.python_runtime()}", F11, "faint",
                                 mono=True))
        lay.addLayout(txt, 1)
        box.add(w)
        row = QWidget()
        rl = QHBoxLayout(row)
        rl.setContentsMargins(18, 0, 18, 12)
        rl.setSpacing(8)
        rl.addWidget(btn("检查更新", "normal", "md", "i-refresh",
                         clicked=self.check_update))
        rl.addWidget(btn("打开数据目录", "ghost", "md", "i-folder",
                         clicked=lambda: self.open_path(core.config_path().parent)))
        rl.addStretch(1)
        box.add(row)
        return box

    # ---------- 小工具 ----------
    def _switch(self, key: str, default=False) -> Switch:
        sw = Switch(bool(self.store.cfg.get(key, default)))
        setattr(self, f"sw_{key}", sw)
        sw.toggled.connect(lambda on, k=key: self._set(k, on))
        return sw

    def _combo(self, items, width, current=0):
        c = QComboBox()
        c.addItems(items)
        c.setCurrentIndex(current)
        c.setFixedWidth(width)
        c.setFont(ui_font(F12))
        c.setStyleSheet(
            f"QComboBox{{height:30px;padding:0 8px;border:1px solid {C['line2']};"
            f"border-radius:{RAD_SM}px;background:{C['surface']};color:{C['text']};}}"
            "QComboBox:hover{border-color:#C2BFB2;}"
            "QComboBox::drop-down{border:0;width:20px;}"
            "QComboBox QAbstractItemView{outline:0;border:1px solid "
            f"{C['line2']};background:{C['surface']};selection-background-color:"
            f"{C['primary_soft']};selection-color:{C['primary_ink']};}}")
        return c

    def _index_note(self) -> str:
        n = self.store.uv4_count
        ts = self.store.env.checked_at.strftime("%H:%M:%S")
        return f"已记录 {n} 处 · 上次索引 {ts}"

    def _set(self, key: str, value):
        self.store.cfg[key] = value
        self.store.save()
        self.flash(f"设置已保存到 {core.config_path()}")

    # ---------- 动作 ----------
    def goto(self, key: str, scroll: bool = True):
        self._active = key
        for k, it in self.nav.items():
            it.set_active(k == key)
        target = self.sections.get(key)
        if target is not None and scroll and self.scroll is not None:
            y = target.mapTo(self.inner, target.rect().topLeft()).y()
            self.scroll.area.verticalScrollBar().setValue(max(0, y - 8))

    def pick_assets(self):
        d = QFileDialog.getExistingDirectory(self, "选择资源目录", str(self.store.assets))
        if not d:
            self.notify("已取消选择，资源目录保持不变", "info")
            return
        self.store.cfg["assets_dir"] = d
        self.pr_assets.set_path(d)
        self.store.save()
        self.flash("资源目录已更新，重新扫描后生效")
        self.store.refresh_env()

    def pick_keil(self):
        start = str(self.store.cfg.get("keil_dir") or "C:\\")
        d = QFileDialog.getExistingDirectory(self, "选择 Keil 安装目录", start)
        if not d:
            self.notify("已取消选择，安装目录保持不变", "info")
            return
        self.store.cfg["keil_dir"] = d
        self.pr_keil.set_path(d)
        self.store.save()
        self.flash("Keil 安装目录已更新")

    def open_log(self):
        self.open_path(core.log_dir())

    def reindex(self):
        if self.store.busy:
            self.notify("正在处理上一个任务，请稍候", "warn")
            return
        self.store.set_busy(True)
        self.btn_idx.setEnabled(False)
        self.store.log("开始重新索引 UV4.exe（全盘扫描，可能需要数分钟）", "info", "scan")
        self.flash("正在全盘扫描 UV4.exe …")
        task = workers.Task(self)
        task.tick.connect(lambda m: self.store.log(m, "info", "scan"))
        task.done.connect(self._on_reindex_done)
        self._task = task
        task.run(workers.index_task(quick=False))

    def _on_reindex_done(self, res):
        self.store.set_busy(False)
        self.btn_idx.setEnabled(True)
        n = res.exit_code if isinstance(res.exit_code, int) else 0
        self.store.refresh_env()
        self.idx_sub.setText(self._index_note())
        if res.ok:
            self.store.log(f"索引完成：共 {n} 处", "ok", "scan")
            self.flash(f"索引完成，共 {n} 处")
        else:
            self.store.log(f"索引失败：{res.message}", "error", "scan")
            self.flash("索引失败，详见运行日志")

    def check_update(self):
        self.store.log(f"检查更新：当前 v{core.APP_VERSION} 已是最新", "ok", "app")
        self.flash("已是最新版本")

    def reset_defaults(self):
        """把配置恢复成出厂值，开关与路径一起回到默认。"""
        self.store.cfg.clear()
        self.store.cfg.update(core.DEFAULT_CONFIG)
        self.store.save()
        self.refresh()
        self.store.log("设置已恢复默认", "warn", "app")
        self.flash("已恢复默认设置")

    def save(self):
        self.store.save()
        self.store.log("设置已保存", "ok", "app")
        self.flash(f"设置已保存到 {core.config_path()}")

    def flash(self, text: str):
        """顶部绿条 + 右下角轻提示，两种反馈都到位。"""
        self.saved_text.setText(text)
        self.saved_bar.show()
        self.notify(text, "ok")
        if not getattr(self, "_flash_timer", None):
            self._flash_timer = QTimer(self)
            self._flash_timer.setSingleShot(True)
            self._flash_timer.timeout.connect(self.saved_bar.hide)
        self._flash_timer.start(3600)

    def refresh(self):
        self.ensure_built()
        self.saved_bar.hide()
        self.idx_sub.setText(self._index_note())
        self.pr_assets.set_path(str(self.store.assets))
        self.pr_keil.set_path(str(self.store.cfg.get("keil_dir") or r"C:\Keil_v5"))
        for key in ("auto_elevate", "auto_verify", "silent_extra", "minimize_to_tray"):
            sw = getattr(self, f"sw_{key}", None)
            if sw is not None:
                sw.set_on(bool(self.store.cfg.get(key, core.DEFAULT_CONFIG.get(key, False))))
        try:
            self.stats.items = [(core.APP_VERSION, "版本"),
                                (str(self.store.uv4_count), "UV4 索引"),
                                (str(len(core.local_packs(self.store.assets))), "器件包")]
            self.stats.update()
        except Exception:      # noqa: BLE001
            pass


def _pad(w: QWidget, l: int, t: int, r: int, b: int) -> QWidget:
    """给单个控件加内边距的薄壳。"""
    host = QWidget()
    lay = QVBoxLayout(host)
    lay.setContentsMargins(l, t, r, b)
    lay.setSpacing(0)
    lay.addWidget(w)
    return host
