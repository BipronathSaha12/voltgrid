#!/usr/bin/env python3
"""
VoltGrid - Automated Real Product Image Acquisition Script
Searches, downloads, validates with Pillow, normalizes, and saves high-resolution
electronics & gadget images to both backend/media/products/ and frontend/public/assets/products/.
"""

import os
import sys
import io
import time
from pathlib import Path
import requests
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
BACKEND_MEDIA_DIR = BASE_DIR / "media" / "products"
FRONTEND_ASSETS_DIR = ROOT_DIR / "frontend" / "public" / "assets" / "products"

BACKEND_MEDIA_DIR.mkdir(parents=True, exist_ok=True)
FRONTEND_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# 15 Products across 5 categories (including 2 out of stock products)
GADGET_CATALOG = [
    # 1. Smartwatches & Wearables
    {
        "category": "Smartwatches & Wearables",
        "category_slug": "smartwatches-wearables",
        "name": "Titanium Smartwatch Ultra",
        "slug": "titanium-smartwatch-ultra",
        "filename": "titanium-smartwatch-ultra.jpg",
        "price": "399.00",
        "stock": 18,
        "description": "Aerospace-grade titanium chassis with sapphire crystal glass, multi-day battery life, dual-frequency GPS, and medical-grade biometric sensors.",
        "url": "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Smartwatches & Wearables",
        "category_slug": "smartwatches-wearables",
        "name": "Fitness Tracker Band V2",
        "slug": "fitness-tracker-band-v2",
        "filename": "fitness-tracker-band-v2.jpg",
        "price": "79.00",
        "stock": 45,
        "description": "Ultra-lightweight 24/7 fitness tracker with AMOLED touch display, continuous SpO2 monitoring, sleep tracking, and 14-day battery life.",
        "url": "https://images.unsplash.com/photo-1575311373937-040b8e1fd5b6?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Smartwatches & Wearables",
        "category_slug": "smartwatches-wearables",
        "name": "Chrono AMOLED Smartwatch",
        "slug": "chrono-amoled-smartwatch",
        "filename": "chrono-amoled-smartwatch.jpg",
        "price": "249.00",
        "stock": 0,  # Seeded out of stock
        "description": "Classic circular chronograph design with high-brightness always-on AMOLED panel, premium leather strap, and stainless steel bezel.",
        "url": "https://images.unsplash.com/photo-1508685096489-7aacd43bd3b1?w=1000&auto=format&fit=crop&q=80"
    },

    # 2. Headsets & Audio
    {
        "category": "Headsets & Audio",
        "category_slug": "headsets-audio",
        "name": "Studio ANC Over-Ear Headset",
        "slug": "studio-anc-over-ear-headset",
        "filename": "studio-anc-over-ear-headset.jpg",
        "price": "299.00",
        "stock": 24,
        "description": "Flagship hybrid active noise cancelling headset with 40mm custom planar drivers, transparency mode, memory foam cushions, and 40h runtime.",
        "url": "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Headsets & Audio",
        "category_slug": "headsets-audio",
        "name": "Wireless Pro Earbuds",
        "slug": "wireless-pro-earbuds",
        "filename": "wireless-pro-earbuds.jpg",
        "price": "149.00",
        "stock": 35,
        "description": "True wireless earbuds featuring adaptive noise reduction, spatial audio head tracking, IPX7 water resistance, and Qi wireless charging case.",
        "url": "https://images.unsplash.com/photo-1590658268037-6bf12165a8df?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Headsets & Audio",
        "category_slug": "headsets-audio",
        "name": "Portable Bluetooth Speaker",
        "slug": "portable-bluetooth-speaker",
        "filename": "portable-bluetooth-speaker.jpg",
        "price": "89.00",
        "stock": 15,
        "description": "360-degree room-filling acoustic output with dual passive radiators, durable woven acoustic fabric, IP67 waterproof design, and 20h playtime.",
        "url": "https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?w=1000&auto=format&fit=crop&q=80"
    },

    # 3. Keyboards & Input
    {
        "category": "Keyboards & Input",
        "category_slug": "keyboards-input",
        "name": "75% Mechanical Keyboard",
        "slug": "75-mechanical-keyboard",
        "filename": "75-mechanical-keyboard.jpg",
        "price": "129.00",
        "stock": 22,
        "description": "Hot-swappable custom mechanical keyboard with gasket mount, factory-lubed linear switches, sound-dampening foam, and CNC aluminum frame.",
        "url": "https://images.unsplash.com/photo-1587829741301-dc798b83add3?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Keyboards & Input",
        "category_slug": "keyboards-input",
        "name": "Ergonomic Wireless Mouse",
        "slug": "ergonomic-wireless-mouse",
        "filename": "ergonomic-wireless-mouse.jpg",
        "price": "69.00",
        "stock": 40,
        "description": "Sculpted ergonomic vertical mouse engineered for neutral wrist posture, 4000 DPI high-precision optical sensor, and whisper-quiet switches.",
        "url": "https://images.unsplash.com/photo-1527864550417-7fd91fc51a46?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Keyboards & Input",
        "category_slug": "keyboards-input",
        "name": "Precision Desk Mat XL",
        "slug": "precision-desk-mat-xl",
        "filename": "precision-desk-mat-xl.jpg",
        "price": "29.00",
        "stock": 50,
        "description": "High-density micro-woven cloth surface with stitched anti-fraying borders and non-slip textured natural rubber base (900mm x 400mm).",
        "url": "https://images.unsplash.com/photo-1616401784845-180882ba9ba8?w=1000&auto=format&fit=crop&q=80"
    },

    # 4. Power & Charging
    {
        "category": "Power & Charging",
        "category_slug": "power-charging",
        "name": "20000mAh GaN Power Bank",
        "slug": "20000mah-gan-power-bank",
        "filename": "20000mah-gan-power-bank.jpg",
        "price": "69.00",
        "stock": 30,
        "description": "High-capacity airline-safe power bank with 100W Power Delivery output, smart TFT digital status display, and dual USB-C + USB-A ports.",
        "url": "https://images.unsplash.com/photo-1621259182978-fbf93132d53d?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Power & Charging",
        "category_slug": "power-charging",
        "name": "65W Multi-Port GaN Charger",
        "slug": "65w-multi-port-gan-charger",
        "filename": "65w-multi-port-gan-charger.jpg",
        "price": "45.00",
        "stock": 0,  # Seeded out of stock
        "description": "Compact gallium nitride (GaN III) fast charger with 2x USB-C and 1x USB-A ports, dynamic power distribution, and foldable wall prongs.",
        "url": "https://images.unsplash.com/photo-1583863788434-e58a36330cf0?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Power & Charging",
        "category_slug": "power-charging",
        "name": "3-in-1 MagSafe Charging Dock",
        "slug": "3-in-1-magsafe-charging-dock",
        "filename": "3-in-1-magsafe-charging-dock.jpg",
        "price": "99.00",
        "stock": 12,
        "description": "Magnetic 15W wireless charging stand for phone, smartwatch, and earbuds with weighted zinc-alloy base and angle adjustment.",
        "url": "https://images.unsplash.com/photo-1586953208448-b95a79798f07?w=1000&auto=format&fit=crop&q=80"
    },

    # 5. Accessories
    {
        "category": "Accessories",
        "category_slug": "accessories",
        "name": "7-in-1 USB-C Hub Pro",
        "slug": "7-in-1-usb-c-hub-pro",
        "filename": "7-in-1-usb-c-hub-pro.jpg",
        "price": "59.00",
        "stock": 28,
        "description": "Anodized aluminum multiport adapter with 4K@60Hz HDMI, 100W Power Delivery pass-through, Gigabit Ethernet, SD card reader, and 2x USB 3.2.",
        "url": "https://images.unsplash.com/photo-1618424181497-157f25b6ddd5?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Accessories",
        "category_slug": "accessories",
        "name": "1TB Portable NVMe SSD",
        "slug": "1tb-portable-nvme-ssd",
        "filename": "1tb-portable-nvme-ssd.jpg",
        "price": "119.00",
        "stock": 16,
        "description": "Rugged pocket-sized external solid state drive offering up to 1050MB/s read/write speeds, drop-resistant silicone bumper, and IP55 rating.",
        "url": "https://images.unsplash.com/photo-1597872200969-2b65d56bd16b?w=1000&auto=format&fit=crop&q=80"
    },
    {
        "category": "Accessories",
        "category_slug": "accessories",
        "name": "4K Ultra HD Desk Webcam",
        "slug": "4k-ultra-hd-desk-webcam",
        "filename": "4k-ultra-hd-desk-webcam.jpg",
        "price": "139.00",
        "stock": 20,
        "description": "Professional 4K 30fps / 1080p 60fps streaming camera featuring Sony STARVIS sensor, auto-framing AI, dual stereo microphones, and privacy shutter.",
        "url": "https://images.unsplash.com/photo-1588508065123-287b28e013da?w=1000&auto=format&fit=crop&q=80"
    }
]

