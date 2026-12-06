import io
import random
from decimal import Decimal
from pathlib import Path
from PIL import Image
from django.conf import settings
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from django.utils.text import slugify
from catalog.models import Category, Product

User = get_user_model()

CATEGORY_PRODUCT_TEMPLATES = {
    "smartwatches-wearables": [
        {
            "title": "Titanium Smartwatch",
            "image": "titanium-smartwatch-ultra.jpg",
            "price_range": (189, 449),
            "spec": "dual-frequency GPS, sapphire glass bezel, and 14-day low-power telemetry",
        },
        {
            "title": "Biometric Fitness Band",
            "image": "fitness-tracker-band-v2.jpg",
            "price_range": (49, 139),
            "spec": "continuous optical heart-rate array, 5ATM waterproofing, and sleep recovery metrics",
        },
        {
            "title": "Chrono AMOLED Watch",
            "image": "chrono-amoled-smartwatch.jpg",
            "price_range": (139, 329),
            "spec": "60Hz LTPO AMOLED display, NFC tap-to-pay, and anodized aluminum unibody",
        },
        {
            "title": "Multisport Field Watch",
            "image": "titanium-smartwatch-ultra.jpg",
            "price_range": (219, 499),
            "spec": "barometric altimeter, offline topo mapping, and solar-assisted trickle charging",
        },
    ],
    "headsets-audio": [
        {
            "title": "Studio ANC Headset",
            "image": "studio-anc-over-ear-headset.jpg",
            "price_range": (159, 399),
            "spec": "hybrid -42dB active noise cancellation, 40mm planar drivers, and lossless USB-C DAC audio",
        },
        {
            "title": "Wireless Pro Earbuds",
            "image": "wireless-pro-earbuds.jpg",
            "price_range": (79, 229),
            "spec": "adaptive transparency mode, spatial acoustic chambers, and wireless charging case",
        },
        {
            "title": "Acoustic Bluetooth Speaker",
            "image": "portable-bluetooth-speaker.jpg",
            "price_range": (59, 199),
            "spec": "dual passive radiators, IP67 rugged housing, and 24-hour continuous playback",
        },
        {
            "title": "Low-Latency Studio Buds",
            "image": "wireless-pro-earbuds.jpg",
            "price_range": (89, 249),
            "spec": "triple beamforming microphones, multipoint Bluetooth 5.4, and custom EQ firmware",
        },
    ],
    "keyboards-input": [
        {
            "title": "Mechanical Keyboard",
            "image": "75-mechanical-keyboard.jpg",
            "price_range": (95, 259),
            "spec": "gasket-mounted hot-swappable PCB, PBT double-shot keycaps, and QMK/VIA programmability",
        },
        {
            "title": "Ergonomic Wireless Mouse",
            "image": "ergonomic-wireless-mouse.jpg",
            "price_range": (49, 149),
            "spec": "26,000 DPI optical sensor, magnetic MagSpeed scroll wheel, and multi-host switching",
        },
        {
            "title": "Precision Desk Mat",
            "image": "precision-desk-mat-xl.jpg",
            "price_range": (24, 65),
            "spec": "micro-woven low-friction tracking surface, stitched edges, and dense neoprene base",
        },
        {
            "title": "Low-Profile Tactile Keyboard",
            "image": "75-mechanical-keyboard.jpg",
            "price_range": (109, 279),
            "spec": "CNC machined aluminum frame, tri-mode 2.4GHz wireless, and acoustic dampening foam",
        },
    ],
    "power-charging": [
        {
            "title": "GaN Power Bank",
            "image": "20000mah-gan-power-bank.jpg",
            "price_range": (55, 169),
            "spec": "bidirectional USB-C PD 3.1 fast charging, OLED wattage readout, and airline-safe cell array",
        },
        {
            "title": "Multi-Port GaN Charger",
            "image": "65w-multi-port-gan-charger.jpg",
            "price_range": (35, 129),
            "spec": "gallium nitride thermal architecture, dynamic load balancing, and foldable AC prongs",
        },
        {
            "title": "Magnetic Charging Dock",
            "image": "3-in-1-magsafe-charging-dock.jpg",
            "price_range": (59, 159),
            "spec": "Qi2 15W magnetic alignment, weighted zinc alloy pedestal, and simultaneous wearable charging",
        },
        {
            "title": "Workstation PD Power Adapter",
            "image": "65w-multi-port-gan-charger.jpg",
            "price_range": (49, 149),
            "spec": "140W sustained output across triple USB-C ports with surge and over-temperature protection",
        },
    ],
    "accessories": [
        {
            "title": "USB-C Docking Hub",
            "image": "7-in-1-usb-c-hub-pro.jpg",
            "price_range": (39, 149),
            "spec": "4K 60Hz HDMI output, 10Gbps data lanes, UHS-II card reader, and 100W pass-through PD",
        },
        {
            "title": "Portable NVMe SSD",
            "image": "1tb-portable-nvme-ssd.jpg",
            "price_range": (79, 299),
            "spec": "2,000 MB/s sequential throughput, hardware AES-256 encryption, and finned thermal chassis",
        },
        {
            "title": "4K Desk Webcam",
            "image": "4k-ultra-hd-desk-webcam.jpg",
            "price_range": (69, 219),
            "spec": "dual-pixel autofocus Sony CMOS sensor, physical privacy shutter, and studio HDR tuning",
        },
        {
            "title": "Thunderbolt Expansion Adapter",
            "image": "7-in-1-usb-c-hub-pro.jpg",
            "price_range": (59, 189),
            "spec": "40Gbps host uplink, gigabit Ethernet RJ45 jack, and shielded braided umbilical cable",
        },
    ],
}

