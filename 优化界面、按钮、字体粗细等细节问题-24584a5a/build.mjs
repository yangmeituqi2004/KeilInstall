import fs from "node:fs";
import path from "node:path";

const dir = process.cwd();
const sprite = fs
  .readFileSync(path.join(dir, "icons.svg"), "utf8")
  .replace('<svg xmlns="http://www.w3.org/2000/svg" style="display:none">', "")
  .replace(/<\/svg>\s*$/, "");

const icon = (n, cls = "") =>
  `<svg class="icon ${cls}" aria-hidden="true"><use href="#i-${n}"/></svg>`;

/* ---------------- 外壳 ---------------- */

const nav = [
  {
    group: "工作台",
    items: [
      { key: "overview", label: "概览", href: "index.html", icon: "grid" },
      { key: "packages", label: "组件包", href: "packages.html", icon: "package", badge: "6" },
      { key: "drivers", label: "驱动", href: "drivers.html", icon: "usb", badge: "1" },
    ],
  },
  {
    group: "维护",
    items: [
      { key: "log", label: "运行日志", href: "log.html", icon: "terminal" },
      { key: "settings", label: "设置", href: "settings.html", icon: "sliders" },
    ],
  },
];

const sidebar = (active) => `
<aside class="sidebar">
  ${nav
    .map(
      (g) => `
  <div class="nav-group">
    <div class="nav-label">${g.group}</div>
    ${g.items
      .map(
        (it) => `
    <a class="nav-item${it.key === active ? " is-active" : ""}" href="${it.href}">
      ${icon(it.icon)}<span>${it.label}</span>
      ${it.badge ? `<span class="nav-badge">${it.badge}</span>` : ""}
    </a>`
      )
      .join("")}
  </div>`
    )
    .join("")}

  <div class="nav-group">
    <div class="nav-label">最近工程<span>${icon("chevron-down", "icon-14")}</span></div>
    <a class="proj" href="packages.html"><i style="background:#C6F24E"></i><span>STM32F407_Gateway</span><small>1.2M</small></a>
    <a class="proj" href="packages.html"><i style="background:#7FC7F0"></i><span>智能小车_主控</span><small>864K</small></a>
    <a class="proj" href="packages.html"><i style="background:#FF8A72"></i><span>ADC_Sample</span><small>212K</small></a>
    <a class="proj" href="packages.html"><i style="background:#B9A6FF"></i><span>Bootloader_Lite</span><small>96K</small></a>
  </div>

  <div class="health-card">
    <div class="health-top">
      <div class="health-ring" role="img" aria-label="环境健康度 96 分">
        <svg viewBox="0 0 40 40"><circle class="track" cx="20" cy="20" r="17"/><circle class="val" cx="20" cy="20" r="17"/></svg>
        <b>96</b>
      </div>
      <div class="health-txt">
        <strong>环境健康</strong>
        <span>4 项通过 · 2 项可选</span>
      </div>
    </div>
    <a class="health-link" href="settings.html">查看体检报告${icon("arrow-right")}</a>
  </div>

  <a class="acct" href="settings.html">
    <span class="acct-av">YG</span>
    <span class="acct-txt"><b>本机 · DESKTOP-8C2</b><span>Windows 11 · 24H2</span></span>
    ${icon("chevron-right", "icon-14")}
  </a>
</aside>`;

const topbar = `
<header class="topbar">
  <div class="brand">
    <span class="brand-mark">${icon("cube")}</span>
    <span class="brand-name">Keil 工具箱</span>
    <span class="brand-ver">v2.4</span>
  </div>
  <div class="topbar-mid">
    <button class="gsearch" type="button">
      ${icon("search")}
      <span>搜索资源包、驱动、日志…</span>
      <kbd class="kbd">Ctrl K</kbd>
    </button>
  </div>
  <div class="topbar-right">
    <div class="netstat">
      <i class="dot-live"></i>镜像 <b>清华源</b> · <span class="mono">12.6 MB/s</span>
    </div>
  </div>
</header>`;

const statusbar = `
<footer class="statusbar">
  <span class="sb-item"><i class="dot-live" style="width:5px;height:5px;box-shadow:none"></i>后台就绪</span>
  <span class="sb-sep"></span>
  <span class="sb-item">资源包 <b class="mono">778 MB</b></span>
  <span class="sb-sep"></span>
  <span class="sb-item">磁盘余量 <b class="mono">84.2 GB</b></span>
  <span class="sb-sep"></span>
  <span class="sb-item">Keil MDK <b class="mono">5.38a</b></span>
  <span class="sb-sep"></span>
  <span class="sb-item">许可 <b class="mono">96 天</b></span>
  <span class="sb-item ml-auto">${icon("shield", "icon-14")} 本地运行 · 不上传工程文件</span>
</footer>`;

