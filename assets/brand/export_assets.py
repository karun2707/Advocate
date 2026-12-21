"""Advocate brand export: SVG masters -> PNG set (exact pixel sizes, never upscaled).

Usage:  python assets/brand/export_assets.py
Requires: resvg_py (SVG rasterizer), Pillow. Fonts: Segoe UI (Windows).
Re-run after editing any SVG in assets/brand/svg/.
"""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import resvg_py

ROOT = Path(__file__).resolve().parents[2]
BRAND = ROOT / "assets" / "brand"
SVG = BRAND / "svg"
PNG = BRAND / "png"
PUBLIC = ROOT / "frontend" / "public"

INK = "#0E2233"
TEAL = "#0E7C7B"
TEAL_BRIGHT = "#2BB3A3"
PAPER = "#F6F4EE"
WHITE = "#FFFFFF"

FONT_DIR = Path("C:/Windows/Fonts")
SEGOE = FONT_DIR / "segoeui.ttf"
SEGOE_BOLD = FONT_DIR / "segoeuib.ttf"
SEGOE_LIGHT = FONT_DIR / "segoeuil.ttf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def rasterize(svg_path: Path, width: int) -> Image.Image:
    """SVG -> RGBA PNG bytes via resvg, loaded as Pillow image."""
    data = resvg_py.svg_to_bytes(svg_string=svg_path.read_text(encoding="utf-8"), width=width)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def save(img: Image.Image, *parts: str) -> Path:
    out = PNG.joinpath(*parts)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    print(f"  {out.relative_to(ROOT)}  {img.size}")
    return out


