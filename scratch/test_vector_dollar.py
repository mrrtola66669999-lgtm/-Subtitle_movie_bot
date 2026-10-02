from PIL import Image, ImageDraw, ImageFont

def draw_bold_dollar(draw: ImageDraw.ImageDraw, cx: int, cy: int, radius: int, color="white"):
    # Try loading bold true type font
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
        "arialbd.ttf",
        "arial.ttf",
        "C:\\Windows\\Fonts\\arialbd.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
    ]
    font = None
    for p in font_candidates:
        try:
            font = ImageFont.truetype(p, int(radius * 1.35))
            break
        except Exception:
            continue

    if font:
        bbox = draw.textbbox((0, 0), "$", font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.text((cx - w // 2 - bbox[0], cy - h // 2 - bbox[1]), "$", fill=color, font=font)
    else:
        # High quality vector dollar sign fallback
        stroke = max(4, radius // 7)
        r = int(radius * 0.45)
        h = int(radius * 0.75)
        # Vertical spine
        draw.line([(cx, cy - h), (cx, cy + h)], fill=color, width=stroke)
        # Upper 'S' curve
        draw.arc([cx - r, cy - h + stroke, cx + r, cy + stroke // 2], start=140, end=360, fill=color, width=stroke)
        # Lower 'S' curve
        draw.arc([cx - r, cy - stroke // 2, cx + r, cy + h - stroke], start=0, end=220, fill=color, width=stroke)

# Test on 80x80 circle
img = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
draw = ImageDraw.Draw(img)
draw.ellipse([10, 10, 90, 90], fill="black")
draw_bold_dollar(draw, 50, 50, 40, "white")
img.save("scratch/test_vector_dollar.png")
print("Saved scratch/test_vector_dollar.png successfully")
