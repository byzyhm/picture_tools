"""
背景合成模块：将抠图结果与指定背景色（或背景图）合成为最终图像。
"""
from __future__ import annotations

from enum import Enum
from typing import Optional, Tuple

import numpy as np
from PIL import Image


# 证件照常用背景色
class BackgroundColor(Enum):
    RED = (255, 67, 67)      # 标准红底
    BLUE = (67, 142, 219)    # 标准蓝底
    WHITE = (255, 255, 255)  # 白底
    CUSTOM = None            # 由调用方传入 RGB 元组


# 预设名称到枚举的快捷映射，方便 CLI 参数解析
BG_COLOR_ALIASES: dict[str, Tuple[int, int, int]] = {
    "red":   BackgroundColor.RED.value,
    "blue":  BackgroundColor.BLUE.value,
    "white": BackgroundColor.WHITE.value,
}


def composite_background(
    foreground: Image.Image,
    color: str | Tuple[int, int, int] = "blue",
) -> Image.Image:
    """
    将带透明通道的前景图与纯色背景合成。

    :param foreground: RGBA 格式的前景人像
    :param color: 背景色，可传 'red'/'blue'/'white' 或 (R, G, B) 元组
    :return: RGB 合成结果
    """
    if foreground.mode != "RGBA":
        foreground = foreground.convert("RGBA")

    rgb = _resolve_color(color)
    background = Image.new("RGBA", foreground.size, (*rgb, 255))
    # 使用前景 Alpha 通道作为蒙版进行合成
    background.paste(foreground, mask=foreground.split()[3])
    return background.convert("RGB")


def composite_background_image(
    foreground: Image.Image,
    background_image: Image.Image,
) -> Image.Image:
    """
    将前景人像叠加在自定义背景图上（背景图会缩放到前景尺寸）。

    :param foreground: RGBA 格式的前景人像
    :param background_image: 任意尺寸的背景图
    :return: RGB 合成结果
    """
    if foreground.mode != "RGBA":
        foreground = foreground.convert("RGBA")

    bg = background_image.convert("RGBA").resize(foreground.size, Image.LANCZOS)
    bg.paste(foreground, mask=foreground.split()[3])
    return bg.convert("RGB")


def despill_edges(
    rgba: Image.Image,
    source_bg_color: str | Tuple[int, int, int],
) -> Image.Image:
    """
    消除抠图边缘因原始背景色造成的颜色溢出（color spill）。

    对半透明边缘像素，用背景色反推真实前景色：
        F = (C - B × (1 - α)) / α
    全透明像素跳过，全不透明像素几乎不受影响（α≈1 时修正量极小）。

    :param rgba: rembg 输出的 RGBA 图像
    :param source_bg_color: 原始背景色，用于反推前景
    :return: 去色溢后的 RGBA 图像
    """
    if rgba.mode != "RGBA":
        rgba = rgba.convert("RGBA")

    bg_rgb = np.array(_resolve_color(source_bg_color), dtype=np.float32)  # shape (3,)
    arr = np.array(rgba, dtype=np.float32)                                  # shape (H, W, 4)

    alpha = arr[:, :, 3] / 255.0      # (H, W)  归一化 alpha
    rgb   = arr[:, :, :3]             # (H, W, 3)

    # 只处理 alpha > 0 的像素，避免除零
    mask = alpha > 0
    a_safe = np.where(mask, alpha, 1.0)[:, :, np.newaxis]  # (H, W, 1)

    # 反推前景色
    corrected = (rgb - bg_rgb[np.newaxis, np.newaxis, :] * (1.0 - a_safe)) / a_safe
    corrected = np.clip(corrected, 0.0, 255.0)

    result = arr.copy()
    result[:, :, :3] = np.where(
        mask[:, :, np.newaxis],
        corrected,
        rgb,
    )
    return Image.fromarray(result.astype(np.uint8), "RGBA")


def reduce_dark_spill(
    rgba: Image.Image,
    spill_channel: int = 0,
    luminance_threshold: int = 110,
    strength: float = 1.0,
) -> Image.Image:
    """
    针对深色区域（头发、深色衣物等）压制溢出的颜色通道。

    原理：对亮度低于阈值且溢出通道明显偏高的像素，
    将该通道限制为另外两通道的最大值（即颜色回归中性暗色）。

    用 strength 控制修正幅度（0=不修正，1=完全修正）。
    仅处理 alpha > 30 的可见像素，避免影响透明背景。

    :param rgba:                RGBA 图像
    :param spill_channel:       溢出通道索引（0=R, 1=G, 2=B）
    :param luminance_threshold: 亮度阈值，低于此值的像素才参与修正
    :param strength:            修正强度 0.0 ~ 1.0
    :return: 去色溢后的 RGBA 图像
    """
    if rgba.mode != "RGBA":
        rgba = rgba.convert("RGBA")

    arr = np.array(rgba, dtype=np.float32)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]

    luminance = 0.299 * r + 0.587 * g + 0.114 * b
    other = [i for i in range(3) if i != spill_channel]
    # 参考上限：另外两个通道里较大的那个，留少量容差
    ref = np.maximum(arr[:, :, other[0]], arr[:, :, other[1]])

    spill_vals = arr[:, :, spill_channel]
    # 完全修正后的目标值
    target = np.minimum(spill_vals, ref)
    # 按 strength 插值
    corrected = spill_vals * (1.0 - strength) + target * strength

    is_dark = luminance < luminance_threshold
    has_content = a > 30

    result = arr.copy()
    result[:, :, spill_channel] = np.where(
        is_dark & has_content,
        corrected,
        spill_vals,
    )
    return Image.fromarray(np.clip(result, 0, 255).astype(np.uint8), "RGBA")


def _resolve_color(color: str | Tuple[int, int, int]) -> Tuple[int, int, int]:
    if isinstance(color, str):
        key = color.lower()
        if key not in BG_COLOR_ALIASES:
            raise ValueError(
                f"未知背景色名称: '{color}'，可选值: {list(BG_COLOR_ALIASES.keys())}"
            )
        return BG_COLOR_ALIASES[key]
    if isinstance(color, (tuple, list)) and len(color) == 3:
        return tuple(color)
    raise TypeError(f"color 必须是颜色名称字符串或 (R,G,B) 元组，收到: {type(color)}")
