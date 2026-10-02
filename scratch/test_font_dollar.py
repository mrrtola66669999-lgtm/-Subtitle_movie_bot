import os
import io
from PIL import Image, ImageDraw, ImageFont

def get_bold_font(size: int):
    font_candidates = [
        "arialbd.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ]
    for path in font_candidates:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            continue
    return ImageFont.load_default()

def draw_custom_dollar(draw: ImageDraw.ImageDraw, cx: int, cy: int, size: int, color="white"):
    font = get_bold_font(size)
    # Check if load_default was used (which doesn't scale)
    bbox = draw.textbbox((0, 0), "$", font=font)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    if w < size // 2: # default font was returned, draw vector dollar sign
        stroke = max(3, size // 10)
        r = size // 3
        # Draw vertical line
        draw.line([(cx, cy - size // 2), (cx, cy + size // 2)], fill=color, width=stroke)
        # Top arc of S
        draw.arc([cx - r, cy - size // 2 + stroke, cx + r, cy], start=180, end=0, fill=color, width=stroke)
        # Bottom arc of S
        draw.arc([cx - r, cy, cx + r, cy + size // 2 - stroke], start=0, end=180, fill=color, width=stroke)
        # Middle connecting line
        draw.line([(cx - r + stroke, cy - stroke), (cx + r - stroke, cy + stroke)], fill=color, width=stroke)
    else:
        draw.text((cx - w // 2 - bbox[0], cy - h // 2 - bbox[1]), "$", fill=color, font=font)

# Test drawing
img = Image.new("RGBA", (100, 100), "black")
draw = ImageDraw.Draw(img)
draw_custom_dollar(draw, 50, 50, 48, "white")
img.save("scratch/test_dollar.png")
print("Saved scratch/test_dollar.png successfully")
