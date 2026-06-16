"""
证件照处理流水线：抠图 → 背景合成 → 规格裁剪 → 导出。
"""
from __future__ import annotations

from pathlib import Path
from typing import Optional, Tuple

from picture_tools.id_photo.compositor import (
    composite_background,
    despill_edges,
    reduce_dark_spill,
)
from picture_tools.id_photo.exporter import PhotoSpec, get_spec, resize_to_spec
from picture_tools.id_photo.segmentor import PersonSegmentor
from picture_tools.utils.image_io import load_image, save_image


def process(
    input_path: str | Path,
    output_path: str | Path,
    bg_color: str | Tuple[int, int, int] = "blue",
    spec_name: Optional[str] = "1inch",
    model_name: str = PersonSegmentor.DEFAULT_MODEL,
    source_bg_color: Optional[str | Tuple[int, int, int]] = None,
) -> Path:
    """
    一站式处理接口：读取原图 → 抠图 → [去色溢] → 换背景 → 裁剪规格 → 保存。

    :param input_path:       原始照片路径
    :param output_path:      输出路径（含文件名）
    :param bg_color:         目标背景色，'red'/'blue'/'white' 或 (R,G,B)
    :param spec_name:        证件照规格名称，None 则不裁剪直接导出
    :param model_name:       rembg 分割模型名称
    :param source_bg_color:  原始背景色（如 'red'），传入后对边缘做去色溢处理
    :return: 实际保存的输出路径
    """
    segmentor = PersonSegmentor(model_name)

    original = load_image(input_path)
    foreground = segmentor.remove_background(original)

    if source_bg_color is not None:
        # 第一步：边缘半透明像素的背景色反推
        foreground = despill_edges(foreground, source_bg_color)
        # 第二步：深色不透明区域（头发等）的溢出通道压制
        spill_ch = {"red": 0, "blue": 2, "white": None}.get(
            source_bg_color if isinstance(source_bg_color, str) else "", None
        )
        if spill_ch is not None:
            foreground = reduce_dark_spill(foreground, spill_channel=spill_ch)

    composed = composite_background(foreground, bg_color)

    if spec_name:
        spec: PhotoSpec = get_spec(spec_name)
        composed = resize_to_spec(composed, spec)

    return save_image(composed, output_path)