HARDWARE_BRANDS = (
    "VoltGrid",
    "ApexGrid",
    "PulseCore",
    "NovaTech",
    "HyperWatt",
    "NanoForge",
    "AeroSync",
    "ChronoLab",
    "OmniDock",
    "KeyCraft",
)

HARDWARE_EDITIONS = (
    "Core",
    "Pro",
    "Ultra",
    "Edge",
    "Studio",
    "Max",
    "Workstation",
    "Compact",
    "Series II",
    "Edition X",
)

HARDWARE_FINISHES = (
    "Obsidian",
    "Titanium",
    "Slate",
    "Graphite",
    "Silver",
    "Carbon",
)


def ensure_placeholder_images(media_root=None):
    """
    Ensures all 15 base product images exist in MEDIA_ROOT/products/, generating
    lightweight Pillow JPEG placeholders locally for any missing files.
    """
    from scripts.fetch_gadget_images import GADGET_CATALOG, generate_fallback_image

    root = Path(media_root or settings.MEDIA_ROOT)
    media_products_dir = root / "products"
    media_products_dir.mkdir(parents=True, exist_ok=True)

    generated_count = 0
    for item in GADGET_CATALOG:
        target_path = media_products_dir / item["filename"]
        if target_path.exists():
            continue

        img = generate_fallback_image(item)
        if img.mode != "RGB":
            img = img.convert("RGB")
        img.thumbnail((600, 600), Image.Resampling.LANCZOS)

        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=80, optimize=True)
        target_path.write_bytes(buf.getvalue())
        generated_count += 1

    return generated_count, media_products_dir