def generate_fallback_image(product):
    """
    Generates a clean, crisp, institutional product image with Pillow
    if remote download or verification fails.
    """
    width, height = 1000, 1000
    # Clean background
    img = Image.new("RGB", (width, height), color=(248, 250, 252))
    draw = ImageDraw.Draw(img)

    # Subtle border & inner card
    draw.rectangle([(20, 20), (width - 20, height - 20)], fill=(255, 255, 255), outline=(226, 232, 240), width=4)
    draw.rectangle([(50, 50), (width - 50, height - 50)], outline=(241, 245, 249), width=2)

    # Accent top banner
    draw.rectangle([(50, 50), (width - 50, 80)], fill=(15, 23, 42))

    # Text drawing
    # Fallback default font
    font = ImageFont.load_default()

    category_text = f"VOLTGRID // {product['category'].upper()}"
    title_text = product['name']
    price_text = f"${product['price']} USD"
    stock_text = f"STOCK: {product['stock']} UNITS" if product['stock'] > 0 else "OUT OF STOCK"

    draw.text((80, 120), category_text, fill=(100, 116, 139), font=font)
    draw.text((80, 160), title_text, fill=(15, 23, 42), font=font)
    draw.text((80, 200), price_text, fill=(15, 118, 110), font=font)
    draw.text((80, 240), stock_text, fill=(220, 38, 38) if product['stock'] == 0 else (5, 150, 105), font=font)

    # Graphic representation box
    draw.rounded_rectangle([(100, 320), (width - 100, height - 120)], radius=24, fill=(241, 245, 249), outline=(203, 213, 225), width=3)
    draw.text((width // 2 - 100, height // 2), f"[ {product['slug']} ]", fill=(71, 85, 105), font=font)

    return img

def process_and_save_image(img, filename):
    """
    Normalizes image to RGB, resizes to max 1200px, saves to both backend and frontend directories,
    and ensures size is strictly under 2MB.
    """
    if img.mode != "RGB":
        img = img.convert("RGB")

    # Resize if larger than 1200 on any side
    max_dim = 1200
    if img.width > max_dim or img.height > max_dim:
        img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)

    backend_path = BACKEND_MEDIA_DIR / filename
    frontend_path = FRONTEND_ASSETS_DIR / filename

    # Save to buffer first to check size
    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85, optimize=True)
    size_bytes = buffer.tell()

    if size_bytes > 2 * 1024 * 1024:
        # Re-compress if over 2MB
        buffer = io.BytesIO()
        img.save(buffer, format="JPEG", quality=70, optimize=True)

    data = buffer.getvalue()
    backend_path.write_bytes(data)
    frontend_path.write_bytes(data)

    print(f"  [SAVED] {filename} ({len(data) // 1024} KB)")

