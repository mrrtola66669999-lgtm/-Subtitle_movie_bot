import os
import math
import qrcode
from PIL import Image, ImageDraw, ImageFont

def create_khqr_card_bytes(qr_payload: str, merchant_name: str = "CHENDA TOLA", canvas_w: int = 580, canvas_h: int = 680) -> bytes:
    """
    Generates the authentic ABA' QR card optimized for Telegram
    so that Telegram displays it full-width with zero blur or letterboxing.
    """
    # 1. High quality QR code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=1,
    )
    qr.add_data(qr_payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    
    qr_size = 410
    qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)

    # 2. Official Bakong Red Star Emblem in center of QR
    center = qr_size // 2
    r_outer = 34
    r_inner = 30
    qr_draw = ImageDraw.Draw(qr_img)
    # Outer white ring
    qr_draw.ellipse([center - r_outer, center - r_outer, center + r_outer, center + r_outer], fill="white")
    # Red inner circle
    qr_draw.ellipse([center - r_inner, center - r_inner, center + r_inner, center + r_inner], fill="#E11B22")
    
    # 8-pointed star in white
    star_pts = []
    for i in range(16):
        angle = i * (math.pi / 8) - (math.pi / 2)
        r = 20 if i % 2 == 0 else 12
        star_pts.append((center + r * math.cos(angle), center + r * math.sin(angle)))
    qr_draw.polygon(star_pts, fill="#E11B22", outline="white", width=2)
    qr_draw.ellipse([center - 7, center - 7, center + 7, center + 7], fill="#E11B22", outline="white", width=2)

    # 3. Canvas setup
    img = Image.new("RGB", (canvas_w, canvas_h), "white")
    draw = ImageDraw.Draw(img)

    def load_font(size: int, bold: bool = True):
        font_paths = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "bold_font.ttf"),
            "fonts/bold_font.ttf",
            "C:\\Windows\\Fonts\\arialbd.ttf" if bold else "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
        ]
        for p in font_paths:
            try:
                if os.path.exists(p) or not os.path.isabs(p):
                    return ImageFont.truetype(p, size)
            except Exception:
                pass
        return ImageFont.load_default()

    # Top Title: ABA' QR
    title_y = 20
    font_aba = load_font(42, bold=True)
    font_quote = load_font(46, bold=True)
    
    w_aba = draw.textbbox((0, 0), "ABA", font=font_aba)[2] - draw.textbbox((0, 0), "ABA", font=font_aba)[0]
    w_q = draw.textbbox((0, 0), "'", font=font_quote)[2] - draw.textbbox((0, 0), "'", font=font_quote)[0]
    w_qr = draw.textbbox((0, 0), " QR", font=font_aba)[2] - draw.textbbox((0, 0), " QR", font=font_aba)[0]
    total_title_w = w_aba + w_q + w_qr
    title_start_x = (canvas_w - total_title_w) // 2

    aba_color = "#004B6E" # ABA signature navy
    draw.text((title_start_x, title_y), "ABA", fill=aba_color, font=font_aba)
    draw.text((title_start_x + w_aba + 2, title_y - 4), "'", fill="#E11B22", font=font_quote)
    draw.text((title_start_x + w_aba + w_q + 4, title_y), " QR", fill=aba_color, font=font_aba)

    # 4. White Card Body
    card_x = 18
    card_y = 75
    card_w = canvas_w - (card_x * 2)
    card_h = canvas_h - card_y - 16
    card_r = 24
    
    # Outer card border
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, fill="white", outline="#CBD5E1", width=2)

    # Top Red Banner inside card
    banner_h = 66
    banner = Image.new("RGBA", (card_w, banner_h + 15), (0, 0, 0, 0))
    banner_draw = ImageDraw.Draw(banner)
    banner_draw.rounded_rectangle([0, 0, card_w, banner_h + 15], radius=card_r, fill="#E11B22")
    # Slanted cut on the bottom right of red banner
    banner_draw.polygon([(card_w - 45, banner_h), (card_w, banner_h - 26), (card_w, banner_h + 15), (card_w - 45, banner_h + 15)], fill="white")
    img.paste(banner, (card_x, card_y), banner)

    # Re-draw outline top corners
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, outline="#CBD5E1", width=1)

    # KHQR Text in Banner
    font_khqr = load_font(32, bold=True)
    bbox_k = draw.textbbox((0, 0), "KHQR", font=font_khqr)
    kw = bbox_k[2] - bbox_k[0]
    draw.text((card_x + (card_w - kw) // 2, card_y + 16), "KHQR", fill="white", font=font_khqr)

    # Merchant Name
    name_y = card_y + banner_h + 18
    font_name = load_font(23, bold=True)
    draw.text((card_x + 24, name_y), merchant_name.upper(), fill="#0F172A", font=font_name)

    # Dashed Line Separator
    dash_y = name_y + 36
    for x in range(card_x + 15, card_x + card_w - 15, 10):
        draw.line([(x, dash_y), (x + 5, dash_y)], fill="#E2E8F0", width=2)

    # Paste QR Code (Centered)
    qr_x = (canvas_w - qr_size) // 2
    qr_y = dash_y + 12
    img.paste(qr_img, (qr_x, qr_y), qr_img)

    import io
    buf = io.BytesIO()
    img.save(buf, format="PNG", quality=95)
    return buf.getvalue()

if __name__ == "__main__":
    test_qr = "00020101021230510016abaakhppxxx@abaa01151251115012906360208ABA Bank52048999530384054040.015802KH59187XAI STORE by V.SO6003N/A630488D3"
    data = create_khqr_card_bytes(test_qr, merchant_name="CHENDA TOLA", canvas_w=580, canvas_h=680)
    with open("test_full_card3.png", "wb") as f:
        f.write(data)
    print("Saved test_full_card3.png")
