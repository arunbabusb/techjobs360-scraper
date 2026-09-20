import io
import math
import os
import re
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1200, 675

BRAND_REGISTRY = {
    "coinbase": {
        "name": "Coinbase",
        "domain": "coinbase.com",
        "color1": (0, 82, 255),
        "color2": (37, 99, 235),
        "letters": "CB",
        "prefer": "logo"
    },
    "rubrik": {
        "name": "Rubrik",
        "domain": "rubrik.com",
        "color1": (0, 163, 137),
        "color2": (0, 212, 178),
        "letters": "RB",
        "prefer": "logo"
    },
    "pure storage": {
        "name": "Pure Storage",
        "domain": "purestorage.com",
        "color1": (255, 91, 36),
        "color2": (234, 88, 12),
        "letters": "PS",
        "prefer": "letters"  # Pure Storage favicon is only 48px, so letters look much sharper!
    },
    "datadog": {
        "name": "Datadog",
        "domain": "datadoghq.com",
        "color1": (99, 44, 166),
        "color2": (126, 58, 242),
        "letters": "DD",
        "prefer": "logo"
    },
    "stripe": {
        "name": "Stripe",
        "domain": "stripe.com",
        "color1": (99, 91, 255),
        "color2": (79, 70, 229),
        "letters": "ST",
        "prefer": "logo"
    },
    "okta": {
        "name": "Okta",
        "domain": "okta.com",
        "color1": (0, 41, 122),
        "color2": (0, 125, 193),
        "letters": "OK",
        "prefer": "letters"
    },
    "inmobi": {
        "name": "InMobi",
        "domain": "inmobi.com",
        "color1": (235, 30, 85),
        "color2": (200, 20, 70),
        "letters": "IM",
        "prefer": "logo"
    },
    "groww": {
        "name": "Groww",
        "domain": "groww.in",
        "color1": (0, 208, 156),
        "color2": (0, 170, 120),
        "letters": "GW",
        "prefer": "letters"
    },
    "google": {
        "name": "Google",
        "domain": "google.com",
        "color1": (66, 133, 244),
        "color2": (234, 67, 53),
        "letters": "GO",
        "prefer": "logo"
    },
    "amazon": {
        "name": "Amazon",
        "domain": "amazon.com",
        "color1": (255, 153, 0),
        "color2": (35, 47, 62),
        "letters": "AM",
        "prefer": "logo"
    },
    "microsoft": {
        "name": "Microsoft",
        "domain": "microsoft.com",
        "color1": (0, 164, 239),
        "color2": (127, 186, 0),
        "letters": "MS",
        "prefer": "logo"
    },
    "tcs": {
        "name": "TCS",
        "domain": "tcs.com",
        "color1": (0, 31, 63),
        "color2": (37, 99, 235),
        "letters": "TC",
        "prefer": "letters"
    },
    "infosys": {
        "name": "Infosys",
        "domain": "infosys.com",
        "color1": (0, 124, 195),
        "color2": (0, 90, 150),
        "letters": "IN",
        "prefer": "letters"
    },
    "wipro": {
        "name": "Wipro",
        "domain": "wipro.com",
        "color1": (235, 94, 40),
        "color2": (88, 47, 137),
        "letters": "WI",
        "prefer": "letters"
    },
    "flexport": {
        "name": "Flexport",
        "domain": "flexport.com",
        "color1": (0, 43, 73),
        "color2": (0, 102, 204),
        "letters": "FP",
        "prefer": "letters"
    },
    "sumo logic": {
        "name": "Sumo Logic",
        "domain": "sumologic.com",
        "color1": (0, 0, 255),
        "color2": (0, 200, 255),
        "letters": "SL",
        "prefer": "letters"
    }
}

def resolve_brand(company_name: str) -> dict:
    c_clean = re.sub(r'[^\w\s]', '', company_name).strip()
    c_lower = c_clean.lower()
    
    for key, cfg in BRAND_REGISTRY.items():
        if key in c_lower:
            return cfg
            
    words = c_clean.split()
    letters = "".join([w[0].upper() for w in words[:2]]) if len(words) >= 2 else c_clean[:2].upper()
    return {
        "name": c_clean,
        "domain": f"{c_clean.lower().replace(' ', '')}.com",
        "color1": (37, 99, 235),
        "color2": (30, 64, 175),
        "letters": letters,
        "prefer": "auto"
    }

