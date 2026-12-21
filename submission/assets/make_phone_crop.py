"""Phone-width crop of the real dashboard screenshot for Devpost/mobile preview.
Usage: python submission/assets/make_phone_crop.py
"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "submission" / "assets" / "png" / "dashboard-real-1920.png"
OUT = ROOT / "submission" / "assets" / "png" / "dashboard-real-phone.png"

img = Image.open(SRC)
w, h = img.size
# dashboard column is centered, ~46% of frame width; crop with margin, resize to 834 wide
col_w = int(w * 0.52)
x0 = (w - col_w) // 2
crop = img.crop((x0, 0, x0 + col_w, h))
crop = crop.resize((834, int(h * 834 / crop.width)), Image.LANCZOS)
crop.save(OUT)
print(f"{OUT.relative_to(ROOT)}  {crop.size}")
