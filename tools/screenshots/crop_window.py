"""Crops a window screenshot to the window itself.

COSMIC's window capture flattens the window's shadow onto white. A region capture
has the wallpaper round the window instead. This finds the window's edge (the
focused window's accent border, or failing that the end of the light shadow), crops
to it, and makes the rounded corners transparent, so the site can draw its own
shadow on any background.

    python3 -I crop_window.py in.png out.png [--radius 22]
"""
import argparse
from PIL import Image, ImageDraw


def is_window(pixel):
    """The shadow is light, neutral grey (167 and up). The window is darker, and
    a focused window's border is a strong accent colour."""
    r, g, b = pixel[:3]
    return (r + g + b) / 3 < 160 or max(r, g, b) - min(r, g, b) > 40


def is_border(pixel):
    """The focused window's border: COSMIC's teal accent."""
    r, g, b = pixel[:3]
    return g > 180 and b > 190 and r < 140


def border_edge(values):
    """Index of the accent border, if it is near this side of the picture."""
    for i, v in enumerate(values[:80]):
        if is_border(v):
            return i
    return None


def edge(values):
    """Index of the first pixel that is clearly part of the window, not shadow."""
    for i, v in enumerate(values):
        if is_window(v):
            return i
    raise SystemExit("no window edge found")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("source")
    parser.add_argument("target")
    parser.add_argument("--radius", type=int, default=22, help="corner radius in pixels")
    options = parser.parse_args()

    image = Image.open(options.source).convert("RGBA")
    w, h = image.size
    row = [image.getpixel((x, h // 2)) for x in range(w)]
    col = [image.getpixel((w // 2, y)) for y in range(h)]
    sides = [border_edge(row), border_edge(row[::-1]), border_edge(col), border_edge(col[::-1])]
    if None in sides:
        sides = [edge(row), edge(row[::-1]), edge(col), edge(col[::-1])]
    left, right, top, bottom = sides[0], w - sides[1], sides[2], h - sides[3]
    window = image.crop((left, top, right, bottom))

    mask = Image.new("L", (window.width * 4, window.height * 4), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, mask.width - 1, mask.height - 1), options.radius * 4, fill=255)
    window.putalpha(mask.resize(window.size, Image.LANCZOS))
    window.save(options.target)
    print(f"{options.source}: window at {left},{top} to {right},{bottom}, saved {window.width}x{window.height}")


if __name__ == "__main__":
    main()
