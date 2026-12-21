"""Submission asset exports: SVG masters -> PNG (1x/2x/3x) + stat cards.

Usage:  python submission/assets/export_assets.py
Stats wording is locked to docs/impact-stats.md (primary sources only).
"""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
import resvg_py

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "submission" / "assets"
SVG = ASSETS / "svg"
PNG = ASSETS / "png"

INK = "#0E2233"
TEAL = "#0E7C7B"
TEAL_BRIGHT = "#2BB3A3"
PAPER = "#F6F4EE"
GREY = "#5A6B78"

FD = Path("C:/Windows/Fonts")
SEGOE = FD / "segoeui.ttf"
SEGOE_BOLD = FD / "segoeuib.ttf"


def font(path: Path, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(path), size)


def rasterize(svg_path: Path, width: int) -> Image.Image:
    data = resvg_py.svg_to_bytes(svg_string=svg_path.read_text(encoding="utf-8"), width=width)
    return Image.open(io.BytesIO(data)).convert("RGBA")


def export_diagrams() -> None:
    print("diagrams SVG -> PNG 1x/2x/3x")
    PNG.mkdir(parents=True, exist_ok=True)
    for name, base_w in [("architecture", 1680), ("before-after", 1680)]:
        for scale, suffix in [(1, ""), (2, "-2x"), (3, "-3x")]:
            img = rasterize(SVG / f"{name}.svg", base_w * scale)
            out = PNG / f"{name}{suffix}.png"
            img.save(out)
            print(f"  {out.relative_to(ROOT)}  {img.size}")


STAT_CARDS = [
    ("47%", "of insured adults had care denied or delayed in the past two years — 57% with a chronic condition",
     "KFF Health Tracking Poll, Feb 2026"),
    ("82%", "of prior-authorization denials are overturned on appeal — yet fewer than 11% of patients appeal",
     "Appeal-gap data, docs/impact-stats.md"),
    ("13 hrs", "per week is what physicians and their staff already spend completing prior authorizations",
     "AMA, Feb 2025"),
    ("$19M/yr", "saved by UAB's human patient-navigator program, with 55% fewer hospitalizations",
     "UAB Patient Care Connect, JAMA Oncology"),
]


def stat_card(big: str, body: str, source: str, idx: int) -> None:
    w, h = 1200, 800
    img = Image.new("RGB", (w, h), INK if idx % 2 else PAPER)
    d = ImageDraw.Draw(img)
    fg = "#FFFFFF" if idx % 2 else INK
    sub = TEAL_BRIGHT if idx % 2 else TEAL
    d.rounded_rectangle([70, 60, w - 70, h - 60], radius=36, outline=sub, width=6)
    d.text((120, 130), big, font=font(SEGOE_BOLD, 170), fill=TEAL_BRIGHT if idx % 2 else TEAL)
    # wrap body
    f = font(SEGOE, 44)
    words, lines, cur = body.split(), [], ""
    for word in words:
        trial = f"{cur} {word}".strip()
        if d.textlength(trial, font=f) > w - 240:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    lines.append(cur)
    y = 360
    for line in lines:
        d.text((120, y), line, font=f, fill=fg)
        y += 64
    d.text((120, h - 150), source.upper(), font=font(SEGOE_BOLD, 30), fill=sub)
    out = PNG / f"stat-{idx + 1}.png"
    img.save(out)
    print(f"  {out.relative_to(ROOT)}")


def main() -> None:
    export_diagrams()
    print("stat cards")
    for i, (big, body, src) in enumerate(STAT_CARDS):
        stat_card(big, body, src, i)
    print("done")


if __name__ == "__main__":
    main()
