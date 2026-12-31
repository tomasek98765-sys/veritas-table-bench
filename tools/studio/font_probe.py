"""Calibration set for short row IDs. Do not count as a benchmark or an unseen test."""
import json

from PIL import Image, ImageDraw, ImageFont, ImageOps

from veritas.studio import grid_visual as grid

IDS = ("P1 P2 K8 H7 L1 LA LB T U A1 B2 C3 ID-002 V001 F-184 F-182 F-191 C07 R1 R2 R3 "
       "L01 01 10 AI-1 ia AL AB R-01 TR-001 S2 2034").split()
FACES = ("DejaVuSans", "DejaVuSansMono", "DejaVuSans-Bold", "DejaVuSansMono-Bold", "DejaVuSerif")


def measure(name, size):
    images = []
    font = ImageFont.truetype(str(grid.font_file().parent/(name+".ttf")), size*3)
    for value in IDS:
        img = Image.new("L", (390, 115), 255)
        ImageDraw.Draw(img).text((30, 70), value, font=font, fill=25, anchor="ls")
        mask = img.point(lambda n: 255 if n < 160 else 0)
        bw = img.point(lambda n: 0 if n < 160 else 255).crop(mask.getbbox())
        images.append(ImageOps.expand(bw, border=24, fill=255))
    observed = grid._recognize(images)
    errors = {a: b for a, b in zip(IDS, observed, strict=True) if a != b}
    return dict(font=name, points=size, total=len(IDS), correct=len(IDS)-len(errors), errors=errors)


if __name__ == "__main__":
    print(json.dumps([measure(name, size) for name in FACES for size in (14, 16)], indent=2))
