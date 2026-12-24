# Keil 装机助手 2.4

给同学装 Keil MDK 用的一体化工具：装 Keil、装 CH340 串口驱动、驱动装失败时给修复文件，
三件事集中在一个窗口里。界面是 PySide6 原生实现，不依赖 Web 运行时。

![概览](docs/home.png)

## 下载安装

到 [Releases](../../releases/latest) 下载 `Setup.exe`（约 1.9 GB，含全部安装包与工具资料），
双击按向导安装即可，安装完会从开始菜单 / 桌面启动 KeilInstaller。

也可以只下载绿色版 `KeilTool.exe`（约 44 MB），放到带有 `assets/` 资源的目录里运行。

## 自行准备资源

仓库只放源码与设计稿，不收录第三方安装包与文档（体积大、许可各不相同）。
按下面结构准备 `assets/`，再运行程序或自行打包：

```
assets/
  app.ico                                   # 窗口图标
  Keil/MDK524a.EXE                          # Keil MDK 官方安装包
  Keil/c51v960a.exe                         # C51 编译器
  CH340/SETUP.EXE                           # CH340 驱动
  CH340/PL23XX_v200.exe                     # PL2303 驱动
  CH340/安装失败解决办法/说明.txt + 各系统 .sys
  Tools/                                    # 烧录与辅助工具（支持子目录）
  Documents/                                # PDF / DOC / TXT 资料
  Packs/                                    # 下载的 STM32 .pack（可留空）
```

程序只调用官方安装程序，不改注册表、不写系统服务，所有需要提权的操作都会弹 UAC 让你确认。
开发时 `release/assets` 是指向项目 `assets/` 的目录联接（junction），改资源不用重新编译。

## 界面

墨黑 + 电光青柠（`#10141B` / `#C6F24E`）。标题栏 46px、侧栏 236px、状态栏 26px，
页面内左右两栏是 `minmax(0,1fr) + 336px`，右栏放进度、体检、说明这类辅助信息。
页面左右留白统一 28px，卡片之间 16px，卡片内标题上下 12px、正文上 6~10 下 16，
所有取值都在 `theme.py` 的 `PAD_L / PAD_R / GAP / CARD_GAP` 与各控件的 `H` 常量里。

字体是**楷体**（`KaiTi` / 华文楷体同族），`UI_FAMILIES` 按
`楷体 → KaiTi → 华文楷体 → STKaiti → 华文细黑 → 黑体 → 雅黑` 顺序回落。
楷体只有 Regular / Bold 两档，`_qt_weight()` 把中间值吸附到这两档，
正文与标题都用 Bold（楷体常规笔画太细，小字号下发虚），只有故意压弱的元信息用 `W_DIM = 400`。
字号五档 13 / 14 / 15 / 18 / 31，层级靠「字号 + 颜色」拉开而不是靠字重。
数字与路径用 `Cascadia Mono`（等宽，版本号、大小、时间能对齐成列）。

矢量图标全部由 `icon_data.py` 用 Python 几何生成（贝塞尔拟合圆弧，不再是手写 SVG 路径），
28 个图标统一 24×24 画布、主体占 2.6~21.4、线宽按图标边长的 11% 自动算
（`icons.stroke_for()`，14px 时约 1.54），所以放大缩小都不会糊。
`icons.py` 仍支持从 `data/icons.svg` 覆盖读取，`icon_svg_markup()` 可把同一份几何导回 SVG。

**每个按钮都有一句反馈**：动作完成时右下角浮一条提示（`widgets.Toast`），
同时写进运行日志。打不开路径、找不到安装包、没有可用的 UV4 这类失败也会明说原因，
不会出现「点了没反应」。按钮被禁用时鼠标悬停会给出为什么（例如资源目录缺 `SETUP.EXE`）。

首屏完整性：1280×800 下七页的版式审计为 0 处溢出 / 0 处文字截断 / 0 处兄弟重叠
（长列表内部的按钮随列表滚动）。

## 七个页面

| 页面 | 做什么 |
|---|---|
| 概览 | 深色 Hero（环境健康分 0–100）+ 四行组件状态 + 资源清单（含 Packs 目录）+ 五项环境体检 + 最近活动 |
| 安装 Keil | 包信息、横向五步进度、安装目录与选项（DFP 勾选与器件包页联动）、安装结果三项校验 |
| STM32 器件包 | 16 个官方 DFP 系列，从 `keil.arm.com` 检索/跳转，下载到 `assets/Packs` 后交给 Pack Installer 安装 |
| 驱动与修复 | 统计条、CH340 驱动卡、串口设备表、按系统版本给 `.sys` 修复文件、说明.txt |
| 运行日志 | 整屏深色终端、按级别/关键字筛选、复制、导出 `.txt`、右侧会话统计 |
| 工具与资料 | 运行 `assets/Tools` 下 7 个工具（含 Mcuisp 子目录），打开 `assets/Documents` 下 6 份文档，记录退出码与耗时 |
| 设置 | 双栏卡片：资源与路径 / 安装行为 / 日志 / 常规 / 外观与字体 / 关于，六分区即时保存 |

器件包数据来源：`https://www.keil.arm.com/devices/`（器件检索）与
`https://www.keil.arm.com/packs/`（DFP 详情），下载地址固化在 `src/packs.py`，
每一族都保留「下载」「打开网页」两条路；`config.json` 的 `pack_keys`
决定安装 Keil 页默认勾选哪些系列。

## 源码结构

