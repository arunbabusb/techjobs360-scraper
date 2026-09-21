import io
import math
import os
import urllib.request
from PIL import Image, ImageDraw, ImageFont, ImageFilter

def fetch_company_logo(domain: str, target_size: int = 120) -> Image.Image | None:
    urls = [
        f"https://unavatar.io/{domain}",
        f"https://www.google.com/s2/favicons?domain={domain}&sz=256",
        f"https://logo.clearbit.com/{domain}"
    ]
    for u in urls:
        try:
            req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = resp.read()
                raw = Image.open(io.BytesIO(data)).convert("RGBA")
                
                # Check if it's not a generic blank or tiny 1x1
                if raw.width < 16 or raw.height < 16:
                    continue
                
                # Scale preserving aspect ratio
                ratio = min(target_size / raw.width, target_size / raw.height)
                new_w = max(1, int(raw.width * ratio))
                new_h = max(1, int(raw.height * ratio))
                resized = raw.resize((new_w, new_h), Image.Resampling.LANCZOS)
                return resized
        except Exception:
            continue
    return None

def draw_squircle(draw: ImageDraw.ImageDraw, xy: tuple, radius: int, fill, outline=None, width=1):
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=width)

def generate_card(
    company_name: str,
    domain: str,
    role_title: str,
    brand_color_primary: tuple,  # (R, G, B)
    brand_color_secondary: tuple,
    output_path: str
):
    W, H = 1200, 675
    card = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    
    # 1. Premium Background: Subtle elegant gradient from crisp white to very soft slate (#FFFFFF -> #F1F5F9)
    base = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    draw_base = ImageDraw.Draw(base)
    for y in range(H):
        t = y / H
        # Soft transition to slate-100
        r = int(255 * (1 - t) + 241 * t)
        g = int(255 * (1 - t) + 245 * t)
        b = int(255 * (1 - t) + 249 * t)
        draw_base.line([(0, y), (W, y)], fill=(r, g, b, 255))
    
    card = Image.alpha_composite(card, base)

    # 2. Ambient Brand Glow (top-right subtle radial aura for high-end aesthetic)
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    gx, gy = W - 150, 100
    for rad in range(350, 0, -10):
        alpha = int(14 * (1 - rad / 350))
        glow_draw.ellipse(
            [(gx - rad, gy - rad), (gx + rad, gy + rad)],
            fill=(brand_color_primary[0], brand_color_primary[1], brand_color_primary[2], alpha)
        )
    card = Image.alpha_composite(card, glow)

    # 3. Decorative subtle top accent bar (official brand color)
    accent_bar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    accent_draw = ImageDraw.Draw(accent_bar)
    for x in range(W):
        t = x / W
        r = int(brand_color_primary[0] * (1 - t) + brand_color_secondary[0] * t)
        g = int(brand_color_primary[1] * (1 - t) + brand_color_secondary[1] * t)
        b = int(brand_color_primary[2] * (1 - t) + brand_color_secondary[2] * t)
        accent_draw.line([(x, 0), (x, 7)], fill=(r, g, b, 255))
    card = Image.alpha_composite(card, accent_bar)

    # 4. Drop Shadow for the Main White Card Container
    shadow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow_layer)
    card_x0, card_y0, card_x1, card_y1 = 80, 80, W - 80, H - 80
    shadow_draw.rounded_rectangle(
        [(card_x0 + 4, card_y0 + 12), (card_x1 - 4, card_y1 + 12)],
        radius=28,
        fill=(15, 23, 42, 22)
    )
    shadow_layer = shadow_layer.filter(ImageFilter.GaussianBlur(14))
    card = Image.alpha_composite(card, shadow_layer)

    # 5. Elevated Main Inner Container
    content_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    content_draw = ImageDraw.Draw(content_layer)
    # Crisp white interior with subtle 1px border
    content_draw.rounded_rectangle(
        [(card_x0, card_y0), (card_x1, card_y1)],
        radius=28,
        fill=(255, 255, 255, 255),
        outline=(226, 232, 240, 255),
        width=2
    )

    # Fonts
    font_path_bold = "C:/Windows/Fonts/segoeuib.ttf"
    font_path_regular = "C:/Windows/Fonts/segoeui.ttf"
    if not os.path.exists(font_path_bold):
        font_path_bold = "C:/Windows/Fonts/arialbd.ttf"
        font_path_regular = "C:/Windows/Fonts/arial.ttf"

    font_badge = ImageFont.truetype(font_path_bold, 18)
    font_company = ImageFont.truetype(font_path_bold, 52)
    font_role = ImageFont.truetype(font_path_bold, 32)
    font_footer = ImageFont.truetype(font_path_regular, 20)
    font_initials = ImageFont.truetype(font_path_bold, 60)

    # 6. Verified Hiring Status Pill
    badge_text = "VERIFIED DIRECT TECH DRIVE 2026"
    badge_x, badge_y = card_x0 + 50, card_y0 + 50
    badge_w, badge_h = 350, 36
    content_draw.rounded_rectangle(
        [(badge_x, badge_y), (badge_x + badge_w, badge_y + badge_h)],
        radius=18,
        fill=(240, 253, 244, 255),  # Emerald-50
        outline=(187, 247, 208, 255), # Emerald-200
        width=1
    )
    # Small verified green dot
    content_draw.ellipse([(badge_x + 16, badge_y + 13), (badge_x + 26, badge_y + 23)], fill=(22, 163, 74, 255))
    content_draw.text((badge_x + 36, badge_y + 8), badge_text, font=font_badge, fill=(22, 101, 52, 255))

    # 7. Hero Logo Squircle Box
    sq_size = 170
    sq_x = card_x0 + 50
    sq_y = card_y0 + 120
    
    # Shadow under squircle
    sq_shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sq_shadow_draw = ImageDraw.Draw(sq_shadow)
    sq_shadow_draw.rounded_rectangle(
        [(sq_x + 2, sq_y + 6), (sq_x + sq_size - 2, sq_y + sq_size + 6)],
        radius=24,
        fill=(15, 23, 42, 20)
    )
    sq_shadow = sq_shadow.filter(ImageFilter.GaussianBlur(10))
    card = Image.alpha_composite(card, sq_shadow)

    # Draw squircle
    content_draw.rounded_rectangle(
        [(sq_x, sq_y), (sq_x + sq_size, sq_y + sq_size)],
        radius=24,
        fill=(255, 255, 255, 255),
        outline=(226, 232, 240, 255),
        width=2
    )

    # Fetch official logo
    logo_img = fetch_company_logo(domain, target_size=110)
    card = Image.alpha_composite(card, content_layer)

    if logo_img:
        # Paste official logo centered
        lw, lh = logo_img.size
        lx = sq_x + (sq_size - lw) // 2
        ly = sq_y + (sq_size - lh) // 2
        card.paste(logo_img, (lx, ly), logo_img)
    else:
        # High-end fallback: Elegant brand gradient with white initials (NOT neon on black!)
        initials_img = Image.new("RGBA", (sq_size - 8, sq_size - 8), (0, 0, 0, 0))
        init_draw = ImageDraw.Draw(initials_img)
        for y in range(sq_size - 8):
            t = y / (sq_size - 8)
            r = int(brand_color_primary[0] * (1 - t) + brand_color_secondary[0] * t)
            g = int(brand_color_primary[1] * (1 - t) + brand_color_secondary[1] * t)
            b = int(brand_color_primary[2] * (1 - t) + brand_color_secondary[2] * t)
            init_draw.line([(0, y), (sq_size - 8, y)], fill=(r, g, b, 255))
        
        words = company_name.split()
        initials = "".join([w[0].upper() for w in words[:2]]) if len(words) >= 2 else company_name[:2].upper()
        bbox = init_draw.textbbox((0, 0), initials, font=font_initials)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (sq_size - 8 - tw) // 2
        ty = (sq_size - 8 - th) // 2 - 6
        init_draw.text((tx, ty), initials, font=font_initials, fill=(255, 255, 255, 255))
        
        mask = Image.new("L", (sq_size - 8, sq_size - 8), 0)
        mask_draw = ImageDraw.Draw(mask)
        mask_draw.rounded_rectangle([(0, 0), (sq_size - 8, sq_size - 8)], radius=20, fill=255)
        card.paste(initials_img, (sq_x + 4, sq_y + 4), mask)

    # 8. Text Information & Typography
    text_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    text_draw = ImageDraw.Draw(text_layer)
    text_x = sq_x + sq_size + 40
    
    # Company Name
    text_draw.text((text_x, sq_y + 8), company_name, font=font_company, fill=(15, 23, 42, 255))
    
    # Role Title / Opportunity
    role_display = role_title
    if len(role_display) > 38:
        role_display = role_display[:36].strip() + "..."
    text_draw.text((text_x, sq_y + 80), role_display, font=font_role, fill=(71, 85, 105, 255))

    # Metadata Pills
    pills_y = sq_y + 140
    px = text_x
    for pill in ["Pan-India / Remote", "Full Time Role", "Tier-1 Tech Package"]:
        bbox = text_draw.textbbox((0, 0), pill, font=font_badge)
        pw = (bbox[2] - bbox[0]) + 34
        ph = 32
        text_draw.rounded_rectangle([(px, pills_y), (px + pw, pills_y + ph)], radius=16, fill=(241, 245, 249, 255), outline=(226, 232, 240, 255), width=1)
        # Small subtle dot
        text_draw.ellipse([(px + 12, pills_y + 13), (px + 18, pills_y + 19)], fill=(100, 116, 139, 255))
        text_draw.text((px + 26, pills_y + 6), pill, font=font_badge, fill=(51, 65, 85, 255))
        px += pw + 12

    # Bottom Divider & Brand Attribution
    div_y = card_y1 - 65
    text_draw.line([(card_x0 + 50, div_y), (card_x1 - 50, div_y)], fill=(241, 245, 249, 255), width=2)
    
    # Platform badge
    text_draw.text((card_x0 + 50, div_y + 20), "TECHJOBS360.COM", font=font_footer, fill=(37, 99, 235, 255))
    text_draw.text((card_x0 + 250, div_y + 20), "•  India's Curated Tech Careers & Engineering Drives", font=font_footer, fill=(148, 163, 184, 255))

    # "Apply via TechJobs360" CTA pill on bottom right
    cta_w, cta_h = 220, 36
    cta_x = card_x1 - 50 - cta_w
    cta_y = div_y + 14
    text_draw.rounded_rectangle([(cta_x, cta_y), (cta_x + cta_w, cta_y + cta_h)], radius=18, fill=(37, 99, 235, 255))
    text_draw.text((cta_x + 28, cta_y + 8), "Direct Apply Online →", font=font_badge, fill=(255, 255, 255, 255))

    card = Image.alpha_composite(card, text_layer)
    card.convert("RGB").save(output_path, "JPEG", quality=95)
    print(f"Generated benchmarked card: {output_path}")

if __name__ == "__main__":
    targets = [
        ("Pure Storage", "purestorage.com", "Salesforce Developer", (255, 91, 36), (234, 88, 12), "card_pure_storage.jpg"),
        ("Rubrik", "rubrik.com", "Manager, Customer Success", (0, 163, 137), (0, 212, 178), "card_rubrik.jpg"),
        ("Datadog", "datadoghq.com", "Senior Partner Manager", (99, 44, 166), (126, 58, 242), "card_datadog.jpg"),
        ("Stripe", "stripe.com", "Operations Manager", (99, 91, 255), (79, 70, 229), "card_stripe.jpg"),
        ("Okta", "okta.com", "Senior Software Engineer in Test", (0, 41, 122), (0, 125, 193), "card_okta.jpg"),
        ("Coinbase", "coinbase.com", "Staff Software Engineer, Security", (0, 82, 255), (37, 99, 235), "card_coinbase.jpg"),
        ("InMobi", "inmobi.com", "Research & Thought Leadership", (235, 30, 85), (200, 20, 70), "card_inmobi.jpg")
    ]
    for comp, dom, role, col1, col2, out in targets:
        generate_card(comp, dom, role, col1, col2, out)