const baseScript = `
(function () {
  // 开关：点哪里都算，轨道和圆点一起动
  document.addEventListener('click', (e) => {
    const sw = e.target.closest('.switch');
    if (sw) {
      const on = sw.getAttribute('aria-checked') === 'true';
      sw.setAttribute('aria-checked', on ? 'false' : 'true');
      return;
    }
    // 单选项（驱动镜像）
    const card = e.target.closest('.version-card');
    if (card && card.parentElement) {
      [...card.parentElement.children].forEach((c) => c.classList.toggle('is-on', c === card));
      return;
    }
    // 强调色
    const accent = e.target.closest('.accent');
    if (accent && accent.parentElement) {
      [...accent.parentElement.children].forEach((a) => a.classList.toggle('is-on', a === accent));
      return;
    }
    // 表格行选中
    const tr = e.target.closest('.table tbody tr');
    if (tr) tr.classList.toggle('is-sel');
  });

  // 键盘可用的开关
  document.querySelectorAll('.switch').forEach((sw) => {
    sw.addEventListener('keydown', (e) => {
      if (e.key === ' ' || e.key === 'Enter') {
        e.preventDefault();
        sw.click();
      }
    });
  });
})();
`;const page = ({ file, title, active, body, css = "", script = "" }) => `
<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="dsh-design" content="desktop windows">
<meta name="dsh-capsule" content="white">
<title>${title} · Keil 工具箱</title>
<link rel="stylesheet" href="tokens.css">
<link rel="stylesheet" href="app.css">
<style>${css}</style>
</head>
<body>
<div class="sprite">${sprite}</div>
<div class="app">
  ${topbar}
  ${sidebar(active)}
  <main class="workspace">
    ${body}
  </main>
  ${statusbar}
</div>
<script>${baseScript}${script}</script>
</body>
</html>`;

/* ---------------- 概览 ---------------- */