def get_fonts():
    font_bold = "C:/Windows/Fonts/segoeuib.ttf"
    font_reg = "C:/Windows/Fonts/segoeui.ttf"
    if not os.path.exists(font_bold):
        font_bold = "C:/Windows/Fonts/arialbd.ttf"
        font_reg = "C:/Windows/Fonts/arial.ttf"
    return {
        "lettermark": ImageFont.truetype(font_bold, 92),
        "company": ImageFont.truetype(font_bold, 44),
        "subtitle": ImageFont.truetype(font_bold, 17),
        "pill": ImageFont.truetype(font_bold, 18),
        "watermark": ImageFont.truetype(font_reg, 15)
    }

def fetch_official_logo(domain: str, target_size: int = 140) -> Image.Image | None:
    sources = [
        f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
        f"https://unavatar.io/{domain}",
        f"https://icon.horse/icon/{domain}"
    ]
    for u in sources:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=5) as res:
                data = res.read()
                img = Image.open(io.BytesIO(data)).convert("RGBA")
                # Only accept high quality (at least 64px) to prevent pixelated/blurry logos
                if img.width >= 64 and img.height >= 64:
                    ratio = min(target_size / img.width, target_size / img.height)
                    new_w = max(1, int(img.width * ratio))
                    new_h = max(1, int(img.height * ratio))
                    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
                    return resized
        except Exception:
            continue
    return None

