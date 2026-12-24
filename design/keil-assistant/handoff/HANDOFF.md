# 交接：keil-assistant → 纯 HTML / CSS（不用框架）

> 给写代码的模型看：照这份把设计稿做成真页面。设计稿就是源码——每屏一个 HTML，样式在 tokens.css 等样式表里；元素上的行内 `style="…"` 多半是用户在工作台里手调的，值以它为准（做成组件时并进组件的样式）。先读源文件（现在的，别照你之前写过的内容），截图只用来对照，别凭截图猜数值。

## 做什么

- 设计目录：`D:\YANG\Desktop\APK\KeilInstall\design\keil-assistant`（6 屏，desktop 1280×800）
- 响应式设备（CSS px）：1280x800、1440x900。同一屏适配所选设备，逐个检查滚动、换行和导航。
- 做到：`D:\YANG\Desktop\APK\KeilInstall\handoff-code`
- 框架：纯 HTML / CSS（不用框架）
- 生成时间：2026-12-04 18:09（UTC+8）

## 桌面软件要点

- 这是桌面软件的设计（窗口内容 1280×800）。要做成真软件：Electron 或 Tauri 套网页，框架选的「纯 HTML / CSS（不用框架）」写界面；用户要原生（SwiftUI / WinUI）就先问清。
- 窗口按钮是系统画的：Mac 用无边框标题栏（Electron `titleBarStyle: 'hiddenInset'`，Tauri `titleBarStyle: 'Overlay'`），红绿灯盖在左上角，设计稿左上空出的 80×52 照留；顶栏可拖动的地方加 `-webkit-app-region: drag`，按钮、输入框加 `no-drag`。Windows 用自定义标题栏时右上角 138×32 留给系统按钮（Electron `titleBarOverlay`）。
- 整个窗口不滚，侧栏、列表、详情各自滚（`overflow: auto`）；最小窗口尺寸照设计里最小的那种（多尺寸里的 1024×680）设。

## 屏幕和路由

| 屏 | 设计文件 | 建议路由 | 截图（handoff/shots/） | 跳到 |
| --- | --- | --- | --- | --- |
| 概览 · Keil 装机助手 | home.html | `/` | home-1.jpg | keil、driver、log、tools、settings |
| 安装 Keil · Keil 装机助手 | keil.html | `/keil` | keil-1.jpg、keil-2.jpg | home、driver、log、tools、settings |
| 驱动与修复 · Keil 装机助手 | driver.html | `/driver` | driver-1.jpg、driver-2.jpg | home、keil、log、tools、settings |
| 运行日志 · Keil 装机助手 | log.html | `/log` | log-1.jpg | home、keil、driver、tools、settings |
| 设置 · Keil 装机助手 | settings.html | `/settings` | settings-1.jpg、settings-2.jpg | home、keil、driver、log、tools |
| 其他工具 · Keil 装机助手 | tools.html | `/tools` | tools-1.jpg | home、keil、driver、log、settings |

## 设计变量

`tokens.css` 里 49 个变量（颜色 21 个：`--bg: #f5f7fb`、`--surface: #ffffff`、`--surface-2: #fafbfd`、`--surface-3: #eef2f8`、`--text: #0f172a`、`--muted: #52627a`、`--faint: #64748b`、`--line: #e2e8f0`、`--line-2: #cfd9e6`、`--primary: #2457f5` …）。

- 把 tokens.css 原样放进项目的全局样式（如 `src/styles/tokens.css`）并在入口引入；组件样式里一律用 `var(--…)`，别写死色值、字号。
- 别的样式表：`app.css`（公共样式，拆进对应组件或全局样式）

## 几屏共用的部分（做成组件）