const overview = `
<header class="page-head">
  <div>
    <div class="crumb"><span>工作台</span>${icon("chevron-right")}<b>概览</b></div>
    <h1 class="page-title">概览<span class="pill pill-ok pill-dot">环境就绪</span></h1>
    <p class="page-sub">Keil MDK 5.38a 的编译链、资源包与调试驱动均已核对完成。</p>
  </div>
  <div class="page-actions">
    <button class="btn btn-ghost" type="button">${icon("refresh")}重新检查</button>
    <button class="btn btn-primary" type="button">${icon("download")}开始安装</button>
  </div>
</header>

<div class="page-body">
  <div class="stack">
    <section class="hero">
      <div class="hero-main">
        <span class="hero-tag"><i class="dot-live"></i>检查完成 · 2 分钟前</span>
        <h2>Keil MDK 5.38a <span class="hero-ver">ARMCC 5.06u7</span></h2>
        <p class="hero-sub">6 个资源包装载在 <span class="mono">C:\\Keil_v5\\ARM\\PACK</span>，STM32F4 与 CMSIS 依赖完整。</p>
      </div>
      <div class="hero-cta">
        <button class="btn btn-primary btn-sm" type="button">${icon("play")}打开 uVision</button>
        <a class="btn btn-onDark btn-sm" href="log.html">${icon("terminal")}运行日志</a>
      </div>
      <div class="hero-score">
        <div class="score-num">96<small>/ 100</small></div>
        <div class="score-label">环境健康分</div>
        <div class="score-track"><i></i></div>
      </div>
    </section>

    <div class="grid-main">
      <div class="stack">
        <section class="panel">
          <div class="panel-head">
            <div>
              <div class="panel-title">组件状态</div>
              <div class="panel-sub">逐个核对安装路径与版本号</div>
            </div>
            <a class="btn btn-ghost btn-sm" href="packages.html">全部${icon("chevron-right", "icon-14")}</a>
          </div>
          <div class="panel-body" style="padding-top:2px">
            <div class="comp">
              <span class="comp-ico is-lime">${icon("cube")}</span>
              <div class="comp-main">
                <div class="comp-name">Keil MDK <span class="pill pill-neutral">µVision 5</span></div>
                <div class="comp-meta">v5.38a · <span class="mono">C:\\Keil_v5</span></div>
              </div>
              <div class="comp-status"><span class="pill pill-ok pill-dot">已安装</span></div>
            </div>
            <div class="comp">
              <span class="comp-ico">${icon("chip")}</span>
              <div class="comp-main">
                <div class="comp-name">ARM 编译器</div>
                <div class="comp-meta">ARMCC <span class="mono">5.06u7</span> · ARMCLANG <span class="mono">6.19</span></div>
              </div>
              <div class="comp-status"><span class="pill pill-ok pill-dot">已注册</span></div>
            </div>
            <div class="comp">
              <span class="comp-ico">${icon("package")}</span>
              <div class="comp-main">
                <div class="comp-name">设备资源包</div>
                <div class="comp-meta">6 个已装载 · <span class="mono">778 MB</span></div>
              </div>
              <div class="comp-status"><span class="pill pill-warn pill-dot">2 个可更新</span></div>
            </div>
            <div class="comp">
              <span class="comp-ico is-coral">${icon("usb")}</span>
              <div class="comp-main">
                <div class="comp-name">调试驱动</div>
                <div class="comp-meta">ULINK · J-Link <span class="mono">V7.94</span> · ST-Link</div>
              </div>
              <div class="comp-status"><span class="pill pill-coral pill-dot">1 项待装</span></div>
            </div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-head" style="padding-bottom:10px">
            <div class="panel-title">下载队列</div>
            <div class="row-flat" style="gap:6px">
              <span class="pill pill-neutral">1 进行中 · 2 排队</span>
              <button class="btn btn-icon" type="button" aria-label="暂停全部">${icon("pause", "icon-14")}</button>
            </div>
          </div>
          <table class="table">
            <thead>
              <tr><th style="width:38%">资源包</th><th>版本</th><th class="num">大小</th><th style="width:32%">进度</th></tr>
            </thead>
            <tbody>
              <tr>
                <td><div class="pack-name">ARM.CMSIS<span class="mono">.pack</span></div></td>
                <td class="mono">5.9.0</td>
                <td class="num">24.1 MB</td>
                <td>
                  <div class="row-flat" style="gap:8px">
                    <div class="bar is-live" style="flex:1"><i style="width:68%"></i></div>
                    <span class="mono" style="color:var(--text-2);width:34px;text-align:right">68%</span>
                  </div>
                </td>
              </tr>
              <tr>
                <td><div class="pack-name">Keil.STM32F4xx_DFP<span class="mono">.pack</span></div></td>
                <td class="mono">2.17.0</td>
                <td class="num">48.6 MB</td>
                <td><span class="pill pill-neutral">排队中</span></td>
              </tr>
              <tr>
                <td><div class="pack-name">ARM.CMSIS-Driver<span class="mono">.pack</span></div></td>
                <td class="mono">2.8.0</td>
                <td class="num">12.4 MB</td>
                <td><span class="pill pill-neutral">排队中</span></td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>

      <div class="stack">
        <section class="panel">
          <div class="panel-head">
            <div>
              <div class="panel-title">环境体检</div>
              <div class="panel-sub">5 项检查 · 4 通过</div>
            </div>
            <span class="pill pill-lime">96 分</span>
          </div>
          <div class="panel-body" style="padding-top:4px">
            <div class="check-row"><span class="check-ico ok">${icon("check")}</span><span class="check-name">安装路径无空格</span><span class="check-val">C:\\Keil_v5</span></div>
            <div class="check-row"><span class="check-ico ok">${icon("check")}</span><span class="check-name">编译器已注册</span><span class="check-val">2 个</span></div>
            <div class="check-row"><span class="check-ico ok">${icon("check")}</span><span class="check-name">资源包依赖完整</span><span class="check-val">6 / 6</span></div>
            <div class="check-row"><span class="check-ico ok">${icon("check")}</span><span class="check-name">调试驱动签名有效</span><span class="check-val">WHQL</span></div>
            <div class="check-row"><span class="check-ico warn">${icon("alert")}</span><span class="check-name">许可剩余 96 天</span><span class="check-val">2026-03-10</span></div>
          </div>
        </section>

        <section class="panel">
          <div class="panel-head">
            <div class="panel-title">最近活动</div>
            <a class="btn btn-ghost btn-sm" href="log.html">日志${icon("chevron-right", "icon-14")}</a>
          </div>
          <div class="panel-body" style="padding-top:0">
            <div class="act"><span class="act-time">14:22</span><div class="act-body">更新资源包 <b>STM32F1</b> → <span class="mono">2.0.1</span></div></div>
            <div class="act"><span class="act-time">14:05</span><div class="act-body">安装编译器 <b>ARMCC 5.06u7</b> 完成</div></div>
            <div class="act"><span class="act-time">13:58</span><div class="act-body">识别到 <b>ST-Link V3</b> · 固件 <span class="mono">3.9.6</span></div></div>
            <div class="act"><span class="act-time">13:40</span><div class="act-body">环境检查通过 · 耗时 <span class="mono">1.8s</span></div></div>
          </div>
        </section>
      </div>
    </div>
  </div>
</div>`;

