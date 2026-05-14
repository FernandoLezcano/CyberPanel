"""
create_icon.py — Generates the CyberPanel cyberpunk icon.

Design:
  - Near-black background with subtle scanlines
  - Neon green outer border with Gaussian glow
  - Corner L-brackets (cyberpunk frame)
  - Central hexagon with dark fill
  - Glowing "CP" text in Consolas Bold
  - Cyan circuit traces and hot-pink accent dots
  - All shapes use layered Gaussian blur for the neon glow effect

Output: icon.ico with embedded sizes 16, 32, 48, 64, 128, 256 px.
"""

import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# ── Palette ───────────────────────────────────────────────────────────────────
BG   = (8,   8,  16, 255)
NEON = (0,  255, 159)
CYAN = (0,  212, 255)
PINK = (255,  0, 102)

SIZE = 256
CX = CY = SIZE // 2


# ── Helpers ───────────────────────────────────────────────────────────────────

def new_layer():
    return Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))


def composite(base: Image.Image, layer: Image.Image, blur: float = 0) -> Image.Image:
    """Optionally blurs *layer*, then alpha-composites it onto *base*."""
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(radius=blur))
    return Image.alpha_composite(base, layer)


def glowing(base: Image.Image, layer: Image.Image,
            glow_blur: float, glow_alpha: float = 0.55) -> Image.Image:
    """
    Composite a glowing version of *layer*:
      1. Blurred + dimmed  → soft outer glow
      2. Sharp full-alpha  → crisp core on top
    """
    # Outer glow: blur + reduce opacity
    glow = new_layer()
    glow.paste(layer, mask=layer.split()[3])
    glow = glow.filter(ImageFilter.GaussianBlur(radius=glow_blur))
    glow_data = glow.load()
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b, a = glow_data[x, y]
            glow_data[x, y] = (r, g, b, int(a * glow_alpha))
    base = Image.alpha_composite(base, glow)
    # Sharp core
    base = Image.alpha_composite(base, layer)
    return base


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for path in (
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        r"C:\Windows\Fonts\cour.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


# ── Drawing stages ────────────────────────────────────────────────────────────

def draw_background(base: Image.Image) -> Image.Image:
    """Solid near-black fill + subtle horizontal scanlines."""
    bg = new_layer()
    ImageDraw.Draw(bg).rectangle([0, 0, SIZE, SIZE], fill=BG)
    base = Image.alpha_composite(base, bg)

    scan = new_layer()
    sd = ImageDraw.Draw(scan)
    for y in range(0, SIZE, 4):
        sd.line([(0, y), (SIZE, y)], fill=(0, 0, 0, 35), width=1)
    return Image.alpha_composite(base, scan)


def draw_border(base: Image.Image) -> Image.Image:
    """Neon green outer rectangle with glow."""
    layer = new_layer()
    ImageDraw.Draw(layer).rectangle(
        [3, 3, SIZE - 4, SIZE - 4],
        outline=(*NEON, 220), width=2,
    )
    return glowing(base, layer, glow_blur=5, glow_alpha=0.5)


def draw_brackets(base: Image.Image) -> Image.Image:
    """L-shaped corner brackets — classic cyberpunk frame element."""
    M, L = 8, 28          # margin and leg length
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    color = (*NEON, 255)
    w = 4
    segments = [
        # top-left
        [(M, M + L), (M, M), (M + L, M)],
        # top-right
        [(SIZE - M - L, M), (SIZE - M, M), (SIZE - M, M + L)],
        # bottom-left
        [(M, SIZE - M - L), (M, SIZE - M), (M + L, SIZE - M)],
        # bottom-right
        [(SIZE - M - L, SIZE - M), (SIZE - M, SIZE - M), (SIZE - M, SIZE - M - L)],
    ]
    for pts in segments:
        d.line(pts, fill=color, width=w)
    return glowing(base, layer, glow_blur=6, glow_alpha=0.6)


def draw_hexagon(base: Image.Image) -> Image.Image:
    """Central hexagon: dark fill + neon border."""
    R = 82
    pts = [
        (CX + R * math.cos(math.radians(90 + 60 * i)),
         CY + R * math.sin(math.radians(90 + 60 * i)))
        for i in range(6)
    ]
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    d.polygon(pts, fill=(0, 18, 10, 215))
    d.polygon(pts, outline=(*NEON, 180), width=2)
    return glowing(base, layer, glow_blur=5, glow_alpha=0.45)


def draw_circuit_traces(base: Image.Image) -> Image.Image:
    """Faint horizontal/vertical grid lines simulating a circuit board."""
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    offsets = [78, 95]
    for off in offsets:
        d.line([(8, CY - off), (SIZE - 8, CY - off)], fill=(*CYAN, 55), width=1)
        d.line([(8, CY + off), (SIZE - 8, CY + off)], fill=(*CYAN, 55), width=1)
        d.line([(CX - off, 8), (CX - off, SIZE - 8)], fill=(*NEON, 45), width=1)
        d.line([(CX + off, 8), (CX + off, SIZE - 8)], fill=(*NEON, 45), width=1)

    # Pink dots at the four inner intersections
    for sx in (-78, 78):
        for sy in (-78, 78):
            x, y = CX + sx, CY + sy
            d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(*PINK, 210))

    return composite(base, layer, blur=1.5)


def draw_text(base: Image.Image) -> Image.Image:
    """Glowing 'CP' text centred inside the hexagon."""
    font = load_font(76)
    layer = new_layer()
    d = ImageDraw.Draw(layer)

    bb = d.textbbox((0, 0), "CP", font=font)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    tx = CX - tw // 2 - bb[0]
    ty = CY - th // 2 - bb[1] - 2

    d.text((tx, ty), "CP", font=font, fill=(*NEON, 255))
    return glowing(base, layer, glow_blur=10, glow_alpha=0.65)


def draw_hex_accent_dots(base: Image.Image) -> Image.Image:
    """Hot-pink dots at alternating hexagon vertices."""
    R = 82
    layer = new_layer()
    d = ImageDraw.Draw(layer)
    for i in range(0, 6, 2):
        angle = math.radians(90 + 60 * i)
        px = CX + R * math.cos(angle)
        py = CY + R * math.sin(angle)
        d.ellipse([px - 5, py - 5, px + 5, py + 5], fill=(*PINK, 230))
    return glowing(base, layer, glow_blur=5, glow_alpha=0.6)


# ── Main ──────────────────────────────────────────────────────────────────────

def create_icon(output: str = "icon.ico"):
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))

    img = draw_background(img)
    img = draw_border(img)
    img = draw_brackets(img)
    img = draw_hexagon(img)
    img = draw_circuit_traces(img)
    img = draw_text(img)
    img = draw_hex_accent_dots(img)

    # Save as ICO with all standard Windows icon sizes embedded.
    icon_sizes = [(16, 16), (24, 24), (32, 32), (48, 48),
                  (64, 64), (128, 128), (256, 256)]
    img.save(output, format="ICO", sizes=icon_sizes)
    print(f"Saved: {output}  ({SIZE}x{SIZE}, {len(icon_sizes)} embedded sizes)")


if __name__ == "__main__":
    create_icon()
