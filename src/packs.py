# -*- coding: utf-8 -*-
"""STM32 器件支持包（Device Family Pack）目录。

数据来自 Arm Keil 官方站点：
    https://www.keil.arm.com/devices/    器件检索
    https://www.keil.arm.com/packs/      器件包检索
每个 family 的下载地址形如 https://www.keil.com/pack/<名字>_<版本>.pack，
由 https://www.keil.arm.com/packs/<id>/ 页面给出，这里固化成静态表，
并保留 page / devices 两个链接，界面上「下载」与「打开网页」两条路都通。
"""
from __future__ import annotations

from dataclasses import dataclass

KEIL_DEVICES = "https://www.keil.arm.com/devices/"
KEIL_PACKS = "https://www.keil.arm.com/packs/"


@dataclass(frozen=True)
class PackFamily:
    key: str          # 内部键，也是落盘文件名的一部分
    title: str        # STM32F1
    series: str       # 系列说明
    pack: str         # Keil.STM32F1xx_DFP.2.4.1.pack
    version: str
    size: int         # 字节，来自官方 Content-Length
    cores: str        # 内核
    note: str = ""

    @property
    def url(self) -> str:
        return f"https://www.keil.com/pack/{self.pack}"

    @property
    def page(self) -> str:
        """keil.arm.com 上这一族器件包的详情页。"""
        return f"https://www.keil.arm.com/packs/{self.key}_dfp-keil/"

    @property
    def devices(self) -> str:
        """keil.arm.com 器件检索，按系列过滤。"""
        return f"{KEIL_DEVICES}?search={self.title}"


FAMILIES: list[PackFamily] = [
    PackFamily("stm32f0xx", "STM32F0", "入门级 Cortex-M0，48 MHz",
               "Keil.STM32F0xx_DFP.3.1.1.pack", "3.1.1", 580567, "M0"),
    PackFamily("stm32f1xx", "STM32F1", "经典 Cortex-M3，最常用的入门系列",
               "Keil.STM32F1xx_DFP.2.4.1.pack", "2.4.1", 50237740, "M3",
               "含全部 F1 器件与标准外设例程，体积最大"),
    PackFamily("stm32f2xx", "STM32F2", "高性能 Cortex-M3，120 MHz",
               "Keil.STM32F2xx_DFP.3.1.0.pack", "3.1.0", 568274, "M3"),
    PackFamily("stm32f3xx", "STM32F3", "带模拟外设的 Cortex-M4F",
               "Keil.STM32F3xx_DFP.3.1.0.pack", "3.1.0", 528455, "M4F"),
    PackFamily("stm32f4xx", "STM32F4", "主流高性能 Cortex-M4F",
               "Keil.STM32F4xx_DFP.3.1.1.pack", "3.1.1", 2085496, "M4F",
               "含 DSP 指令与浮点，工程模板最全"),
    PackFamily("stm32f7xx", "STM32F7", "Cortex-M7，216 MHz",
               "Keil.STM32F7xx_DFP.3.1.1.pack", "3.1.1", 2435267, "M7"),
    PackFamily("stm32h5xx", "STM32H5", "Cortex-M33，带 TrustZone",
               "Keil.STM32H5xx_DFP.2.3.1.pack", "2.3.1", 6587709, "M33"),
    PackFamily("stm32h7xx", "STM32H7", "Cortex-M7，480 MHz 旗舰",
               "Keil.STM32H7xx_DFP.4.1.3.pack", "4.1.3", 13090621, "M7"),
    PackFamily("stm32g0xx", "STM32G0", "新一代入门 Cortex-M0+",
               "Keil.STM32G0xx_DFP.2.1.0.pack", "2.1.0", 1612855, "M0+"),
    PackFamily("stm32g4xx", "STM32G4", "混合信号 Cortex-M4F",
               "Keil.STM32G4xx_DFP.2.2.0.pack", "2.2.0", 1995377, "M4F"),
    PackFamily("stm32c0xx", "STM32C0", "最便宜的 Cortex-M0+ 入门款",
               "Keil.STM32C0xx_DFP.2.4.0.pack", "2.4.0", 1138205, "M0+"),
    PackFamily("stm32l0xx", "STM32L0", "超低功耗 Cortex-M0+",
               "Keil.STM32L0xx_DFP.3.1.0.pack", "3.1.0", 554332, "M0+"),
    PackFamily("stm32l1xx", "STM32L1", "低功耗 Cortex-M3",
               "Keil.STM32L1xx_DFP.2.1.0.pack", "2.1.0", 525476, "M3"),
    PackFamily("stm32l4xx", "STM32L4", "低功耗高性能 Cortex-M4F",
               "Keil.STM32L4xx_DFP.3.1.0.pack", "3.1.0", 4833906, "M4F"),
    PackFamily("stm32u5xx", "STM32U5", "超低功耗 Cortex-M33",
               "Keil.STM32U5xx_DFP.3.2.0.pack", "3.2.0", 8821594, "M33"),
    PackFamily("stm32wbxx", "STM32WB", "双核无线 Cortex-M4 + M0+",
               "Keil.STM32WBxx_DFP.2.0.1.pack", "2.0.1", 749777, "M4"),
]

BY_KEY = {f.key: f for f in FAMILIES}

# 默认勾选的两族：绝大多数 STM32 入门板都在 F1 / F4
DEFAULT_KEYS = ("stm32f1xx", "stm32f4xx")


def human(n: int) -> str:
    if n <= 0:
        return "—"
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.0f} KB"
    if n < 1024 * 1024 * 1024:
        return f"{n / 1024 / 1024:.1f} MB"
    return f"{n / 1024 / 1024 / 1024:.1f} GB"


def total_size(keys=None) -> int:
    keys = keys if keys is not None else [f.key for f in FAMILIES]
    return sum(BY_KEY[k].size for k in keys if k in BY_KEY)

    # 说明：这里不用 core.human_size，避免 packs 与 core 互相 import。
