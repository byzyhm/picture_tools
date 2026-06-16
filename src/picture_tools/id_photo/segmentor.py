"""
人像分割模块：负责将人像从背景中抠出，返回带透明通道的 RGBA 图像。

使用 rembg 作为分割引擎，其底层采用 RMBG-1.4 / u2net 模型。
Session 对象应在调用方复用，避免每次调用都重新加载模型（耗时 ~3s）。
"""
from __future__ import annotations

import io
from typing import Optional

from PIL import Image
from rembg import new_session, remove


class PersonSegmentor:
    """人像分割器，封装 rembg Session 以支持复用。"""

    # 推荐使用 isnet-general-use 或 u2net，两者对人像效果均好
    DEFAULT_MODEL = "isnet-general-use"

    def __init__(self, model_name: str = DEFAULT_MODEL):
        self._session = new_session(model_name)

    def remove_background(self, image: Image.Image) -> Image.Image:
        """
        移除图像背景，返回透明通道人像（RGBA）。

        :param image: 原始图像（任意模式，内部自动处理）
        :return: RGBA 格式的前景图像
        """
        # rembg 接受 bytes 或 PIL.Image
        result: Image.Image = remove(image, session=self._session)
        return result.convert("RGBA")

    @classmethod
    def list_available_models(cls) -> list[str]:
        """列出 rembg 支持的常用模型名称，供调用方参考。"""
        return [
            "u2net",             # 通用，效果稳定
            "u2net_human_seg",   # 专为人像优化
            "isnet-general-use", # 更新的通用模型，边缘更细腻
            "birefnet-general",  # 最新高精度模型，显存占用较大
        ]
