#!/usr/bin/env python3
"""
证件照背景替换 CLI 工具

用法示例：
  python scripts/id_photo_bg.py --input input/photo.jpg --bg blue
  python scripts/id_photo_bg.py --input input/photo.jpg --bg red --spec 2inch
  python scripts/id_photo_bg.py --input input/photo.jpg --bg white --no-crop
  python scripts/id_photo_bg.py --list-specs
"""
from __future__ import annotations

import sys
from pathlib import Path

import click

# 将 src 目录加入模块搜索路径，免去安装步骤也可直接运行
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from picture_tools.id_photo import process
from picture_tools.id_photo.exporter import list_specs
from picture_tools.id_photo.segmentor import PersonSegmentor


@click.command()
@click.option(
    "--input", "-i",
    "input_path",
    type=click.Path(exists=True, dir_okay=False),
    help="原始照片路径",
)
@click.option(
    "--output", "-o",
    "output_path",
    type=click.Path(dir_okay=False),
    default=None,
    help="输出路径，默认保存到 output/<原文件名>_<bg>.jpg",
)
@click.option(
    "--bg",
    default="blue",
    show_default=True,
    type=click.Choice(["red", "blue", "white"], case_sensitive=False),
    help="背景色",
)
@click.option(
    "--spec",
    default="1inch",
    show_default=True,
    help="证件照规格，使用 --list-specs 查看所有可选值",
)
@click.option(
    "--no-crop",
    is_flag=True,
    default=False,
    help="不裁剪规格，保留原始分辨率直接换背景导出",
)
@click.option(
    "--model",
    default=PersonSegmentor.DEFAULT_MODEL,
    show_default=True,
    help="rembg 分割模型名称",
)
@click.option(
    "--source-bg",
    "source_bg",
    default=None,
    type=click.Choice(["red", "blue", "white"], case_sensitive=False),
    help="原始背景色，传入后对边缘做去色溢处理（如原图是红底则填 red）",
)
@click.option(
    "--list-specs",
    "show_specs",
    is_flag=True,
    default=False,
    help="列出所有支持的证件照规格后退出",
)
def main(
    input_path: str | None,
    output_path: str | None,
    bg: str,
    spec: str,
    no_crop: bool,
    model: str,
    source_bg: str | None,
    show_specs: bool,
) -> None:
    if show_specs:
        click.echo("支持的证件照规格：\n" + list_specs())
        return

    if not input_path:
        raise click.UsageError("请通过 --input 指定原始照片路径")

    input_file = Path(input_path)

    if output_path is None:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        stem = input_file.stem
        output_path = str(output_dir / f"{stem}_{bg}.jpg")

    spec_name = None if no_crop else spec

    click.echo(f"正在处理: {input_file.name}")
    click.echo(
        f"  背景色: {bg}  规格: {'不裁剪' if no_crop else spec}  "
        f"模型: {model}  去色溢: {source_bg or '关闭'}"
    )

    try:
        result = process(
            input_path=input_path,
            output_path=output_path,
            bg_color=bg,
            spec_name=spec_name,
            model_name=model,
            source_bg_color=source_bg,
        )
        click.echo(click.style(f"完成 → {result}", fg="green"))
    except Exception as exc:
        click.echo(click.style(f"处理失败: {exc}", fg="red"), err=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