/* ---------------- 组件包 ---------------- */

const pkgRow = (sel, name, tag, vendor, dot, ver, size, date, status, cls = "") => `
<tr class="${cls}">
  <td style="width:44px"><span class="row-cbx" role="checkbox" aria-checked="${sel ? "true" : "false"}" tabindex="0">${icon("check")}</span></td>
  <td>
    <div class="pack-name">${name}${tag ? `<span class="mono">${tag}</span>` : ""}</div>
    <div class="comp-meta" style="margin-top:2px">${date}</div>
  </td>
  <td><span class="vendor"><i style="background:${dot}"></i>${vendor}</span></td>
  <td class="mono">${ver}</td>
  <td class="num">${size}</td>
  <td>${status}</td>
  <td style="width:38px;text-align:right"><button class="btn btn-icon" type="button" aria-label="更多">${icon("sliders", "icon-14")}</button></td>
</tr>`;

const packages = `
<header class="page-head">
  <div>
    <div class="crumb"><span>工作台</span>${icon("chevron-right")}<b>组件包</b></div>
    <h1 class="page-title">组件包<span class="pill pill-neutral">6 个已装载</span></h1>
    <p class="page-sub">从镜像站拉取 CMSIS 与厂商 DFP，支持断点续传与校验。</p>
  </div>
  <div class="page-actions">
    <button class="btn btn-secondary" type="button">${icon("folder")}打开目录</button>
    <button class="btn btn-primary" type="button">${icon("download")}安装所选</button>
  </div>
</header>

<div class="page-body is-flush">
  <div class="toolbar">
    <label class="searchbox">${icon("search")}<input type="search" value="" placeholder="筛选包名 / 厂商 / 版本" aria-label="筛选资源包"></label>
    <div class="seg" role="tablist">
      <button class="is-on" role="tab" type="button">全部</button>
      <button role="tab" type="button">已装载</button>
      <button role="tab" type="button">可更新</button>
    </div>
    <span style="flex:1"></span>
    <button class="chip is-on" type="button">STM32 <span class="chip-count">4</span></button>
    <button class="chip" type="button">CMSIS <span class="chip-count">2</span></button>
    <button class="chip" type="button">NXP <span class="chip-count">1</span></button>
  </div>

  <div class="tbl-wrap">
    <table class="table">
      <thead>
        <tr>
          <th style="width:44px"><span class="row-cbx" role="checkbox" aria-checked="false">${icon("check")}</span></th>
          <th>资源包</th>
          <th style="width:150px">厂商</th>
          <th style="width:96px">版本</th>
          <th style="width:92px;text-align:right">大小</th>
          <th style="width:132px">状态</th>
          <th style="width:38px"></th>
        </tr>
      </thead>
      <tbody>
        ${pkgRow(true, "Keil.STM32F4xx_DFP", ".pack", "STMicroelectronics", "#7FC7F0", "2.17.0", "48.6 MB", "2026-02-18 发布", '<span class="pill pill-ok pill-dot">已装载</span>', "is-sel")}
        ${pkgRow(true, "Keil.STM32F1xx_DFP", ".pack", "STMicroelectronics", "#7FC7F0", "2.0.1", "31.2 MB", "2026-01-04 发布", '<span class="pill pill-warn pill-dot">可更新 1.0.9 →</span>', "is-sel")}
        ${pkgRow(false, "ARM.CMSIS", ".pack", "Arm Limited", "#C6F24E", "5.9.0", "24.1 MB", "2025-11-22 发布", '<span class="pill pill-lime pill-dot">下载中 68%</span>')}
        ${pkgRow(false, "ARM.CMSIS-Driver", ".pack", "Arm Limited", "#C6F24E", "2.8.0", "12.4 MB", "2025-10-30 发布", '<span class="pill pill-neutral">可安装</span>')}
        ${pkgRow(false, "Keil.STM32H7xx_DFP", ".pack", "STMicroelectronics", "#7FC7F0", "3.1.1", "62.8 MB", "2025-12-09 发布", '<span class="pill pill-ok pill-dot">已装载</span>')}
        ${pkgRow(false, "NXP.LPC55xx_DFP", ".pack", "NXP", "#B9A6FF", "1.4.0", "18.7 MB", "2025-08-16 发布", '<span class="pill pill-neutral">可安装</span>')}
        ${pkgRow(false, "Keil.MDK-Middleware", ".pack", "Keil", "#FF8A72", "7.17.0", "9.4 MB", "2025-07-02 发布", '<span class="pill pill-ok pill-dot">已装载</span>')}
        ${pkgRow(false, "ARM.CMSIS-FreeRTOS", ".pack", "Arm Limited", "#C6F24E", "10.5.1", "6.2 MB", "2025-06-11 发布", '<span class="pill pill-ok pill-dot">已装载</span>')}
      </tbody>
    </table>
  </div>

  <div class="selbar">
    <span class="selcount">已选 <b>2</b> 个 · 共 <b>79.8 MB</b></span>
    <span class="sb-sep" style="width:1px;height:14px;background:var(--line-strong)"></span>
    <button class="btn btn-ghost btn-sm" type="button">${icon("check-circle", "icon-14")}全选可更新</button>
    <span style="flex:1"></span>
    <button class="btn btn-danger btn-sm" type="button">${icon("trash", "icon-14")}移除所选</button>
    <button class="btn btn-secondary btn-sm" type="button">${icon("refresh", "icon-14")}校验完整性</button>
  </div>
</div>`;

