import io
import qrcode
from PIL import Image, ImageDraw, ImageFont

def create_khqr_image(qr_payload: str, price: float = 1.0) -> bytes:
    # 1. Create QR code with high error correction (to allow center logo)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(qr_payload)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    qr_size = 420
    qr_img = qr_img.resize((qr_size, qr_size), Image.Resampling.LANCZOS)

    # 2. Draw Center Dollar Logo on QR Code
    logo_radius = 36
    center_x = qr_size // 2
    center_y = qr_size // 2
    
    qr_draw = ImageDraw.Draw(qr_img)
    # White outline circle
    qr_draw.ellipse(
        [center_x - logo_radius - 4, center_y - logo_radius - 4, center_x + logo_radius + 4, center_y + logo_radius + 4],
        fill="white"
    )
    # Black inner circle
    qr_draw.ellipse(
        [center_x - logo_radius, center_y - logo_radius, center_x + logo_radius, center_y + logo_radius],
        fill="black"
    )
    # White $ text in center
    try:
        font_dollar = ImageFont.truetype("arial.ttf", 44)
    except Exception:
        font_dollar = ImageFont.load_default()
    
    # Calculate text position
    bbox = qr_draw.textbbox((0, 0), "$", font=font_dollar)
    w = bbox[2] - bbox[0]
    h = bbox[3] - bbox[1]
    qr_draw.text((center_x - w // 2 - bbox[0], center_y - h // 2 - bbox[1]), "$", fill="white", font=font_dollar)

    # 3. Create KHQR Card (Width: 540, Height: 680)
    card_w, card_h = 540, 660
    card = Image.new("RGBA", (card_w, card_h), (255, 255, 255, 0))
    card_draw = ImageDraw.Draw(card)

    # Rounded rectangle background
    corner_radius = 35
    card_draw.rounded_rectangle([0, 0, card_w, card_h], radius=corner_radius, fill="white", outline="#E5E7EB", width=2)

    # Top Red Banner
    banner_h = 120
    # Red header with rounded top corners
    header = Image.new("RGBA", (card_w, banner_h), (0, 0, 0, 0))
    header_draw = ImageDraw.Draw(header)
    # Red background with bottom-right decorative cut
    red_color = "#E11B22"
    header_draw.rounded_rectangle([0, 0, card_w, banner_h + 30], radius=corner_radius, fill=red_color)
    
    # Decorative slant on bottom right of red banner
    header_draw.polygon([(card_w - 60, banner_h), (card_w, banner_h - 40), (card_w, banner_h + 30), (card_w - 60, banner_h + 30)], fill="white")

    # Composite Header onto Card
    card.alpha_composite(header, (0, 0))
    
    # Re-draw outline
    card_draw.rounded_rectangle([0, 0, card_w, card_h], radius=corner_radius, outline="#D1D5DB", width=2)

    # Draw "KHQR" logo text in the header
    try:
        font_khqr = ImageFont.truetype("arialbd.ttf", 42)
    except Exception:
        font_khqr = ImageFont.load_default()
        
    khqr_text = "KHQR"
    bbox_k = card_draw.textbbox((0, 0), khqr_text, font=font_khqr)
    kw = bbox_k[2] - bbox_k[0]
    kh = bbox_k[3] - bbox_k[1]
    card_draw.text(((card_w - kw) // 2, 40), khqr_text, fill="white", font=font_khqr)

    # 4. Paste QR Code onto Card Center
    qr_pos_x = (card_w - qr_size) // 2
    qr_pos_y = banner_h + 45
    card.alpha_composite(qr_img, (qr_pos_x, qr_pos_y))

    # Convert to RGB and return PNG bytes
    final_img = Image.new("RGB", (card_w, card_h), "white")
    final_img.paste(card, (0, 0), card)
    
    buf = io.BytesIO()
    final_img.save(buf, format="PNG", quality=95)
    return buf.getvalue()

# Test generation
payload = "00020101021229200016tola_chenda@bkrt520459995303840540115802KH5912ចិន្តា​ តុលា6010Phnom Penh62670312??????? ????02090814783230119INV-1788346011000490711Terminal 01993400131788346011858011317884324118586304D735"
png_data = create_khqr_image(payload, 1.0)
with open("scratch/rendered_khqr_card.png", "wb") as f:
    f.write(png_data)
print("Saved scratch/rendered_khqr_card.png successfully, size:", len(png_data))
