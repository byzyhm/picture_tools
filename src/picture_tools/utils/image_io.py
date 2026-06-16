from pathlib import Path

from PIL import Image

SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}


def load_image(path: str | Path) -> Image.Image:
    """加载图片，统一转为 RGBA 以便后续处理。"""
    file_path = Path(path)
    if not file_path.exists():
        raise FileNotFoundError(f"图片文件不存在: {file_path}")
    if file_path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"不支持的图片格式: {file_path.suffix}，支持: {SUPPORTED_EXTENSIONS}")

    image = Image.open(file_path)
    return image.convert("RGBA")


def save_image(image: Image.Image, path: str | Path, quality: int = 95) -> Path:
    """保存图片，根据扩展名自动决定格式。JPEG 不支持透明通道，自动拼白底。"""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    fmt = output_path.suffix.lower()
    if fmt in {".jpg", ".jpeg"}:
        # JPEG 不支持 Alpha 通道，先合并白底再保存
        bg = Image.new("RGB", image.size, (255, 255, 255))
        if image.mode == "RGBA":
            bg.paste(image, mask=image.split()[3])
        else:
            bg.paste(image)
        bg.save(output_path, format="JPEG", quality=quality)
    else:
        image.save(output_path, format="PNG")

    return output_path