/* ---------------- 驱动 ---------------- */

const drvCard = (name, sub, glyph, meta1, meta2, status, action) => `
<article class="drv">
  <div class="drv-head">
    <span class="drv-glyph">${icon(glyph)}</span>
    <div style="min-width:0;flex:1">
      <div class="row-flat" style="gap:8px;flex-wrap:wrap">
        <span class="drv-title">${name}</span>
        ${status}
      </div>
      <p class="drv-sub">${sub}</p>
    </div>
  </div>
  <div class="drv-meta">
    <span>${meta1}</span><span class="dot-sep" aria-hidden="true"></span><span class="mono">${meta2}</span>
  </div>
  <div class="drv-actions">
    ${action}
    <button class="btn btn-ghost btn-sm" type="button">详情</button>
  </div>
</article>`;

const drivers = `
<header class="page-head">
  <div>
    <div class="crumb"><span>工作台</span>${icon("chevron-right")}<b>驱动</b></div>
    <h1 class="page-title">调试驱动<span class="pill pill-coral pill-dot">1 项待装</span></h1>
    <p class="page-sub">驱动由 Windows 设备管理器统一托管，安装前会校验 WHQL 签名。</p>
  </div>
  <div class="page-actions">
    <button class="btn btn-ghost" type="button">${icon("refresh")}重新检测</button>
    <button class="btn btn-primary" type="button">${icon("usb")}安装缺失驱动</button>
  </div>
</header>

<div class="page-body">
  <div class="stack">
    <section class="panel" style="padding:14px 18px">
      <div class="row-flat" style="gap:20px">
        <span class="stat">
          <b>3</b><span>已就绪</span>
        </span>
        <span class="stat-sep"></span>
        <span class="stat">
          <b>1</b><span>待安装</span>
        </span>
        <span class="stat-sep"></span>
        <span class="stat">
          <b>2</b><span>可升级</span>
        </span>
        <span class="stat-sep"></span>
        <span class="stat">
          <b>WHQL</b><span>签名校验策略</span>
        </span>
        <span style="flex:1"></span>
        <div class="row-flat" style="gap:8px">
          <span class="pill pill-neutral">上次检测 13:58</span>
          <button class="btn btn-secondary btn-sm" type="button">${icon("shield", "icon-14")}查看签名证书</button>
        </div>
      </div>
    </section>

    <div class="grid-3">
      ${drvCard(
        "SEGGER J-Link",
        "V7.94 · 支持 Cortex-M / RISC-V，可与 Ozone 联动调试。",
        "chip",
        "已签名",
        "2025-12-18",
        '<span class="pill pill-ok pill-dot">已就绪</span>',
        '<button class="btn btn-secondary btn-sm" type="button">升级到 7.96</button>'
      )}
      ${drvCard(
        "ST-Link V3",
        "固件 3.9.6 · 已识别到 STM32F407 目标板，SWD 速率 4 MHz。",
        "usb",
        "已签名",
        "2026-01-09",
        '<span class="pill pill-warn pill-dot">固件可升级</span>',
        '<button class="btn btn-secondary btn-sm" type="button">升级固件</button>'
      )}
      ${drvCard(
        "ULINK2 / ULINKpro",
        "Keil 官方调试器驱动，安装 MDK 时已随附，无需单独下载。",
        "monitor",
        "已签名",
        "2025-09-30",
        '<span class="pill pill-ok pill-dot">已就绪</span>',
        '<button class="btn btn-ghost btn-sm" type="button" disabled>已是最新</button>'
      )}
      ${drvCard(
        "CMSIS-DAP",
        "通用调试接口，DAPLink 固件需配合 WinUSB 驱动使用。",
        "bolt",
        "未安装",
        "—",
        '<span class="pill pill-coral pill-dot">待安装</span>',
        '<button class="btn btn-primary btn-sm" type="button">安装</button>'
      )}
      ${drvCard(
        "USB 转串口 CH340",
        "用于串口打印与 ISP 下载，波特率上限 2 Mbps。",
        "terminal",
        "已签名",
        "2024-11-02",
        '<span class="pill pill-ok pill-dot">已就绪</span>',
        '<button class="btn btn-secondary btn-sm" type="button">重新安装</button>'
      )}
      ${drvCard(
        "主控 USB 驱动",
        "STMicroelectronics Virtual COM Port，随 DFP 一同装载。",
        "layers",
        "已签名",
        "2025-04-21",
        '<span class="pill pill-ok pill-dot">已就绪</span>',
        '<button class="btn btn-ghost btn-sm" type="button" disabled>已是最新</button>'
      )}
    </div>
  </div>
</div>`;

