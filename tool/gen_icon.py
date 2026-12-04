"""生成「剪藏库」应用图标。

设计说明：
- 深苔绿线性渐变（左上来光）+ 2% 噪点，避免大面积纯色发死
- 主体是一个书签形（底部 V 缺口），直接对应「收藏」这个动作
- 右上角暖沙色折角，像贴了一角胶带，呼应「剪藏 / 手作」的气质
- 折痕处压两道极细阴影，交代纸张厚度
- 全部几何绘制、无外部素材；4 倍超采样后 LANCZOS 缩放，48px 也干净

输出：
- design/icon/icon-512.png、icon-1024.png、icon-48-preview.png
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

CARD = (247, 244, 236)
RIBBON = (211, 169, 120)

LEGACY_SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND_SIZES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


def gradient() -> Image.Image:
    small = Image.new("RGB", (2, 2))
    small.putpixel((0, 0), (64, 132, 107))
    small.putpixel((1, 0), (52, 112, 90))
    small.putpixel((0, 1), (44, 96, 77))
    small.putpixel((1, 1), (28, 70, 54))
    return small.resize((W, W), Image.BICUBIC)


def grain(base: Image.Image, amount: float = 0.022) -> Image.Image:
    noise = Image.effect_noise((W, W), 14).convert("RGB")
    return Image.blend(base.convert("RGB"), noise, amount)


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def bookmark_mask() -> Image.Image:
    x0, y0, x1, y1 = 157 * S, 96 * S, 355 * S, 348 * S
    tip = 298 * S
    fold = 64 * S
    mask = Image.new("L", (W, W), 0)
    draw = ImageDraw.Draw(mask)
    draw.rounded_rectangle([x0, y0, x1, y1], radius=30 * S, fill=255)
    draw.polygon([(x0, y1), ((x0 + x1) // 2, tip), (x1, y1)], fill=0)
    draw.polygon([(x1 - fold, y0), (x1, y0), (x1, y0 + fold)], fill=0)
    # 轻微圆滑，避免 V 形与折角太锐
    return mask.filter(ImageFilter.GaussianBlur(2 * S)).point(lambda v: 255 if v > 120 else 0)


def content_layer() -> Image.Image:
    """书签主体（透明背景），含投影与折角。"""
    x0, y0, x1, y1 = 157 * S, 96 * S, 355 * S, 348 * S
    fold = 64 * S
    mask = bookmark_mask()

    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    shadow.putalpha(mask.point(lambda v: int(v * 0.32)))
    layer.alpha_composite(
        ImageChops.offset(shadow.filter(ImageFilter.GaussianBlur(22 * S)), 0, 14 * S)
    )

    card = Image.new("RGBA", (W, W), CARD + (255,))
    card.putalpha(mask)
    layer.alpha_composite(card)

    draw = ImageDraw.Draw(layer)
    draw.polygon(
        [(x1 - fold, y0), (x1, y0 + fold), (x1 - fold, y0 + fold)],
        fill=RIBBON + (255,),
    )
    # 折痕：斜边与下缘各压一道，交代纸的厚度
    draw.line([(x1 - fold, y0), (x1, y0 + fold)], fill=(0, 0, 0, 34), width=2 * S)
    draw.line([(x1, y0 + fold), (x1 - fold, y0 + fold)], fill=(0, 0, 0, 18), width=2 * S)
    return layer


def legacy(size: int, content: Image.Image) -> Image.Image:
    canvas = grain(gradient()).convert("RGBA")
    canvas.alpha_composite(content)
    # 圆角外透明；相乘而不是替换 alpha，保住投影的半透明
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

    legacy(1024, content).save(OUT / "icon-1024.png", optimize=True)
    legacy(512, content).save(OUT / "icon-512.png", optimize=True)
    # 48px 近邻放大，用来看小尺寸实际效果
    legacy(48, content).resize((288, 288), Image.NEAREST).save(
        OUT / "icon-48-preview.png", optimize=True
    )
    print("icon generated:", OUT / "icon-512.png")


if __name__ == "__main__":
    main()
