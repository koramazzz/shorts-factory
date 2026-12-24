"""cover.py: words on the thumbnail pictures (thumb.py): graded for a phone screen, three words at most, clear of YouTube's time badge."""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

IN, FONT = Path("/home/claude/work/thumb"), next(Path("/home/claude/work/lp/fonts").glob("*.ttf"))
WHITE, YELLOW = (255, 255, 255), (255, 214, 10)
# picture: lines of (words, size, colour), the text block's left top corner
COVERS = {
    "tractor": ([("A", 130, WHITE), ("TRACTOR?", 148, YELLOW)], (560, 40)),
    "face": ([("HE'S IN", 150, WHITE), ("PRISON", 184, YELLOW)], (636, 190)),
    "swerve": ([("100%", 220, YELLOW), ("LEGAL", 194, WHITE)], (712, 140)),
}


def grade(img):
    """More contrast and colour, dark towards the edges."""
    f = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    f = np.clip((f - 0.5) * 1.14 + 0.5, 0, 1); grey = f.mean(2, keepdims=True); f = np.clip(grey + (f - grey) * 1.28, 0, 1)
    h, w = f.shape[:2]; y, x = np.mgrid[0:h, 0:w]
    f *= (1 - 0.34 * np.clip(((x / w - 0.5) ** 2 + (y / h - 0.5) ** 2) * 2, 0, 1))[..., None]
    return Image.fromarray((f * 255).astype(np.uint8))


def words(img, lines, at):
    layer, x, y = Image.new("RGBA", img.size), *at
    d = ImageDraw.Draw(layer)
    for text, size, colour in lines:
        font = ImageFont.truetype(str(FONT), size); axes = [a["maximum"] for a in font.get_variation_axes()]
        font.set_variation_by_axes([78, 900] if axes[0] <= 200 and axes[0] != 900 else [900, 78])
        top = d.textbbox((0, 0), text, font=font)[1]
        d.text((x, y - top), text, font=font, fill=colour, stroke_width=max(6, size // 22), stroke_fill=(8, 10, 16))
        y += d.textbbox((0, 0), text, font=font)[3] - top + size // 9
    shade = Image.new("RGBA", img.size, (4, 6, 12, 255)); shade.putalpha(layer.getchannel("A").filter(ImageFilter.GaussianBlur(26)).point(lambda a: int(a * 0.7)))
    return Image.alpha_composite(Image.alpha_composite(img.convert("RGBA"), shade), layer).convert("RGB")


if __name__ == "__main__":
    made = []
    for name, (lines, at) in COVERS.items():
        src = Image.open(IN / f"{name}.png").convert("RGB").resize((1280, 720), Image.LANCZOS)
        made.append(words(grade(src), lines, at)); made[-1].save(IN / f"cover-{name}.jpg", quality=93)
    sheet = Image.new("RGB", (1280, 720), (18, 18, 18))                             # as large pictures, and as small as a phone shows them
    for i, im in enumerate(made):
        sheet.paste(im.resize((640, 360)), (i % 2 * 640, i // 2 * 360)); sheet.paste(im.resize((168, 94), Image.LANCZOS), (700 + i * 180, 420))
    sheet.save(IN / "sheet.jpg", quality=90)