/* ---------------- 日志 ---------------- */

const logline = (ts, lv, cls, msg) =>
  `<div class="logline"><span class="ts">${ts}</span><span class="lv ${cls}">${lv}</span><span class="msg">${msg}</span></div>`;

const log = `
<header class="page-head">
  <div>
    <div class="crumb"><span>维护</span>${icon("chevron-right")}<b>运行日志</b></div>
    <h1 class="page-title">运行日志<span class="pill pill-lime pill-dot">实时</span></h1>
    <p class="page-sub">下载、校验、写入文件的全过程记录，出问题可直接导出给支持。</p>
  </div>
  <div class="page-actions">
    <button class="btn btn-ghost" type="button">${icon("copy")}复制全部</button>
    <button class="btn btn-secondary" type="button">${icon("download")}导出 .log</button>
  </div>
</header>

<div class="page-body is-flush">
  <div class="toolbar">
    <div class="seg">
      <button class="is-on" type="button">全部</button>
      <button type="button">信息</button>
      <button type="button">警告</button>
      <button type="button">错误</button>
    </div>
    <label class="searchbox" style="width:220px">${icon("search")}<input type="search" placeholder="在日志中查找" aria-label="查找日志"></label>
    <span class="pill pill-neutral">1,284 行</span>
    <span style="flex:1"></span>
    <span class="pill pill-live pill-dot">自动滚动</span>
    <button class="btn btn-icon" type="button" aria-label="清空">${icon("trash", "icon-14")}</button>
  </div>
  <div class="log-split">
    <div class="term" style="border-radius:0;border:0;box-shadow:none">
      <div class="term-bar">
        <i class="term-dot" style="background:#FF5F57"></i><i class="term-dot" style="background:#FEBC2E"></i><i class="term-dot" style="background:#28C840"></i>
        <span class="term-title">keiltool · session 0x3F2A · armcc 5.06u7</span>
        <span style="flex:1"></span>
        <span class="pill pill-dark">12.6 MB/s</span>
      </div>
      <div class="term-body">
        ${logline("14:22:07", "INFO", "i", "resolving pack index from <u>mirrors.tuna.tsinghua.edu.cn/keil</u>")}
        ${logline("14:22:07", "INFO", "i", "index ok — 1,842 packs, 3 candidates matched")}
        ${logline("14:22:08", "OK", "s", "download <em>ARM.CMSIS.5.9.0.pack</em> → 24.1 MB (resume from 0%)")}
        ${logline("14:22:11", "INFO", "i", "chunk 512 KB × 48 · sha256 verified on the fly")}
        ${logline("14:22:19", "OK", "s", "download complete in <em>11.4s</em> — avg 2.11 MB/s")}
        ${logline("14:22:19", "INFO", "i", "unpacking to C:\\Keil_v5\\ARM\\PACK\\ARM\\CMSIS\\5.9.0")}
        ${logline("14:22:24", "WARN", "w", "existing CMSIS 5.8.0 will be kept as rollback point")}
        ${logline("14:22:25", "INFO", "i", "updating pack index … 6 entries touched")}
        ${logline("14:22:26", "OK", "s", "registry rebuilt — <em>6 packs</em> active")}
        ${logline("14:22:26", "INFO", "i", "queued: Keil.STM32F4xx_DFP 2.17.0 (48.6 MB)")}
        ${logline("14:22:27", "INFO", "i", "queued: ARM.CMSIS-Driver 2.8.0 (12.4 MB)")}
        <div class="logline"><span class="ts">14:22:27</span><span class="lv i">INFO</span><span class="msg">ready · waiting for previous task<span class="caret"></span></span></div>
      </div>
    </div>
    <aside class="log-side">
      <div class="panel-head" style="padding:16px 16px 8px"><div class="panel-title">本次会话</div></div>
      <div class="log-stat">
        <div class="stat"><b>1.84 GB</b><span>累计下载</span></div>
        <div class="stat"><b>2.11 MB/s</b><span>平均速度</span></div>
        <div class="stat"><b>11.4 s</b><span>最快任务</span></div>
      </div>
      <div class="divider"></div>
      <div class="kicker">警告与错误</div>
      <div class="stack-sm" style="margin-top:8px">
        <div class="check-row" style="padding:7px 0"><span class="check-ico warn">${icon("alert")}</span><span class="check-name">保留 5.8.0 回滚点</span><span class="check-val">14:22</span></div>
        <div class="check-row" style="padding:7px 0"><span class="check-ico ok">${icon("check")}</span><span class="check-name">无错误</span><span class="check-val">0</span></div>
      </div>
      <div class="divider"></div>
      <div class="kicker">写入位置</div>
      <p class="hint" style="margin-top:8px;word-break:break-all">C:\\Keil_v5\\ARM\\PACK\\ARM\\CMSIS\\5.9.0</p>
      <button class="btn btn-ghost btn-sm" style="margin-top:10px" type="button">${icon("folder", "icon-14")}在资源管理器中打开</button>
    </aside>
  </div>
</div>`;

