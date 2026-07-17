import os
import sys
from pathlib import Path
from decimal import Decimal
from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from catalog.models import Category, Product

User = get_user_model()

class Command(BaseCommand):
    help = "Seeds VoltGrid store with categories, verified gadget products, images, and test accounts."

    def handle(self, *args, **options):
        self.stdout.write(self.style.NOTICE("Initializing VoltGrid Store Seeding..."))

        # 1. Verify or trigger image acquisition
        from scripts.fetch_gadget_images import GADGET_CATALOG, BACKEND_MEDIA_DIR, fetch_and_validate_product_image
        missing_images = False
        for item in GADGET_CATALOG:
            img_path = BACKEND_MEDIA_DIR / item["filename"]
            if not img_path.exists():
                missing_images = True
                break

        if missing_images:
            self.stdout.write(self.style.WARNING("Product images missing. Sourcing from web..."))
            for item in GADGET_CATALOG:
                fetch_and_validate_product_image(item)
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
                    "description": f"Engineered {name} for professionals and tech enthusiasts."
                }
            )
            categories_map[slug] = cat_obj
            status_text = "Created" if created else "Exists"
            self.stdout.write(f"  Category: {cat_obj.name} [{status_text}]")

        # 3. Seed Products
        products_seeded = 0
        out_of_stock_count = 0
        for item in GADGET_CATALOG:
            cat = categories_map[item["category_slug"]]
            rel_image_path = f"products/{item['filename']}"

            product, created = Product.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "category": cat,
                    "name": item["name"],
                    "description": item["description"],
                    "price": Decimal(item["price"]),
                    "stock": item["stock"],
                    "image": rel_image_path,
                    "is_active": True,
                }
            )
            products_seeded += 1
            if product.stock == 0:
                out_of_stock_count += 1
            action_text = "Created" if created else "Updated"
            stock_info = f"Stock: {product.stock}" if product.stock > 0 else "OUT OF STOCK"
            self.stdout.write(f"  [{action_text}] {product.name} - ${product.price} ({stock_info})")

        # 4. Create default superuser and test customer
        admin_user, admin_created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@voltgrid.local",
                "is_staff": True,
                "is_superuser": True
            }
        )
        if admin_created:
            admin_user.set_password("AdminPass123!")
            admin_user.save()
            self.stdout.write(self.style.SUCCESS("Superuser 'admin' created (password: AdminPass123!)."))
        else:
            self.stdout.write("Superuser 'admin' already exists.")

        cust_user, cust_created = User.objects.get_or_create(
            username="customer",
            defaults={
                "email": "customer@voltgrid.local",
            }
        )
        if cust_created:
            cust_user.set_password("CustomerPass123!")
            cust_user.save()
            self.stdout.write(self.style.SUCCESS("Test customer 'customer' created (password: CustomerPass123!)."))
        else:
            self.stdout.write("Test customer 'customer' already exists.")

        self.stdout.write(self.style.SUCCESS(
            f"\nVoltGrid seeding complete! Seeded {len(categories_map)} categories, "
            f"{products_seeded} products ({out_of_stock_count} out-of-stock items for badge verification)."
        ))