- `.app-shell`：6 屏都有（home、keil、driver、log、settings、tools）→ `AppShell` 组件
- `.body`：6 屏都有（home、keil、driver、log、settings、tools）→ `Body` 组件
- `.brand`：6 屏都有（home、keil、driver、log、settings、tools）→ `Brand` 组件
- `.btn`：6 屏都有（home、keil、driver、log、settings、tools）→ `Btn` 组件
- `.main`：6 屏都有（home、keil、driver、log、settings、tools）→ `Main` 组件
- `.nv`：6 屏都有（home、keil、driver、log、settings、tools）→ `Nv` 组件
- `.ph`：6 屏都有（home、keil、driver、log、settings、tools）→ `Ph` 组件
- `.sb`：6 屏都有（home、keil、driver、log、settings、tools）→ `Sb` 组件
- `.stb`：6 屏都有（home、keil、driver、log、settings、tools）→ `Stb` 组件
- `.tb`：6 屏都有（home、keil、driver、log、settings、tools）→ `Tb` 组件
- `.card`：5 屏都有（home、keil、driver、log、tools）→ `Card` 组件
- `.col`：4 屏都有（home、keil、driver、tools）→ `Col` 组件
- `.pg`：4 屏都有（home、keil、driver、tools）→ `Pg` 组件
- `.rail`：4 屏都有（home、keil、driver、tools）→ `Rail` 组件
- `icons.svg`：24 个图标（<symbol id>）→ 一个 `Icon` 组件按 id 取，或拆成单个 SVG 组件

## 组件

- 每个组件实现为一个代码文件，多个路由引用同一个组件文件，别每屏复制。

### AppShell

- 设计文件 `components/app-shell.html` → 组件文件 `components/AppShell.js`
- 参数 `active`（选填，默认 `"home"`）
- 插槽 一个默认插槽
- `data-status` `driver`、`home`、`keil`、`log`、`settings`、`tools`
- `data-variant` 无
- 用在 `home.html`、`keil.html`、`driver.html`、`log.html`、`settings.html`、`tools.html`
- 读取 mock 字段 无

## 交互和状态

- 设计稿里没有脚本和表单，纯展示。
- home.html 有 3 个状态：`default`（未安装）·默认；`installing`（安装中），样式 4 处；`done`（已就绪），样式 4 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'installing' | 'done'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- keil.html 有 3 个状态：`default`（待安装）·默认，样式 2 处；`installing`（安装中），样式 4 处；`done`（已完成），样式 4 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'installing' | 'done'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- driver.html 有 3 个状态：`default`（未安装）·默认；`installed`（已安装），样式 2 处；`fix`（使用修复方案），样式 2 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'installed' | 'fix'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- log.html 有 3 个状态：`default`（全部）·默认；`error`（只看错误），样式 2 处；`copy`（复制提示），样式 2 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'error' | 'copy'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- settings.html 有 2 个状态：`default`（常规）·默认；`saved`（已保存），样式 1 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'saved'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- tools.html 有 3 个状态：`default`（工具列表）·默认，样式 2 处；`running`（已启动），样式 2 处；`empty`（目录为空），样式 2 处。是同一个页面的几种样子：做成一个组件 + 状态（如 `status: 'default' | 'running' | 'empty'`），按 `[data-state="…"]` 那几条样式显示 / 隐藏，别拆成几个页面。
- 悬停 / 聚焦 / 按下的样式 39 处：照搬，别丢。

## 图片和字体

- 没有单独的图片、字体文件（图形都写在 HTML / SVG 里）。

## 做法和验收

1. 搭骨架：整理成一个静态站点目录（每屏一个页面，公共样式一份）；把 tokens.css（和公共样式表）搬进去。
2. 一屏一个页面，路由照上面的表；先抽几屏共用的组件，再拼页面。
3. 结构、文案、数字、图标照设计稿的 HTML 搬；class 名可以改成项目的习惯，样式值（间距、字号、颜色、圆角、阴影）一律用设计变量。
4. 每做完一屏：把开发服务器跑起来，调 `compare_design`（screen 填设计文件名，url 填这一屏在开发服务器上的地址），照差异图把不一样的地方改掉，直到差异在 3% 以内，或者剩下的差别说得出理由（比如真实数据、系统字体）。
5. 全部做完：每屏再对一遍；告诉用户做了哪些页面、怎么跑起来（命令和地址）、还有哪里和设计稿不一样。

别做：改设计（配色、文案、布局）、加设计稿里没有的功能、引入新的 UI 组件库（项目已经在用的除外）。