/* ---------------- 设置 ---------------- */

const settings = `
<header class="page-head">
  <div>
    <div class="crumb"><span>维护</span>${icon("chevron-right")}<b>设置</b></div>
    <h1 class="page-title">设置</h1>
    <p class="page-sub">外观、字号与安装行为的偏好都保存在本机，不随账号同步。</p>
  </div>
  <div class="page-actions">
    <button class="btn btn-ghost" type="button">恢复默认</button>
    <button class="btn btn-primary" type="button">${icon("check")}保存更改</button>
  </div>
</header>

<div class="page-body">
  <div class="grid-main">
    <div class="stack">
      <section class="panel set-card">
        <div class="set-head">
          <span class="ico">${icon("sliders")}</span>
          <div><h3>外观与字号</h3></div>
          <span class="pill pill-neutral ml-auto">即时预览</span>
        </div>
        <div class="set-body">
          <div class="row">
            <div><div class="row-title">界面字号</div><div class="row-desc">影响列表、表格与说明文字，标题按比例缩放</div></div>
            <div class="seg">
              <button type="button">紧凑 12</button>
              <button class="is-on" type="button">标准 13</button>
              <button type="button">宽松 14</button>
            </div>
          </div>
          <div class="row">
            <div><div class="row-title">文字粗细</div><div class="row-desc">正文 400 · 控件 500 · 标题 600 · 大标题 700</div></div>
            <div class="seg">
              <button type="button">细</button>
              <button class="is-on" type="button">标准</button>
              <button type="button">重</button>
            </div>
          </div>
          <div class="row">
            <div><div class="row-title">强调色</div><div class="row-desc">只用在主按钮、选中态与关键数字上</div></div>
            <div class="accent-list">
              <button class="accent is-on" type="button" aria-label="电光青柠"><i style="background:#C6F24E"></i></button>
              <button class="accent" type="button" aria-label="湖蓝"><i style="background:#7FC7F0"></i></button>
              <button class="accent" type="button" aria-label="熔岩橙"><i style="background:#FF8A72"></i></button>
              <button class="accent" type="button" aria-label="藤紫"><i style="background:#B9A6FF"></i></button>
              <button class="accent" type="button" aria-label="石墨"><i style="background:#5C6472"></i></button>
            </div>
          </div>
          <div class="row">
            <div><div class="row-title">数字等宽对齐</div><div class="row-desc">版本号、大小、百分比在列表里对齐成一列</div></div>
            <button class="switch" role="switch" aria-checked="true" aria-label="数字等宽对齐" type="button"></button>
          </div>
        </div>
      </section>

      <section class="panel set-card">
        <div class="set-head"><span class="ico">${icon("download")}</span><div><h3>安装行为</h3></div></div>
        <div class="set-body">
          <div class="row">
            <div><div class="row-title">默认安装目录</div><div class="row-desc">路径避免空格与中文，编译器注册更稳</div></div>
            <div class="row-flat" style="gap:8px">
              <input class="input mono" value="C:\\Keil_v5" style="width:190px" aria-label="安装目录">
              <button class="btn btn-secondary btn-sm" type="button">${icon("folder", "icon-14")}浏览</button>
            </div>
          </div>
          <div class="row">
            <div><div class="row-title">安装前自动比对版本</div><div class="row-desc">已存在同版本时跳过下载，节省约 40 MB 流量</div></div>
            <button class="switch" role="switch" aria-checked="true" aria-label="自动比对版本" type="button"></button>
          </div>
          <div class="row">
            <div><div class="row-title">完成后刷新资源索引</div><div class="row-desc">让 uVision 的 Pack Installer 立刻看到新包</div></div>
            <button class="switch" role="switch" aria-checked="true" aria-label="刷新索引" type="button"></button>
          </div>
          <div class="row">
            <div><div class="row-title">保留旧版本作为回滚点</div><div class="row-desc">每个包最多保留 1 个历史版本，占用约 300 MB</div></div>
            <button class="switch" role="switch" aria-checked="false" aria-label="保留旧版本" type="button"></button>
          </div>
        </div>
      </section>
    </div>

    <div class="stack">
      <section class="panel set-card">
        <div class="set-head"><span class="ico">${icon("bolt")}</span><div><h3>下载镜像</h3></div></div>
        <div class="set-body">
          <div class="stack-sm" style="padding:6px 0 4px">
            <div class="version-card is-on">
              <span class="radio"></span>
              <div style="min-width:0">
                <div class="version-name">清华 TUNA 镜像 <span class="pill pill-lime">最快</span></div>
                <div class="version-desc">实测 12.6 MB/s · 2 分钟前探测</div>
              </div>
            </div>
            <div class="version-card">
              <span class="radio"></span>
              <div style="min-width:0">
                <div class="version-name">Keil 官方源</div>
                <div class="version-desc">稳定但较慢 · 约 1.4 MB/s</div>
              </div>
            </div>
            <div class="version-card">
              <span class="radio"></span>
              <div style="min-width:0">
                <div class="version-name">阿里云镜像</div>
                <div class="version-desc">6.8 MB/s · 部分包同步延迟 12 小时</div>
              </div>
            </div>
          </div>
          <div class="row" style="margin-top:6px">
            <div><div class="row-title">并发下载数</div><div class="row-desc">过高会被镜像限速</div></div>
            <div class="seg">
              <button type="button">1</button>
              <button class="is-on" type="button">3</button>
              <button type="button">5</button>
            </div>
          </div>
        </div>
      </section>

      <section class="panel set-card">
        <div class="set-head"><span class="ico">${icon("info")}</span><div><h3>关于</h3></div></div>
        <div class="set-body">
          <div class="row"><span class="row-title">版本</span><span class="mono">2.4.1 (build 20260218)</span></div>
          <div class="row"><span class="row-title">运行时</span><span class="mono">PySide6 6.7 · Python 3.11</span></div>
          <div class="row"><span class="row-title">数据目录</span><span class="mono">%APPDATA%\\KeilTool</span></div>
          <div class="row"><span class="row-title">许可</span><span class="pill pill-warn pill-dot">剩余 96 天</span></div>
        </div>
      </section>
    </div>
  </div>
</div>`;

