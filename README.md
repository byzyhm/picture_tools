# picture_tools

证件照背景替换工具，基于 [rembg](https://github.com/danielgatis/rembg) AI 抠图引擎。

## 功能

- 自动移除照片背景（AI 人像分割）
- 替换为证件照标准背景色：红底 / 蓝底 / 白底
- 按标准规格裁剪输出（一寸、二寸、护照、美签等）
- 支持仅换背景不裁剪

## 环境要求

- Python 3.9+
- 首次运行自动下载模型（约 170MB）

## 安装依赖

```bash
pip install -r requirements.txt
```

> 如无 CUDA GPU，可将 `requirements.txt` 中的 `rembg[gpu]` 改为 `rembg`（纯 CPU 模式，速度稍慢）

## 使用方式

```bash
# 蓝底一寸照（默认）
python scripts/id_photo_bg.py --input input/photo.jpg

# 红底二寸照
python scripts/id_photo_bg.py --input input/photo.jpg --bg red --spec 2inch

# 白底，不裁剪
python scripts/id_photo_bg.py --input input/photo.jpg --bg white --no-crop

# 指定输出路径
python scripts/id_photo_bg.py --input input/photo.jpg --output output/result.png

# 查看所有支持的规格
python scripts/id_photo_bg.py --list-specs
```

## 支持的证件照规格

| 参数值     | 规格     | 尺寸 (mm)   |
|-----------|---------|------------|
| `1inch`   | 一寸     | 25.4 × 35.6 |
| `2inch`   | 二寸     | 35 × 49     |
| `small1`  | 小一寸   | 22 × 32     |
| `large1`  | 大一寸   | 33 × 48     |
| `large2`  | 大二寸   | 35 × 53     |
| `passport`| 护照     | 33 × 48     |
| `visa_us` | 美签     | 50.8 × 50.8 |

## 目录结构

```
picture_tools/
├── src/
│   └── picture_tools/
│       ├── id_photo/
│       │   ├── __init__.py       # 一站式处理流水线
│       │   ├── segmentor.py      # AI 抠图（rembg 封装）
│       │   ├── compositor.py     # 背景色合成
│       │   └── exporter.py       # 证件照规格裁剪
│       └── utils/
│           └── image_io.py       # 图片读写工具
├── scripts/
│   └── id_photo_bg.py            # CLI 入口
├── input/                        # 放置原始照片
├── output/                       # 处理结果输出目录
├── requirements.txt
└── pyproject.toml
```