```
src/
  app.py        入口：QApplication、全局样式、注册七页、首次环境检测
  shell.py      主窗口外壳：46px 标题栏 / 236px 侧栏 / 内容区 / 26px 状态栏 / 全局轻提示
  theme.py      设计变量与 QSS（颜色、字号、字重、间距、圆角都从这里取）
  widgets.py    基础控件：Card / Section / CardBox / Tag / Btn / Switch / Chip / Cbx /
                GlyphTile / Hero / Steps / VersionCard / StatRow / SetRow / CompRow /
                CheckLine / ActLine / TermHead / NavItem / TableRow / VScroll /
                ElideLabel / Toast
  parts.py      页面级零件：CheckRow / PathRow / Timeline / Seg / SearchBox / LogRow
  icon_data.py  28 个图标的几何（圆弧/圆角矩形/折线），用 Python 生成 path
  icons.py      把 icon_data 的 path 喂给 QPainterPath 绘制；可选从 icons.svg 覆盖
  packs.py      16 个 STM32 DFP 系列表：官方下载地址、大小、内核、检索/详情链接
  core.py       业务逻辑：注册表、提权、串口枚举、UV4 索引、Tools/Documents/Packs
                扫描、配置与日志路径
  state.py      Store：配置、环境快照、日志流、notified 信号，七页共享
  workers.py    后台线程：提权安装、扫盘索引、器件包下载（不阻塞界面）
  pages/        base + 七个页面；base.Page 提供 notify / open_path / run_plain /
                run_shell / copy_text
```

界面与逻辑分开：`core.py` 不 import Qt，可以单独在命令行里跑；页面只负责呈现与交互。
所有会碰外部世界（开目录、起进程、读写文件）的动作都走 `Page` 的那四个包装方法，
反馈（右下角提示 + 运行日志）就不会漏。

## 开发

```powershell
# 依赖（本项目把 PySide6 装在 .pylibs，不污染系统 Python）
python -m pip install PySide6 --target .pylibs
$env:PYTHONPATH = "$PWD\.pylibs"
python src/app.py
```

打包与发布：

```powershell
python tools/release.py --build     # PyInstaller + 复制到 release/
```

## 自检脚本

这些脚本在没有肉眼看图的情况下用来验证版式与交互，都在 `tools/`：

| 脚本 | 用途 |
|---|---|
| `shots.py [dir] [1280x800]` | 七页批量渲染到目录（换尺寸就多跑一次） |
| `shot.py <page> <out.png> [size]` | 单页渲染 |
| `audit.py [size]` | 四类检查：内容溢出视口、子件越界、文字截断、兄弟件重叠 |
| `textfit.py` | 逐个 QLabel / QPushButton 量文字宽度，看有没有被压扁 |
| `foldcheck.py` | 用 `visibleRegion()` 找 1280×800 首屏被裁掉、需要滚动的按钮 |
| `heights.py` / `wheeltest.py` | 每页内容高度、滚轮是否有效 |
| `pixdiff.py A.png B.png` | 任意两张图分 16×10 格比对，报差异格与两端颜色 |
| `inkcmp.py` | 整页暗像素总量对比，判断字体粗细是否与设计稿一致 |
| `smoke.py` | 逐页点击所有安全按钮（跳过会真装东西的），报异常 |
| `btnverify.py` | stub 掉对话框与外部调用，按按钮文本逐个点，验证每种动作都有可见反馈 |
| `probe.py` | 功能探针：状态栏、资源包、分区可见性、日志筛选、驱动档位、按钮可用性 |
| `hovercheck.py` | 六种按钮 kind 的 hover 态是否真的重绘出差异 |
| `widgtest.py` | 合成鼠标事件点 Seg / Switch / Steps |
| `navtest.py` | 侧栏七项、标题栏最小化/最大化、全局搜索 |
| `toastcheck.py` | 轻提示区域内深色像素统计，确认它真的画出来了 |
| `check_wide.py [size]` | 打印每页视口/内容/两栏宽度，确认随窗口拉伸 |
| `wmin.py` | 逐卡打印最小宽度，定位哪一块把页面撑宽 |
| `geoprobe.py` | 逐按钮算中心点，判断是否落在视口内 |
| `fontcheck.py` | 实际生效的字体族与字重 |
| `icontest.py` | 28 个图标的包围盒、实心率、按 14/16/20 三档渲染成对照图 |
| `release.py` | 复制 exe、建立 assets 联接、复制索引 |

设计稿的基准 PNG 在 `.dsh-vision-toolkit/artifacts/design-*-1280.png`，
用 `pixdiff.py` 和 `.shots/*.png` 比；**以 HTML 渲染出来的 PNG 为准**，
`handoff/shots/*.jpg` 是历史截图，与当前渲染不一致。

## 已知边界

- 只按官方安装程序的返回值判断成败，进度条是按步骤估的，不是安装程序的真实进度。
- 串口枚举读注册表（`HARDWARE\DEVICEMAP\SERIALCOMM` 与 `Enum\USB\VID_1A86*`），
  不轮询设备插拔，插拔后需要点一次「重新扫描」。
- 修复方案只把 `.sys` 复制到位、给出说明，不自动替换系统文件——那一步留给用户手动做。
- 设计稿在 `优化界面、按钮、字体粗细等细节问题-24584a5a/`（HTML + CSS + tokens），
  改界面先改那边的 tokens/app.css，再同步 `src/theme.py` 与 `src/widgets.py`。
