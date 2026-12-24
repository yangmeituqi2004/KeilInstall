# -*- coding: utf-8 -*-
"""设计变量与全局样式：墨黑工业底 + 电光青柠，快 / 准 / 有精神。

数值与设计稿 tokens.css 一一对应，改色改字号只改这里。

字号只有五档：11 / 12 / 13 / 16 / 27
字重只有四档：400 正文 · 500 控件 · 600 标题 · 700 大标题
"""
from __future__ import annotations

from PySide6.QtGui import QColor, QFont

# ---------- 颜色 ----------
C = {
    # 墨色（标题栏、侧栏、终端、Hero）
    "ink950": "#0B0E13",
    "ink900": "#10141B",
    "ink850": "#161B24",
    "ink800": "#1C222C",
    "ink700": "#262E3A",
    "ink600": "#333D4C",
    # 电光青柠（唯一强调色）
    "primary": "#C6F24E",        # lime-500：主按钮底、选中条、进度填充
    "primary_hover": "#DAFB84",  # lime-400
    "primary_press": "#A9D93A",  # lime-600
    "primary_soft": "#EFFAD2",   # lime-tint：浅色强调底
    "primary_ink": "#2A3608",    # lime-ink：青柠底上的字
    "lime700": "#8FB823",
    "lime600": "#A9D93A",
    "lime500": "#C6F24E",
    "lime400": "#DAFB84",
    # 珊瑚橙（仅用于第二强调、错误提示圆点）
    "accent": "#E4471F",
    "accent_soft": "#FFE8E1",
    # 语义
    "ok": "#0B6B49",
    "ok_soft": "#DEF4EA",
    "warn": "#7F5108",
    "warn_soft": "#FAEED1",
    "danger": "#A82E16",
    "danger_soft": "#FCE2DB",
    # 表面
    "bg": "#F6F5F1",
    "surface": "#FFFFFF",
    "surface2": "#F0EFE9",   # sunken
    "surface3": "#F0EFE9",
    "surface_hover": "#FAF9F5",
    # 分隔线
    "line": "#E5E2D9",
    "line2": "#D3D0C5",
    "line_dark": "#2A3140",
    # 文字
    "text": "#10141B",
    "muted": "#5A6270",
    "faint": "#636B78",
    "on_dark": "#EAEDF2",
    "on_dark2": "#A3ABBA",
    # 圆点
    "dot_ok": "#2FA76F",
    "dot_warn": "#D08A1E",
    "dot_busy": "#A9D93A",
    "dot_idle": "#9C9C93",
    "ring": "#6E8F13",
    # 浅色补充（设计稿 tokens.css 里的 text-2 / 状态栏底）
    "text2": "#39414F",
    "statusbar": "#F1F0EA",
    "term_text": "#AEB6C4",
    "term_dim": "#7A8394",
    "nav_dim": "#8A93A3",
}


def rgba(key: str, alpha: float) -> QColor:
    """取颜色并直接给一个不透明度，写自绘代码时省事。"""
    c = QColor(C.get(key, key))
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c

# ---------- 字体 ----------
# 主字体用楷体（KaiTi）：笔锋有顿挫，小字号下比细黑体更容易分辨字形，
# 中文衬线也让工业风的界面多一分手感。Windows 自带「楷体」「华文楷体」，
# 两者都只有 Regular / Bold 两档，所以字重只分「常规」与「加粗」两层。
UI_FAMILIES = [
    "楷体",
    "KaiTi",
    "华文楷体",
    "STKaiti",
    "华文细黑",
    "STXihei",
    "黑体",
    "SimHei",
    "Microsoft YaHei UI",
    "Microsoft YaHei",
]
MONO_FAMILIES = ["Cascadia Mono", "Consolas", "Courier New"]

# 五档字号（楷体骨架偏小，整体比黑体版上调一档，保证 14px 起跳）
F11, F12, F13, F16, F27 = 13, 14, 15, 18, 31
# 旧名保留（避免一次性改动所有页面），归一化到五档
F15, F20 = F16, F27

# 楷体在系统里只有 Regular 与 Bold 两档，中间的字重会被 Qt 吸到 Regular（就是"太细"的来源）。
# 所以基准正文直接取 Bold：楷体的加粗是原字形外扩，笔锋和结构都还在，
# 只是笔画从 1.6px 涨到 2.4px，14px 下清楚得多。
# 层级改由「字号 + 颜色」承担，W_DIM 专门留给故意压弱的元信息。
W_BODY, W_UI, W_STRONG, W_DISPLAY = 700, 700, 700, 700
W_DIM = 400

# ---------- 尺寸（与 app.css 的网格一致） ----------
TB_H = 46          # 标题栏 46
SB_W = 236         # 侧栏 236
STB_H = 26         # 状态栏 26
MAIN_PAD = (20, 26, 26, 26)   # 内容区 padding 上/右/下/左
RAIL_W = 336       # 右栏 336
GAP = 16           # 栅格间距
CARD_GAP = 14      # 纵向卡片间距
RAD_XS, RAD_SM, RAD_MD, RAD_LG, RAD_XL = 5, 7, 9, 13, 18


def _qt_weight(weight: int) -> QFont.Weight:
    """楷体只有 Regular / Bold 两档，中间值一律吸附，避免 Qt 合成出假字重。"""
    return QFont.Weight.Normal if weight <= 450 else QFont.Weight.Bold