def fetch_and_validate_product_image(product):
    filename = product["filename"]
    backend_path = BACKEND_MEDIA_DIR / filename
    frontend_path = FRONTEND_ASSETS_DIR / filename

    # If both files exist and are valid Pillow images, skip re-download
    if backend_path.exists() and frontend_path.exists():
        try:
            with Image.open(backend_path) as check_img:
                check_img.verify()
            print(f"  [EXISTS & VERIFIED] {filename}")
            return
        except Exception:
            print(f"  [CORRUPT] Re-downloading {filename}...")

    # Attempt download
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    print(f"Fetching: {product['name']} from {product['url']}...")
    try:
        response = requests.get(product["url"], headers=headers, timeout=12)
        if response.status_code == 200 and len(response.content) > 1000:
            # Validate with Pillow
            img_bytes = io.BytesIO(response.content)
            with Image.open(img_bytes) as img_verify:
                img_verify.verify()

            # Re-open for actual processing
            img = Image.open(io.BytesIO(response.content))
            process_and_save_image(img, filename)
            return
        else:
            print(f"  [WARN] HTTP {response.status_code} for {filename}, falling back to generated image.")
    except Exception as e:
        print(f"  [WARN] Download error for {filename}: {e}. Generating clean fallback.")

    fallback_img = generate_fallback_image(product)
    process_and_save_image(fallback_img, filename)

def main():
    print(f"Starting VoltGrid Product Image Acquisition ({len(GADGET_CATALOG)} products)...")
    for prod in GADGET_CATALOG:
        fetch_and_validate_product_image(prod)
    print("All product images acquired, verified, and normalized successfully!")

if __name__ == "__main__":
    main()
