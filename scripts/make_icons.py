#!/usr/bin/env python3
"""生成 DeskBoost 应用图标（纯 Pillow，确定性绘制）。

输出：
  assets/icon.png            1024x1024 透明圆角图标
  assets/icon-512.png        512x512
  assets/icon.ico            Windows 多尺寸图标
  mobile/icons/icon-192.png  PWA 图标
  mobile/icons/icon-512.png
  mobile/icons/maskable-512.png  PWA maskable 图标（满版背景）
  mobile/icons/apple-touch-icon.png
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
S = 2048  # 超采样画布

TOP = (59, 130, 246)      # #3B82F6
BOTTOM = (29, 78, 216)    # #1D4ED8
GLOW = (56, 189, 248)     # #38BDF8

BOLT = [(556, 120), (300, 560), (468, 560), (400, 904), (724, 420), (548, 420), (652, 120)]


def gradient(size: int) -> Image.Image:
    image = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(image)
    for y in range(size):
        t = y / (size - 1)
        color = tuple(int(TOP[i] * (1 - t) + BOTTOM[i] * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    return image


def render(rounded: bool, transparent_bg: bool = True, scale: float = 1.0) -> Image.Image:
    base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bg = gradient(S).convert("RGBA")

    # 斜向柔光
    overlay = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([-S * 0.35, -S * 0.75, S * 0.95, S * 0.38], fill=(255, 255, 255, 42))
    od.ellipse([S * 0.45, S * 0.55, S * 1.45, S * 1.45], fill=(*GLOW, 95))
    overlay = overlay.filter(ImageFilter.GaussianBlur(S * 0.05))
    bg = Image.alpha_composite(bg, overlay)

    mask = Image.new("L", (S, S), 0)
    md = ImageDraw.Draw(mask)
    if rounded:
        md.rounded_rectangle([0, 0, S - 1, S - 1], radius=int(S * 0.22), fill=255)
    else:
        md.rectangle([0, 0, S, S], fill=255)
    base.paste(bg, (0, 0), mask)

    # 闪电主体（阴影 + 白色）
    bolt_layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bolt_layer)

    def transform(points):
        cx, cy = S / 2, S / 2
        return [(cx + (x * S / 1024 - cx) * scale, cy + (y * S / 1024 - cy) * scale) for x, y in points]

    shape = transform(BOLT)
    shadow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).polygon([(x, y + S * 0.022) for x, y in shape], fill=(15, 23, 42, 110))
    shadow = shadow.filter(ImageFilter.GaussianBlur(S * 0.018))
    bolt_layer = Image.alpha_composite(bolt_layer, shadow)
    bd = ImageDraw.Draw(bolt_layer)
    bd.polygon(shape, fill=(255, 255, 255, 255))

    # 高光小星点，增加“加速”感
    def sparkle(cx: float, cy: float, r: float, alpha: int = 235):
        cx, cy, r = cx * S / 1024, cy * S / 1024, r * S / 1024
        pts = []
        for i in range(8):
            import math

            angle = math.pi / 4 * i - math.pi / 2
            rad = r if i % 2 == 0 else r * 0.28
            pts.append((cx + rad * math.cos(angle), cy + rad * math.sin(angle)))
        bd.polygon(pts, fill=(224, 242, 254, alpha))

    sparkle(772, 250, 46)
    sparkle(806, 352, 22, 200)
    sparkle(250, 742, 26, 190)

    base = Image.alpha_composite(base, bolt_layer)
    if not rounded and transparent_bg:
        # maskable 图标必须满版不透明
        background = Image.new("RGBA", (S, S), BOTTOM + (255,))
        background.alpha_composite(base)
        base = background
    return base


def main() -> None:
    assets = ROOT / "assets"
    mobile_icons = ROOT / "mobile" / "icons"
    assets.mkdir(exist_ok=True)
    mobile_icons.mkdir(parents=True, exist_ok=True)

    rounded = render(rounded=True)
    rounded.resize((1024, 1024), Image.LANCZOS).save(assets / "icon.png")
    rounded.resize((512, 512), Image.LANCZOS).save(assets / "icon-512.png")
    rounded.resize((256, 256), Image.LANCZOS).save(assets / "icon-256.png")
    rounded.resize((256, 256), Image.LANCZOS).save(
        assets / "icon.ico", format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
    )

    rounded.resize((192, 192), Image.LANCZOS).save(mobile_icons / "icon-192.png")
    rounded.resize((512, 512), Image.LANCZOS).save(mobile_icons / "icon-512.png")

    full = render(rounded=False, transparent_bg=False, scale=0.86)
    full.resize((512, 512), Image.LANCZOS).save(mobile_icons / "maskable-512.png")
    full.resize((180, 180), Image.LANCZOS).save(mobile_icons / "apple-touch-icon.png")

    print("icons generated:")
    for path in sorted([*assets.glob("icon*"), *mobile_icons.glob("*.png")]):
        print(" ", path.relative_to(ROOT), path.stat().st_size)


if __name__ == "__main__":
    main()