def ui_font(size: int = F12, weight: int = W_BODY) -> QFont:
    f = QFont()
    f.setFamilies(UI_FAMILIES)
    f.setPixelSize(size)
    f.setWeight(_qt_weight(weight))
    f.setStyleStrategy(QFont.PreferAntialias)
    return f


def mono_font(size: int = F11, weight: int = W_BODY) -> QFont:
    f = QFont()
    f.setFamilies(MONO_FAMILIES + UI_FAMILIES)
    f.setPixelSize(size)
    f.setWeight(_qt_weight(weight))
    return f


def qc(key: str) -> QColor:
    return QColor(C.get(key, key))


BASE_QSS = f"""
* {{ outline: none; }}
QWidget {{ background: transparent; color: {C['text']}; }}
QToolTip {{
    background: {C['ink900']}; color: {C['on_dark']}; border: 1px solid {C['ink700']};
    border-radius: 6px; padding: 5px 8px; font-size: {F12}px;
}}
QScrollArea {{ border: 0; background: transparent; }}

QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; }}
QScrollBar::handle:vertical {{
    background: #CFCCC1; border-radius: 5px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: #B6B3A6; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}

QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; }}
QScrollBar::handle:horizontal {{
    background: #CFCCC1; border-radius: 5px; min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{ background: #B6B3A6; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}
"""


def button_qss() -> str:
    """三档尺寸 28 / 32 / 38，圆角 7，主按钮青柠底墨字。"""
    return f"""
QPushButton {{
    background: {C['surface']};
    border: 1px solid {C['line2']};
    border-radius: {RAD_SM}px;
    color: {C['text']};
    padding: 0 13px;
    font-size: {F13}px;
    font-weight: 500;
}}
QPushButton:hover {{ background: {C['surface_hover']}; border-color: #C2BFB2; }}
QPushButton:pressed {{ background: {C['surface2']}; }}
QPushButton:disabled {{
    background: {C['surface2']}; border-color: {C['line']}; color: {C['faint']};
}}

QPushButton[kind="primary"] {{
    background: {C['primary']}; border-color: {C['primary']};
    color: {C['primary_ink']}; font-weight: 600;
}}
QPushButton[kind="primary"]:hover {{
    background: {C['primary_hover']}; border-color: {C['primary_hover']};
}}
QPushButton[kind="primary"]:pressed {{ background: {C['primary_press']}; }}
QPushButton[kind="primary"]:disabled {{
    background: #E7E6DA; border-color: #E7E6DA; color: #9A9A8F;
}}

QPushButton[kind="ghost"] {{
    background: transparent; border-color: transparent; color: {C['muted']};
}}
QPushButton[kind="ghost"]:hover {{ background: rgba(16,20,27,0.055); color: {C['text']}; }}
QPushButton[kind="ghost"]:pressed {{ background: rgba(16,20,27,0.09); }}

QPushButton[kind="onDark"] {{
    background: rgba(255,255,255,0.055);
    border: 1px solid rgba(255,255,255,0.10);
    color: {C['on_dark']};
}}
QPushButton[kind="onDark"]:hover {{
    background: rgba(255,255,255,0.11);
    border-color: rgba(255,255,255,0.18);
}}
QPushButton[kind="onDark"]:pressed {{ background: rgba(255,255,255,0.16); }}
QPushButton[kind="onDark"]:disabled {{
    background: rgba(255,255,255,0.04);
    border-color: rgba(255,255,255,0.06);
    color: #6C7484;
}}

QPushButton[kind="danger"] {{
    background: {C['danger_soft']}; border-color: rgba(201,58,33,0.28);
    color: {C['danger']};
}}
QPushButton[kind="danger"]:hover {{ background: #FBD9D1; border-color: rgba(201,58,33,0.45); }}

QPushButton[size="sm"] {{ padding: 0 10px; font-size: {F12}px; }}
QPushButton[size="lg"] {{ padding: 0 18px; font-size: {F13}px; border-radius: {RAD_MD}px; }}

QPushButton[kind="link"] {{
    background: transparent; border: 0; color: {C['primary_ink']};
    font-weight: 600; padding: 0 2px; text-align: left;
}}
QPushButton[kind="link"]:hover {{ color: {C['lime700']}; }}

QLineEdit {{
    background: {C['surface']}; border: 1px solid {C['line2']}; border-radius: {RAD_SM}px;
    padding: 0 10px; font-size: {F12}px; color: {C['text']};
    selection-background-color: {C['primary']}; selection-color: {C['primary_ink']};
}}
QLineEdit:hover {{ border-color: #C2BFB2; }}
QLineEdit:focus {{ border-color: {C['lime700']}; }}
QLineEdit::placeholder {{ color: {C['faint']}; }}

QComboBox {{
    background: {C['surface']}; border: 1px solid {C['line2']}; border-radius: {RAD_SM}px;
    padding: 0 10px; font-size: {F12}px; min-height: 30px;
}}
QComboBox:hover {{ border-color: #C2BFB2; }}

QPlainTextEdit {{
    background: {C['surface']}; border: 1px solid {C['line2']}; border-radius: {RAD_MD}px;
    padding: 8px 10px; color: {C['text']}; font-size: {F12}px;
    selection-background-color: {C['primary']}; selection-color: {C['primary_ink']};
}}
"""
