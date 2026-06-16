"""
证件照规格模块：定义常见证件照尺寸，并提供裁剪 + 缩放到目标规格的能力。

尺寸单位：毫米（mm），打印分辨率默认 300 DPI。
像素换算公式：px = mm / 25.4 * dpi
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

from PIL import Image


@dataclass(frozen=True)
class PhotoSpec:
    name: str
    width_mm: float
    height_mm: float
    dpi: int = 300

    @property
    def size_px(self) -> Tuple[int, int]:
        """返回 (width, height) 像素尺寸。"""
        w = round(self.width_mm / 25.4 * self.dpi)
        h = round(self.height_mm / 25.4 * self.dpi)
        return w, h

    def __str__(self) -> str:
        w, h = self.size_px
        return f"{self.name} ({self.width_mm}x{self.height_mm}mm, {w}x{h}px @{self.dpi}dpi)"


# 中国常用证件照规格
PHOTO_SPECS: dict[str, PhotoSpec] = {
    "1inch":   PhotoSpec("一寸",   25.4,  35.6),
    "2inch":   PhotoSpec("二寸",   35.0,  49.0),
    "small1":  PhotoSpec("小一寸", 22.0,  32.0),
    "large1":  PhotoSpec("大一寸", 33.0,  48.0),
    "large2":  PhotoSpec("大二寸", 35.0,  53.0),
    "passport": PhotoSpec("护照",  33.0,  48.0),
    "visa_us": PhotoSpec("美签",   50.8,  50.8),
}


def resize_to_spec(image: Image.Image, spec: PhotoSpec) -> Image.Image:
    """
    将图像缩放并居中裁剪到证件照规格尺寸。

    优先保留人像主体：先等比缩放使短边贴合目标，再居中裁剪。
    """
    target_w, target_h = spec.size_px
    src_w, src_h = image.size

    scale = max(target_w / src_w, target_h / src_h)
    scaled_w = round(src_w * scale)
    scaled_h = round(src_h * scale)

    resized = image.resize((scaled_w, scaled_h), Image.LANCZOS)

    # 居中裁剪
    left = (scaled_w - target_w) // 2
    top = (scaled_h - target_h) // 2
    cropped = resized.crop((left, top, left + target_w, top + target_h))
    return cropped


def get_spec(spec_name: str) -> PhotoSpec:
    key = spec_name.lower()
    if key not in PHOTO_SPECS:
        raise ValueError(
            f"未知规格: '{spec_name}'，可选规格: {list(PHOTO_SPECS.keys())}"
        )
    return PHOTO_SPECS[key]


def list_specs() -> str:
    return "\n".join(f"  {k:10s} → {v}" for k, v in PHOTO_SPECS.items())
