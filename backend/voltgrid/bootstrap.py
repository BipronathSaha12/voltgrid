import logging
import sys
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection

logger = logging.getLogger(__name__)

_BOOTSTRAP_ADVISORY_LOCK_ID = 884210


def ensure_initial_store_seeded(product_count=None):
    """
    Ensures freshly provisioned databases (such as Neon on Render Free Tier)
    have the initial catalog, placeholder media files, and demo/admin accounts
    without duplicating rows. Protected by a PostgreSQL session advisory lock
    for multi-worker safety.
    """
    if 'test' in sys.argv:
        return False

    from catalog.models import Product

    User = get_user_model()
    target_count = int(product_count or getattr(settings, 'AUTO_SEED_PRODUCT_COUNT', 20))
    lock_acquired = False

    try:
        if connection.vendor == 'postgresql':
            with connection.cursor() as cursor:
                cursor.execute("SELECT pg_advisory_lock(%s);", [_BOOTSTRAP_ADVISORY_LOCK_ID])
                lock_acquired = True

        if getattr(settings, 'SERVE_MEDIA_FILES', False):
            from catalog.management.commands.seed_store import ensure_placeholder_images
            generated, _ = ensure_placeholder_images()
            if generated:
                logger.info(f"Generated {generated} placeholder product image(s) in MEDIA_ROOT.")

        if not getattr(settings, 'AUTO_SEED_EMPTY_DB', True):
            return False

        has_products = Product.objects.exists()
        has_demo_customer = User.objects.filter(username='customer', is_active=True).exists()
        if has_products and has_demo_customer:
            return False

        logger.info("Bootstrapping initial VoltGrid catalog and demo accounts...")
        call_command('seed_store', count=target_count)
        return True
    except Exception as exc:
        logger.warning(f"Initial store bootstrap skipped: {exc}")
        return False
    finally:
        if lock_acquired and connection.vendor == 'postgresql':
            try:
                with connection.cursor() as cursor:
                    cursor.execute("SELECT pg_advisory_unlock(%s);", [_BOOTSTRAP_ADVISORY_LOCK_ID])
            except Exception:
                pass
