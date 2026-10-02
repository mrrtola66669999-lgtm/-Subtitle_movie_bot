import io
import os
import math
import qrcode
from PIL import Image, ImageDraw, ImageFont

def render_aba_qr_card(qr_payload: str, merchant_name: str = "TOLA CHENDA") -> bytes:
    # 1. Generate high quality QR code
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    qr_size = 390
    qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)

    # 2. Draw official Bakong Red Star Emblem in center of QR
    center = qr_size // 2
    r_outer = 30
    r_inner = 26
    qr_draw = ImageDraw.Draw(qr_img)
    
    # White background circle
    qr_draw.ellipse([center - r_outer, center - r_outer, center + r_outer, center + r_outer], fill="white")
    # Red background circle
    qr_draw.ellipse([center - r_inner, center - r_inner, center + r_inner, center + r_inner], fill="#E11B22")
    
    # 8-pointed star in white
    star_pts = []
    for i in range(16):
        angle = i * (math.pi / 8) - (math.pi / 2)
        r = 17 if i % 2 == 0 else 10
        star_pts.append((center + r * math.cos(angle), center + r * math.sin(angle)))
    qr_draw.polygon(star_pts, fill="#E11B22", outline="white", width=2)
    # Inner small red circle with white border
    qr_draw.ellipse([center - 6, center - 6, center + 6, center + 6], fill="#E11B22", outline="white", width=2)

    # 3. Canvas setup
    canvas_w, canvas_h = 540, 750
    img = Image.new("RGBA", (canvas_w, canvas_h), "#F7F8FA")
    draw = ImageDraw.Draw(img)

    def load_font(size: int, bold: bool = True):
        font_paths = [
            "C:\\Windows\\Fonts\\arialbd.ttf" if bold else "C:\\Windows\\Fonts\\arial.ttf",
            "C:\\Windows\\Fonts\\segoeuib.ttf" if bold else "C:\\Windows\\Fonts\\segoeui.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"
        ]
        for p in font_paths:
            if os.path.exists(p):
                try: return ImageFont.truetype(p, size)
                except Exception: pass
        return ImageFont.load_default()

    # Top Title: ABA' QR
    title_y = 28
    font_aba = load_font(42, bold=True)
    font_quote = load_font(46, bold=True)
    
    w_aba = draw.textbbox((0, 0), "ABA", font=font_aba)[2] - draw.textbbox((0, 0), "ABA", font=font_aba)[0]
    w_q = draw.textbbox((0, 0), "'", font=font_quote)[2] - draw.textbbox((0, 0), "'", font=font_quote)[0]
    w_qr = draw.textbbox((0, 0), " QR", font=font_aba)[2] - draw.textbbox((0, 0), " QR", font=font_aba)[0]
    total_title_w = w_aba + w_q + w_qr
    title_start_x = (canvas_w - total_title_w) // 2

    aba_color = "#004B6E" # ABA Signature Teal/Blue
    draw.text((title_start_x, title_y), "ABA", fill=aba_color, font=font_aba)
    draw.text((title_start_x + w_aba + 2, title_y - 4), "'", fill="#E11B22", font=font_quote)
    draw.text((title_start_x + w_aba + w_q + 4, title_y), " QR", fill=aba_color, font=font_aba)

    # 4. White Card Body
    card_x, card_y = 40, 95
    card_w, card_h = 460, 615
    card_r = 30
    
    # Draw card body
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, fill="white", outline="#E2E8F0", width=2)

    # Top Red Banner inside card
    banner_h = 75
    banner = Image.new("RGBA", (card_w, banner_h + 20), (0, 0, 0, 0))
    banner_draw = ImageDraw.Draw(banner)
    banner_draw.rounded_rectangle([0, 0, card_w, banner_h + 20], radius=card_r, fill="#E11B22")
    # Slanted cut on the bottom right of red banner
    banner_draw.polygon([(card_w - 45, banner_h), (card_w, banner_h - 28), (card_w, banner_h + 20), (card_w - 45, banner_h + 20)], fill="white")
    img.alpha_composite(banner, (card_x, card_y))

    # Re-draw card outline top corners cleanly
    draw.rounded_rectangle([card_x, card_y, card_x + card_w, card_y + card_h], radius=card_r, outline="#CBD5E1", width=1)

    # KHQR Text in Banner
    font_khqr = load_font(34, bold=True)
    bbox_k = draw.textbbox((0, 0), "KHQR", font=font_khqr)
    kw = bbox_k[2] - bbox_k[0]
    draw.text((card_x + (card_w - kw) // 2, card_y + 20), "KHQR", fill="white", font=font_khqr)

    # Merchant Name
    font_name = load_font(24, bold=True)
    draw.text((card_x + 30, card_y + banner_h + 22), merchant_name.upper(), fill="#0F172A", font=font_name)

    # Dashed Line Separator
    dash_y = card_y + banner_h + 62
    for x in range(card_x + 15, card_x + card_w - 15, 10):
        draw.line([(x, dash_y), (x + 5, dash_y)], fill="#CBD5E1", width=2)

    # Paste QR Code
    qr_x = card_x + (card_w - qr_size) // 2
    qr_y = dash_y + 16
    img.alpha_composite(qr_img, (qr_x, qr_y))

    # Convert to RGB and return bytes
    final_img = Image.new("RGB", (canvas_w, canvas_h), "#F7F8FA")
    final_img.paste(img, (0, 0), img)
    buf = io.BytesIO()
    final_img.save(buf, format="PNG", quality=95)
    return buf.getvalue()

if __name__ == "__main__":
    b = render_aba_qr_card("00020101021230510016abaakhppxxx@abaa01151260929160700130208ABA Bank52048999530384054043.995802KH5911CHENDA TOLA6003N/A625568510010PAYWAY@ABA0115534239-2928386802090425582220301199670013179077977365701131793371773657672100170013F1BF016411FDA6804PLIK6304A820", "TOLA CHENDA")
    with open("test_aba_card_output.png", "wb") as f:
        f.write(b)
    print("Updated test_aba_card_output.png successfully!")