/* ---------------- 输出 ---------------- */

const pages = {
  "index.html": {
    title: "概览",
    active: "overview",
    body: overview,
  },
  "packages.html": { title: "组件包", active: "packages", body: packages },
  "drivers.html": { title: "驱动", active: "drivers", body: drivers },
  "log.html": {
    title: "运行日志",
    active: "log",
    body: log,
    css: `
.log-split{flex:1 1 auto;min-height:0;display:grid;grid-template-columns:minmax(0,1fr) 268px}
.log-side{border-left:1px solid var(--line);background:var(--surface);padding-bottom:16px;overflow:auto}
.log-stat{padding:2px 16px 4px;display:flex;flex-direction:column;gap:10px}
.log-stat .stat b{font-size:var(--fs-16)}
.log-side .kicker{padding:0 16px}
.log-side .hint{padding:0 16px}
.log-side .btn{margin-left:16px}
.log-side .divider{margin:12px 16px}
.log-side .stack-sm{padding:0 16px}
`,
    script: `
document.querySelectorAll('.seg').forEach(seg=>{
  seg.addEventListener('click',e=>{
    const b=e.target.closest('button'); if(!b) return;
    seg.querySelectorAll('button').forEach(x=>x.classList.toggle('is-on',x===b));
  });
});
`,
  },
  "settings.html": { title: "设置", active: "settings", body: settings },
};

for (const [file, cfg] of Object.entries(pages)) {
  fs.writeFileSync(path.join(dir, file), page({ file, ...cfg }), "utf8");
  console.log("wrote", file);
}
