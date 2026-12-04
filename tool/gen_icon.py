"""生成「剪藏库」应用图标。

设计说明：
- 底色用应用主色 #2F6A54，渐变到 #24523F，暗角方向与卡片投影一致
- 米白卡片对应应用里的内容卡片，右上折角暗示「剪下来的一角」
- 暖沙色书签是「收藏」最直接的符号，来自应用标签配色
- 全部几何绘制、无外部素材；4 倍超采样后缩放，保证 48px 小图标也干净

输出：
- design/icon/icon-512.png、icon-1024.png（预览 / 商店）
- android/app/src/main/res/mipmap-*/ic_launcher.png（传统图标）
- android/app/src/main/res/mipmap-*/ic_launcher_foreground.png（自适应前景）
- mipmap-anydpi-v26/ic_launcher.xml + values/ic_launcher_background.xml
"""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "android" / "app" / "src" / "main" / "res"
OUT = ROOT / "design" / "icon"

S = 4
BASE = 512
W = BASE * S

TOP = (58, 122, 96)
TOP_R = (47, 106, 84)
BOT_L = (42, 95, 75)
BOTTOM = (36, 82, 63)
CARD = (247, 245, 240)
FOLD = (224, 219, 204)
RIBBON = (193, 164, 124)
LINE = (169, 194, 181)

LEGACY_SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND_SIZES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


def background(size: int) -> Image.Image:
    small = Image.new("RGB", (2, 2))
    small.putpixel((0, 0), TOP)
    small.putpixel((1, 0), TOP_R)
    small.putpixel((0, 1), BOT_L)
    small.putpixel((1, 1), BOTTOM)
    return small.resize((size, size), Image.BICUBIC)


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def content_layer() -> Image.Image:
    """卡片主体，透明背景，坐标按 512 逻辑尺寸绘制。"""
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    x0, y0, x1, y1 = 136 * S, 104 * S, 376 * S, 408 * S
    radius = 28 * S
    fold = 60 * S

    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(
        [x0, y0 + 10 * S, x1, y1 + 10 * S], radius=radius, fill=(0, 0, 0, 48)
    )
    layer.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(16 * S)))

    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=CARD + (255,))

    # 右上折角：先切掉外面那个三角，再补上翻折面
    draw.polygon([(x1 - fold, y0), (x1, y0), (x1, y0 + fold)], fill=(0, 0, 0, 0))
    draw.polygon(
        [(x1 - fold, y0), (x1, y0 + fold), (x1 - fold, y0 + fold)],
        fill=FOLD + (255,),
    )

    # 书签丝带
    draw.polygon(
        [
            (232 * S, y0),
            (280 * S, y0),
            (280 * S, 214 * S),
            (256 * S, 190 * S),
            (232 * S, 214 * S),
        ],
        fill=RIBBON + (255,),
    )

    # 三条文字线，暗示正文
    for lx0, ly0, lx1, ly1 in [(168, 250, 344, 268), (168, 296, 300, 314), (168, 342, 256, 360)]:
        draw.rounded_rectangle(
            [lx0 * S, ly0 * S, lx1 * S, ly1 * S], radius=9 * S, fill=LINE + (255,)
        )

    return layer


def legacy(size: int, content: Image.Image) -> Image.Image:
    canvas = background(W).convert("RGBA")
    canvas.alpha_composite(content)
    # 圆角外透明；用相乘而不是替换 alpha，保住卡片投影的半透明
    canvas.putalpha(
        ImageChops.multiply(canvas.getchannel("A"), rounded_mask(W, int(BASE * 0.22 * S)))
    )
    return canvas.resize((size, size), Image.LANCZOS)


def main() -> None:
    content = content_layer()
    OUT.mkdir(parents=True, exist_ok=True)

    for name, size in LEGACY_SIZES.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        legacy(size, content).save(folder / "ic_launcher.png", optimize=True)
    for name, size in FOREGROUND_SIZES.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        content.resize((size, size), Image.LANCZOS).save(
            folder / "ic_launcher_foreground.png", optimize=True
        )

    (RES / "mipmap-anydpi-v26").mkdir(parents=True, exist_ok=True)
    (RES / "mipmap-anydpi-v26" / "ic_launcher.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n'
        '    <background android:drawable="@color/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />\n'
        "</adaptive-icon>\n",
        encoding="utf-8",
    )
    (RES / "values" / "ic_launcher_background.xml").write_text(
        '<?xml version="1.0" encoding="utf-8"?>\n'
        "<resources>\n"
        '    <color name="ic_launcher_background">#2F6A54</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )

    legacy(512, content).save(OUT / "icon-512.png", optimize=True)
    legacy(1024, content).save(OUT / "icon-1024.png", optimize=True)
    print("icon generated:", OUT / "icon-512.png")


if __name__ == "__main__":
    main()
