"""生成「剪藏库」应用图标：字母 C。

设计说明：
- 白底 + 粗笔画字母 C（深墨绿 #1F4A3A），开口朝右
- 开口处嵌一个暖橙色圆角方块（#D9822B），是唯一的彩色记忆点
- 内容落在自适应安全圆内（108dp 画布中心 72dp 圆，换算到 512 逻辑约半径 170），
  所以 C 的外半径收到 164，圆角遮罩下不会被裁
- 全部几何绘制，4 倍超采样后 LANCZOS 缩放

输出：
- design/icon/icon-512.png、icon-1024.png、icon-48-preview.png
- android/app/src/main/res/mipmap-*/ic_launcher.png（传统图标）
- android/app/src/main/res/mipmap-*/ic_launcher_foreground.png（自适应前景）
- mipmap-anydpi-v26/ic_launcher.xml + values/ic_launcher_background.xml
"""

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
RES = ROOT / "android" / "app" / "src" / "main" / "res"
OUT = ROOT / "design" / "icon"

S = 4
BASE = 512
W = BASE * S

WHITE = (255, 255, 255)
GREEN_DEEP = (31, 74, 58)
ORANGE = (217, 130, 43)

CX = CY = 256
R = 164
STROKE = 74
START, END = 42, 318
DOT = 62
DOT_X = 96  # 方块中心相对圆心的横向偏移

LEGACY_SIZES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}
FOREGROUND_SIZES = {"mdpi": 108, "hdpi": 162, "xhdpi": 216, "xxhdpi": 324, "xxxhdpi": 432}


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return mask


def glyph_layer() -> Image.Image:
    layer = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.arc(
        [(CX - R) * S, (CY - R) * S, (CX + R) * S, (CY + R) * S],
        start=START,
        end=END,
        fill=GREEN_DEEP + (255,),
        width=STROKE * S,
    )
    # 两端补圆头，让 C 像一笔写出来，而不是被切了两刀
    import math

    mid_r = R - STROKE / 2
    for angle in (START, END):
        rad = math.radians(angle)
        px = CX + mid_r * math.cos(rad)
        py = CY + mid_r * math.sin(rad)
        d.ellipse(
            [
                (px - STROKE / 2) * S,
                (py - STROKE / 2) * S,
                (px + STROKE / 2) * S,
                (py + STROKE / 2) * S,
            ],
            fill=GREEN_DEEP + (255,),
        )
    mx = CX + DOT_X
    d.rounded_rectangle(
        [
            (mx - DOT // 2) * S,
            (CY - DOT // 2) * S,
            (mx + DOT // 2) * S,
            (CY + DOT // 2) * S,
        ],
        radius=15 * S,
        fill=ORANGE + (255,),
    )
    return layer


def legacy(size: int, glyph: Image.Image) -> Image.Image:
    canvas = Image.new("RGBA", (W, W), WHITE + (255,))
    canvas.alpha_composite(glyph)
    canvas.putalpha(
        ImageChops.multiply(canvas.getchannel("A"), rounded_mask(W, int(BASE * 0.22 * S)))
    )
    return canvas.resize((size, size), Image.LANCZOS)


def main() -> None:
    glyph = glyph_layer()
    OUT.mkdir(parents=True, exist_ok=True)

    for name, size in LEGACY_SIZES.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        legacy(size, glyph).save(folder / "ic_launcher.png", optimize=True)
    for name, size in FOREGROUND_SIZES.items():
        folder = RES / f"mipmap-{name}"
        folder.mkdir(parents=True, exist_ok=True)
        glyph.resize((size, size), Image.LANCZOS).save(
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
        '    <color name="ic_launcher_background">#FFFFFF</color>\n'
        "</resources>\n",
        encoding="utf-8",
    )

    legacy(1024, glyph).save(OUT / "icon-1024.png", optimize=True)
    legacy(512, glyph).save(OUT / "icon-512.png", optimize=True)
    legacy(48, glyph).resize((288, 288), Image.NEAREST).save(OUT / "icon-48-preview.png", optimize=True)
    print("icon generated:", OUT / "icon-512.png")


if __name__ == "__main__":
    main()