def generate_discover_brand_card(
    company_name: str,
    domain: str = None,
    brand_color_primary: tuple = None,
    brand_color_secondary: tuple = None,
    mode: str = "auto",
    custom_letters: str = None,
    output_path: str = "discover_brand.jpg"
) -> str:
    brand_info = resolve_brand(company_name)
    company_name = brand_info["name"]
    domain = domain or brand_info["domain"]
    col1 = brand_color_primary or brand_info["color1"]
    col2 = brand_color_secondary or brand_info["color2"]
    preferred_mode = mode if mode != "auto" else brand_info.get("prefer", "auto")
    letters = custom_letters or brand_info["letters"]

    fonts = get_fonts()
    
    # 1. Base Canvas - Luxury Deep Tech Dark Canvas (#0B0F19 -> #111827)
    card = Image.new("RGBA", (W, H), (11, 15, 25, 255))
    draw = ImageDraw.Draw(card)
    
    # Vertical gradient background
    for y in range(H):
        t = y / H
        r = int(11 * (1 - t) + 17 * t)
        g = int(15 * (1 - t) + 24 * t)
        b = int(25 * (1 - t) + 39 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # 2. Ambient Radial Glow behind the central emblem (using brand color)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    cx, cy = W // 2, 220
    for rad in range(320, 0, -12):
        alpha = int(28 * (1 - rad / 320))
        glow_draw.ellipse(
            [(cx - rad, cy - rad), (cx + rad, cy + rad)],
            fill=(col1[0], col1[1], col1[2], alpha)
        )
    card = Image.alpha_composite(card, glow)

    # 3. Outer Rounded Framing Border
    border_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    border_draw = ImageDraw.Draw(border_layer)
    border_draw.rounded_rectangle(
        [(24, 24), (W - 24, H - 24)],
        radius=28,
        outline=(30, 41, 59, 180),
        width=2
    )
    border_draw.rounded_rectangle(
        [(30, 30), (W - 30, H - 30)],
        radius=24,
        outline=(255, 255, 255, 10),
        width=1
    )
    card = Image.alpha_composite(card, border_layer)

    # 4. Central Emblem: Squircle Box (Centered in safe zone)
    sq_size = 200
    sq_x = (W - sq_size) // 2
    sq_y = 120

    # Squircle Drop Shadow
    sq_shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sq_shadow_draw = ImageDraw.Draw(sq_shadow)
    sq_shadow_draw.rounded_rectangle(
        [(sq_x - 4, sq_y + 8), (sq_x + sq_size + 4, sq_y + sq_size + 16)],
        radius=46,
        fill=(0, 0, 0, 140)
    )
    sq_shadow = sq_shadow.filter(ImageFilter.GaussianBlur(14))
    card = Image.alpha_composite(card, sq_shadow)

    official_logo = None
    if preferred_mode in ["logo", "auto"]:
        official_logo = fetch_official_logo(domain, target_size=140)

    use_official = (preferred_mode == "logo" and official_logo) or (preferred_mode == "auto" and official_logo is not None)

    emblem_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    emblem_draw = ImageDraw.Draw(emblem_layer)

    if use_official and official_logo:
        # Crisp White container for official brand logo
        emblem_draw.rounded_rectangle(
            [(sq_x, sq_y), (sq_x + sq_size, sq_y + sq_size)],
            radius=44,
            fill=(255, 255, 255, 255),
            outline=(255, 255, 255, 220),
            width=2
        )
        card = Image.alpha_composite(card, emblem_layer)
        lw, lh = official_logo.size
        lx = sq_x + (sq_size - lw) // 2
        ly = sq_y + (sq_size - lh) // 2
        card.paste(official_logo, (lx, ly), official_logo)
    else:
        # Signature Monogram / Lettermark in Brand Color
        squircle_img = Image.new("RGBA", (sq_size, sq_size), (0, 0, 0, 0))
        sq_img_draw = ImageDraw.Draw(squircle_img)
        
        for y in range(sq_size):
            t = y / sq_size
            r = int(col1[0] * (1 - t) + col2[0] * t)
            g = int(col1[1] * (1 - t) + col2[1] * t)
            b = int(col1[2] * (1 - t) + col2[2] * t)
            sq_img_draw.line([(0, y), (sq_size, y)], fill=(r, g, b, 255))
            
        mask = Image.new("L", (sq_size, sq_size), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([(0, 0), (sq_size, sq_size)], radius=44, fill=255)
        
        # White border around squircle
        emblem_draw.rounded_rectangle(
            [(sq_x - 2, sq_y - 2), (sq_x + sq_size + 2, sq_y + sq_size + 2)],
            radius=46,
            outline=(255, 255, 255, 240),
            width=3
        )
        card = Image.alpha_composite(card, emblem_layer)
        card.paste(squircle_img, (sq_x, sq_y), mask)

        # Draw Letters
        text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        t_draw = ImageDraw.Draw(text_layer)
        bbox = t_draw.textbbox((0, 0), letters, font=fonts["lettermark"])
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = sq_x + (sq_size - tw) // 2 - bbox[0]
        ty = sq_y + (sq_size - th) // 2 - bbox[1] - 4
        
        t_draw.text((tx + 2, ty + 3), letters, font=fonts["lettermark"], fill=(0, 0, 0, 100))
        t_draw.text((tx, ty), letters, font=fonts["lettermark"], fill=(255, 255, 255, 255))
        card = Image.alpha_composite(card, text_layer)

    # 5. Centered Typography Below the Emblem
    text_elements = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_elements)

    # Company Name
    comp_bbox = td.textbbox((0, 0), company_name, font=fonts["company"])
    cw = comp_bbox[2] - comp_bbox[0]
    cx_pos = (W - cw) // 2
    cy_pos = sq_y + sq_size + 24
    td.text((cx_pos, cy_pos), company_name, font=fonts["company"], fill=(255, 255, 255, 255))

    # Subtitle: "OFFICIAL TECH OPENING"
    sub_text = "OFFICIAL TECH OPENING"
    sub_bbox = td.textbbox((0, 0), sub_text, font=fonts["subtitle"])
    sw = sub_bbox[2] - sub_bbox[0]
    sx_pos = (W - sw) // 2
    sy_pos = cy_pos + 56
    td.text((sx_pos, sy_pos), sub_text, font=fonts["subtitle"], fill=(156, 163, 175, 255))

    # Verification Pill: "VERIFIED ON TECHJOBS360"
    pill_text = "VERIFIED ON TECHJOBS360"
    pill_bbox = td.textbbox((0, 0), pill_text, font=fonts["pill"])
    pw = pill_bbox[2] - pill_bbox[0] + 44
    ph = 42
    px_pos = (W - pw) // 2
    py_pos = sy_pos + 38
    
    td.rounded_rectangle(
        [(px_pos, py_pos), (px_pos + pw, py_pos + ph)],
        radius=21,
        fill=(15, 23, 42, 230),
        outline=(col1[0], col1[1], col1[2], 220),
        width=2
    )
    ptx = px_pos + 22
    pty = py_pos + 10
    td.text((ptx, pty), pill_text, font=fonts["pill"], fill=(56, 189, 248, 255))

    # 6. Subtle watermark at very bottom
    wm_text = "techjobs360.com  •  Direct Engineering Careers"
    wm_bbox = td.textbbox((0, 0), wm_text, font=fonts["watermark"])
    wm_w = wm_bbox[2] - wm_bbox[0]
    td.text(((W - wm_w) // 2, H - 42), wm_text, font=fonts["watermark"], fill=(75, 85, 99, 180))

    card = Image.alpha_composite(card, text_elements)

    card.convert("RGB").save(output_path, "JPEG", quality=95)
    return output_path