def mark_svg(tile: str, a_stroke: str, check: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <rect x="8" y="8" width="240" height="240" rx="56" fill="{tile}"/>
  <path d="M64 194 L128 62 L192 194" fill="none" stroke="{a_stroke}" stroke-width="30" stroke-linecap="round" stroke-linejoin="round"/>
  <path d="M94 157 L121 183 L187 117" fill="none" stroke="{check}" stroke-width="26" stroke-linecap="round" stroke-linejoin="round"/>
</svg>"""


def write_mono_masters() -> None:
    (SVG / "mark-mono-ink.svg").write_text(mark_svg("none", INK, INK).replace(
        '<rect x="8" y="8" width="240" height="240" rx="56" fill="none"/>', ""), encoding="utf-8")
    (SVG / "mark-mono-white.svg").write_text(mark_svg("none", WHITE, WHITE).replace(
        '<rect x="8" y="8" width="240" height="240" rx="56" fill="none"/>', ""), encoding="utf-8")


def export_marks() -> dict[str, Image.Image]:
    print("marks + lockups")
    marks: dict[str, Image.Image] = {}
    for name, svg in [
        ("final", SVG / "mark-final.svg"),
        ("concept-b", SVG / "concept-b-envelope.svg"),
        ("concept-c", SVG / "concept-c-shield.svg"),
        ("mono-ink", SVG / "mark-mono-ink.svg"),
        ("mono-white", SVG / "mark-mono-white.svg"),
    ]:
        marks[name] = rasterize(svg, 1024)
        save(marks[name], f"mark-{name}.png")
        small = rasterize(svg, 512)
        save(small, f"mark-{name}-512.png")

    for name, svg in [("lockup", SVG / "lockup-horizontal.svg"),
                      ("lockup-dark", SVG / "lockup-horizontal-dark.svg")]:
        save(rasterize(svg, 1760), f"{name}.png")
        save(rasterize(svg, 880), f"{name}-880.png")
    return marks


def export_favicons(mark: Image.Image) -> None:
    print("favicons")
    PUBLIC.mkdir(parents=True, exist_ok=True)
    for size in (16, 32, 48, 180, 192, 512):
        img = mark.resize((size, size), Image.LANCZOS)
        img.save(PUBLIC / f"favicon-{size}.png")
    mark.resize((180, 180), Image.LANCZOS).save(PUBLIC / "apple-touch-icon.png")
    mark.save(PUBLIC / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])
    print(f"  {PUBLIC} favicon-16/32/48/180/192/512.png, apple-touch-icon.png, favicon.ico")


def fitted_font(d: ImageDraw.ImageDraw, text: str, path: Path, start: int, max_w: int) -> ImageFont.FreeTypeFont:
    size = start
    f = font(path, size)
    while d.textlength(text, font=f) > max_w and size > 10:
        size -= 2
        f = font(path, size)
    return f


def og_card(mark: Image.Image, mark_dark: Image.Image, w: int, h: int, dark: bool) -> Image.Image:
    """1200x630 social card / Devpost gallery hero, drawn with the rasterized mark."""
    img = Image.new("RGB", (w, h), INK if dark else PAPER)
    d = ImageDraw.Draw(img)
    fg = WHITE if dark else INK
    sub = TEAL_BRIGHT if dark else TEAL
    logo = (mark_dark if dark else mark).resize((int(h * 0.42), int(h * 0.42)), Image.LANCZOS)
    x = (w - logo.width) // 2
    y = int(h * 0.09)
    img.paste(logo, (x, y), logo)
    max_w = int(w * 0.88)
    line = "AI healthcare admin for caregivers"
    title = fitted_font(d, line, SEGOE_BOLD, int(h * 0.13), max_w)
    ty = y + logo.height + int(h * 0.07)
    d.text(((w - d.textlength(line, font=title)) // 2, ty), line, font=title, fill=fg)
    line2 = "Prior auths, refills & records — drafted by AI, approved by you."
    tag = fitted_font(d, line2, SEGOE, int(h * 0.055), max_w)
    d.text(((w - d.textlength(line2, font=tag)) // 2, ty + int(h * 0.19)), line2, font=tag, fill=sub)
    return img


def export_cards(mark: Image.Image, mark_dark: Image.Image) -> None:
    print("og / devpost cards")
    save(og_card(mark, mark_dark, 1200, 630, dark=False), "og-1200x630.png")
    save(og_card(mark, mark_dark, 1200, 630, dark=True), "og-dark-1200x630.png")
    save(og_card(mark, mark_dark, 1920, 1080, dark=True), "devpost-banner-1920x1080.png")
    og_card(mark, mark_dark, 1200, 630, dark=False).save(PUBLIC / "og-image.png")


def concepts_sheet(marks: dict[str, Image.Image]) -> None:
    """One review sheet: A final (chosen), B envelope, C shield + lockups."""
    sheet = Image.new("RGB", (1680, 1180), PAPER)
    d = ImageDraw.Draw(sheet)
    small = font(SEGOE_BOLD, 34)
    tiny = font(SEGOE, 26)
    d.text((60, 44), "Advocate — logo concepts", font=font(SEGOE_BOLD, 52), fill=INK)
    d.text((60, 112), "A (final, refined) · B envelope inbox · C shield — SVG masters in assets/brand/svg/", font=tiny, fill=TEAL)
    cells = [("A — FINAL: A + approval check", marks["final"]),
             ("B — envelope inbox", marks["concept-b"]),
             ("C — shield", marks["concept-c"])]
    for i, (label, m) in enumerate(cells):
        img = m.resize((440, 440), Image.LANCZOS)
        x = 60 + i * 520
        sheet.paste(img, (x, 190), img)
        d.text((x, 648), label, font=small, fill=INK)
    lock = rasterize(SVG / "lockup-horizontal.svg", 1560)
    sheet.paste(lock, (60, 700), lock)
    save(sheet, "concepts-sheet.png")
    sheet.save(PUBLIC / "brand-preview.png")


def main() -> None:
    write_mono_masters()
    marks = export_marks()
    marks["final-on-dark"] = rasterize(SVG / "mark-final-on-dark.svg", 1024)
    save(marks["final-on-dark"], "mark-final-on-dark.png")
    export_favicons(marks["final"])
    export_cards(marks["final"], marks["final-on-dark"])
    concepts_sheet(marks)
    print("done")


if __name__ == "__main__":
    main()