class Command(BaseCommand):
    help = "Seeds VoltGrid store with categories, verified gadget products, images, and test accounts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--count",
            type=int,
            default=20,
            help="Total target number of products in the catalog (default: 20).",
        )

    def handle(self, *args, **options):
        target_count = max(0, int(options.get("count", 20)))
        self.stdout.write(self.style.NOTICE(f"Initializing VoltGrid Store Seeding (target catalog size: {target_count})..."))

        # 1. Verify or generate lightweight Pillow placeholder product images locally
        from scripts.fetch_gadget_images import GADGET_CATALOG

        generated_count, media_products_dir = ensure_placeholder_images()

        if generated_count:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Generated {generated_count} lightweight Pillow placeholder image(s) in {media_products_dir}."
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS("All product images verified on disk."))

        # 2. Seed Categories
        categories_map = {}
        unique_categories = {}
        for item in GADGET_CATALOG:
            cat_slug = item["category_slug"]
            cat_name = item["category"]
            if cat_slug not in unique_categories:
                unique_categories[cat_slug] = cat_name

        for slug, name in unique_categories.items():
            cat_obj, created = Category.objects.get_or_create(
                slug=slug,
                defaults={
                    "name": name,
                    "description": f"Engineered {name} for professionals and tech enthusiasts.",
                },
            )
            categories_map[slug] = cat_obj
            status_text = "Created" if created else "Exists"
            self.stdout.write(f"  Category: {cat_obj.name} [{status_text}]")

        # 3. Seed Flagship Products
        flagship_seeded = 0
        out_of_stock_count = 0
        for item in GADGET_CATALOG:
            cat = categories_map[item["category_slug"]]
            rel_image_path = f"products/{item['filename']}"

            product, _ = Product.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "category": cat,
                    "name": item["name"],
                    "description": item["description"],
                    "price": Decimal(item["price"]),
                    "stock": item["stock"],
                    "image": rel_image_path,
                    "is_active": True,
                },
            )
            flagship_seeded += 1
            if product.stock == 0:
                out_of_stock_count += 1

        self.stdout.write(self.style.SUCCESS(f"  Verified {flagship_seeded} flagship catalog items."))

        # 4. Bulk Seed Extended Catalog up to target_count
        current_total = Product.objects.count()
        bulk_created_count = 0
        if target_count > current_total:
            needed = target_count - current_total
            self.stdout.write(f"  Generating {needed} additional hardware SKUs across {len(categories_map)} categories...")

            existing_slugs = set(Product.objects.values_list("slug", flat=True))
            category_slugs = list(categories_map.keys())
            rng = random.Random(20260401)
            batch = []
            seq_num = current_total + 1

            while len(batch) + bulk_created_count < needed:
                cat_slug = category_slugs[(seq_num - 1) % len(category_slugs)]
                cat_obj = categories_map[cat_slug]
                templates = CATEGORY_PRODUCT_TEMPLATES.get(cat_slug) or CATEGORY_PRODUCT_TEMPLATES["accessories"]
                tmpl = templates[(seq_num // len(category_slugs)) % len(templates)]

                brand = HARDWARE_BRANDS[seq_num % len(HARDWARE_BRANDS)]
                edition = HARDWARE_EDITIONS[(seq_num // len(HARDWARE_BRANDS)) % len(HARDWARE_EDITIONS)]
                finish = HARDWARE_FINISHES[(seq_num // 7) % len(HARDWARE_FINISHES)]
                sku_code = f"VG-{seq_num:05d}"

                product_name = f"{brand} {tmpl['title']} {edition} {finish} ({sku_code})"
                base_slug = slugify(product_name)
                slug = base_slug
                while slug in existing_slugs:
                    seq_num += 1
                    sku_code = f"VG-{seq_num:05d}"
                    product_name = f"{brand} {tmpl['title']} {edition} {finish} ({sku_code})"
                    slug = slugify(product_name)
                existing_slugs.add(slug)

                min_p, max_p = tmpl["price_range"]
                dollars = rng.randint(min_p, max_p)
                cents = rng.choice(("00", "49", "95", "99"))
                price = Decimal(f"{dollars}.{cents}")

                roll = rng.random()
                if roll < 0.03:
                    stock = 0
                    out_of_stock_count += 1
                elif roll < 0.10:
                    stock = rng.randint(1, 5)
                else:
                    stock = rng.randint(8, 120)

                description = (
                    f"{brand} {tmpl['title']} ({edition}, {finish} finish) engineered for reliability with "
                    f"{tmpl['spec']}. Includes serialized QA certification and 2-year hardware warranty."
                )

                batch.append(
                    Product(
                        category=cat_obj,
                        name=product_name,
                        slug=slug,
                        description=description,
                        price=price,
                        stock=stock,
                        image=f"products/{tmpl['image']}",
                        is_active=True,
                    )
                )
                seq_num += 1

                if len(batch) >= 1000:
                    Product.objects.bulk_create(batch, batch_size=1000)
                    bulk_created_count += len(batch)
                    batch = []

            if batch:
                Product.objects.bulk_create(batch, batch_size=1000)
                bulk_created_count += len(batch)

            self.stdout.write(self.style.SUCCESS(f"  Bulk inserted {bulk_created_count} catalog products."))

        # 5. Create default superuser and test customer
        admin_user, admin_created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@voltgrid.local",
                "is_staff": True,
                "is_superuser": True,
            },
        )
        if admin_created:
            admin_user.set_password("AdminPass123!")
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Superuser 'admin' created."))
        else:
            self.stdout.write("Superuser 'admin' already exists.")

        cust_user, cust_created = User.objects.get_or_create(
            username="customer",
            defaults={
                "email": "customer@voltgrid.local",
            },
        )
        if cust_created:
            cust_user.set_password("CustomerPass123!")
            cust_user.save()
            self.stdout.write(self.style.SUCCESS("Test customer 'customer' created."))
        else:
            self.stdout.write("Test customer 'customer' already exists.")

        final_total = Product.objects.count()
        self.stdout.write(
            self.style.SUCCESS(
                f"\nVoltGrid seeding complete! {len(categories_map)} categories, "
                f"{final_total} total catalog products ({bulk_created_count} newly generated, "
                f"{out_of_stock_count} out-of-stock in this run)."
            )
        )
