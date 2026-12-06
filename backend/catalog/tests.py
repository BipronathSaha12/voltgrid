from decimal import Decimal
from io import StringIO
from django.core.cache import cache
from django.core.management import call_command
from django.db import connection
from django.test import override_settings
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from .models import Category, Product, CATEGORY_LIST_CACHE_KEY

class CatalogAPITests(APITestCase):
    def setUp(self):
        self.category1 = Category.objects.create(name='Keyboards & Input', slug='keyboards-input')
        self.category2 = Category.objects.create(name='Audio', slug='audio')

        self.in_stock_product = Product.objects.create(
            category=self.category1,
            name='Mechanical Keyboard Pro',
            slug='mechanical-keyboard-pro',
            description='Hot-swappable tactile switch keyboard',
            price=Decimal('149.00'),
            stock=15,
            image='products/test1.jpg',
            is_active=True
        )

        self.out_of_stock_product = Product.objects.create(
            category=self.category1,
            name='Ergonomic Mouse',
            slug='ergonomic-mouse',
            description='Wireless high precision mouse',
            price=Decimal('79.00'),
            stock=0,
            image='products/test2.jpg',
            is_active=True
        )

        self.inactive_product = Product.objects.create(
            category=self.category2,
            name='Old Headphones',
            slug='old-headphones',
            description='Decommissioned model',
            price=Decimal('49.00'),
            stock=5,
            image='products/test3.jpg',
            is_active=False
        )

    def test_list_categories(self):
        url = reverse('category_list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)

    def test_list_products_excludes_inactive(self):
        url = reverse('product-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [p['slug'] for p in response.data['results']]
        self.assertIn('mechanical-keyboard-pro', slugs)
        self.assertIn('ergonomic-mouse', slugs)
        self.assertNotIn('old-headphones', slugs)

    def test_product_detail_by_slug(self):
        url = reverse('product-detail', kwargs={'slug': 'mechanical-keyboard-pro'})
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['name'], 'Mechanical Keyboard Pro')
        self.assertTrue(response.data['in_stock'])

    def test_filter_by_category_slug(self):
        url = reverse('product-list') + '?category=audio'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 0)  # active product in audio was inactive

    def test_filter_by_in_stock(self):
        url = reverse('product-list') + '?in_stock=true'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        slugs = [p['slug'] for p in response.data['results']]
        self.assertIn('mechanical-keyboard-pro', slugs)
        self.assertNotIn('ergonomic-mouse', slugs)

    def test_case_insensitive_search(self):
        url = reverse('product-list') + '?search=mechanical'
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data['results']), 1)
        self.assertEqual(response.data['results'][0]['slug'], 'mechanical-keyboard-pro')

    def test_public_mutation_forbidden(self):
        url = reverse('product-list')
        response = self.client.post(url, {
            'name': 'Hacker Product',
            'price': '9.99'
        })
        # Should return 405 Method Not Allowed or 401/403
        self.assertIn(response.status_code, [status.HTTP_405_METHOD_NOT_ALLOWED, status.HTTP_401_UNAUTHORIZED])

    def test_health_endpoint(self):
        response = self.client.get(reverse('api_health'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['status'], 'ok') if hasattr(response, 'data') else self.assertEqual(response.json()['status'], 'ok')

    def test_seed_store_custom_count_and_idempotency(self):
        out = StringIO()
        call_command('seed_store', '--count', '30', stdout=out)
        self.assertEqual(Product.objects.count(), 30)

        call_command('seed_store', '--count', '30', stdout=StringIO())
        self.assertEqual(Product.objects.count(), 30)

    def test_pagination_deterministic_across_bulk_created_products(self):
        bulk_items = [
            Product(
                category=self.category1,
                name=f'Bulk Device {i}',
                slug=f'bulk-device-{i}',
                description='Precision hardware test SKU',
                price=Decimal('99.00'),
                stock=10,
                image='products/test1.jpg',
                is_active=True,
            )
            for i in range(15)
        ]
        Product.objects.bulk_create(bulk_items)

        url = reverse('product-list')
        page1 = self.client.get(url + '?page=1').data['results']
        page2 = self.client.get(url + '?page=2').data['results']
        slugs_p1 = {p['slug'] for p in page1}
        slugs_p2 = {p['slug'] for p in page2}
        self.assertEqual(len(slugs_p1.intersection(slugs_p2)), 0)

    @override_settings(CACHES={'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': 'cat-test'}})
    def test_category_list_cache_populates_and_invalidates(self):
        cache.clear()
        url = reverse('category_list')
        resp1 = self.client.get(url)
        self.assertEqual(resp1.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(cache.get(CATEGORY_LIST_CACHE_KEY))

        Category.objects.create(name='Smart Docks', slug='smart-docks')
        self.assertIsNone(cache.get(CATEGORY_LIST_CACHE_KEY))

        resp2 = self.client.get(url)
        self.assertEqual(len(resp2.data), 3)

    def test_trigram_search_indexes_exist_and_partial_match_works(self):
        if connection.vendor == 'postgresql':
            with connection.cursor() as cursor:
                cursor.execute(
                    "SELECT indexname FROM pg_indexes WHERE indexname IN ("
                    "'catalog_cat_upper_name_trgm', "
                    "'catalog_prod_upper_name_trgm', "
                    "'catalog_prod_upper_desc_trgm'"
                    ");"
                )
                found = {row[0] for row in cursor.fetchall()}
            self.assertEqual(
                found,
                {
                    'catalog_cat_upper_name_trgm',
                    'catalog_prod_upper_name_trgm',
                    'catalog_prod_upper_desc_trgm',
                },
            )

        # Partial substring search across both name and description
        resp = self.client.get(reverse('product-list') + '?search=tactile')
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp.data['results']), 1)
        self.assertEqual(resp.data['results'][0]['slug'], 'mechanical-keyboard-pro')

    def test_database_config_parses_database_url_and_uri_in_db_host(self):
        import os
        from unittest.mock import patch
        import environ
        from voltgrid.settings import _build_database_config

        neon_url = 'postgresql://neondb_owner:secret@ep-lab-pooler.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require'

        with patch.dict(os.environ, {'DATABASE_URL': neon_url}, clear=True):
            cfg = _build_database_config(environ.Env())
        self.assertEqual(cfg['HOST'], 'ep-lab-pooler.us-east-2.aws.neon.tech')
        self.assertEqual(cfg['NAME'], 'neondb')
        self.assertEqual(cfg['PORT'], '5432')
        self.assertEqual(cfg['OPTIONS']['sslmode'], 'require')
        self.assertEqual(cfg['OPTIONS']['channel_binding'], 'require')
        self.assertTrue(cfg['DISABLE_SERVER_SIDE_CURSORS'])
        self.assertEqual(cfg['CONN_MAX_AGE'], 0)

        with patch.dict(os.environ, {'DB_HOST': neon_url}, clear=True):
            cfg_host_uri = _build_database_config(environ.Env())
        self.assertEqual(cfg_host_uri['HOST'], 'ep-lab-pooler.us-east-2.aws.neon.tech')
        self.assertEqual(cfg_host_uri['NAME'], 'neondb')
        self.assertTrue(cfg_host_uri['DISABLE_SERVER_SIDE_CURSORS'])

        with patch.dict(os.environ, {'DB_HOST': 'ep-direct.us-east-2.aws.neon.tech', 'DB_NAME': 'neondb'}, clear=True):
            cfg_direct = _build_database_config(environ.Env())
        self.assertEqual(cfg_direct['OPTIONS']['sslmode'], 'require')
        self.assertFalse(cfg_direct['DISABLE_SERVER_SIDE_CURSORS'])
        self.assertEqual(cfg_direct['CONN_MAX_AGE'], 60)

    def test_media_route_serves_files_when_debug_false_and_serve_media_files_true(self):
        import importlib
        import shutil
        import tempfile
        from pathlib import Path
        from django.test import Client
        from django.urls import clear_url_caches
        import voltgrid.urls as root_urls

        tmp_media = tempfile.mkdtemp()
        try:
            test_file = Path(tmp_media) / 'probe-test.txt'
            test_file.write_text('voltgrid-media-ok', encoding='utf-8')
            with override_settings(DEBUG=False, SERVE_MEDIA_FILES=True, MEDIA_ROOT=tmp_media, MEDIA_URL='/media/'):
                importlib.reload(root_urls)
                clear_url_caches()
                resp = Client().get('/media/probe-test.txt')
                self.assertEqual(resp.status_code, 200)
                self.assertEqual(b''.join(resp.streaming_content), b'voltgrid-media-ok')
        finally:
            importlib.reload(root_urls)
            clear_url_caches()
            shutil.rmtree(tmp_media, ignore_errors=True)

    def test_bootstrap_ensure_initial_store_seeded(self):
        import shutil
        import tempfile
        from pathlib import Path
        from unittest.mock import patch
        from django.contrib.auth import get_user_model
        from voltgrid.bootstrap import ensure_initial_store_seeded

        User = get_user_model()
        Product.objects.all().delete()
        User.objects.filter(username='customer').delete()

        tmp_media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp_media, SERVE_MEDIA_FILES=True):
                with patch('voltgrid.bootstrap.sys.argv', ['gunicorn']):
                    seeded_first = ensure_initial_store_seeded(product_count=20)
                    seeded_second = ensure_initial_store_seeded(product_count=20)

                    # Even when DB is already seeded, missing media files are regenerated
                    shutil.rmtree(Path(tmp_media) / 'products')
                    seeded_third = ensure_initial_store_seeded(product_count=20)

                self.assertTrue(seeded_first)
                self.assertFalse(seeded_second)
                self.assertFalse(seeded_third)
                self.assertEqual(Product.objects.count(), 20)
                self.assertTrue(User.objects.filter(username='customer', is_active=True).exists())
                self.assertEqual(len(list((Path(tmp_media) / 'products').glob('*.jpg'))), 15)
        finally:
            shutil.rmtree(tmp_media, ignore_errors=True)

    def test_missing_or_empty_secret_key_raises_improperly_configured(self):
        import os
        import subprocess
        import sys
        from django.conf import settings as django_settings

        backend_dir = str(django_settings.BASE_DIR)
        probe_script = "\n".join([
            "import sys",
            "from django.core.exceptions import ImproperlyConfigured",
            "try:",
            "    import voltgrid.settings",
            "except ImproperlyConfigured:",
            "    sys.exit(0)",
            "sys.exit(1)",
        ])

        base_env = {k: v for k, v in os.environ.items() if k != 'SECRET_KEY'}
        base_env['VOLTGRID_ENV_FILE'] = ''

        res_missing = subprocess.run(
            [sys.executable, '-c', probe_script],
            cwd=backend_dir,
            env=base_env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            res_missing.returncode,
            0,
            f"Expected ImproperlyConfigured when SECRET_KEY is missing. stderr={res_missing.stderr}",
        )

        empty_env = {**base_env, 'SECRET_KEY': '   '}
        res_empty = subprocess.run(
            [sys.executable, '-c', probe_script],
            cwd=backend_dir,
            env=empty_env,
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            res_empty.returncode,
            0,
            f"Expected ImproperlyConfigured when SECRET_KEY is empty. stderr={res_empty.stderr}",
        )

    def test_caches_defaults_to_locmem_and_supports_redis_url(self):
        import json
        import os
        import subprocess
        import sys
        from django.conf import settings as django_settings

        backend_dir = str(django_settings.BASE_DIR)
        code = (
            "import json, voltgrid.settings as s; "
            "print(json.dumps({'debug': s.DEBUG, 'cache': s.CACHES['default']['BACKEND']}))"
        )

        clean_env = {k: v for k, v in os.environ.items() if k not in ('REDIS_URL', 'DEBUG')}
        clean_env['SECRET_KEY'] = 'unit-test-explicit-secret-key'
        clean_env['VOLTGRID_ENV_FILE'] = ''
        res_local = subprocess.run(
            [sys.executable, '-c', code],
            cwd=backend_dir,
            env=clean_env,
            capture_output=True,
            text=True,
            check=True,
        )
        local_cfg = json.loads(res_local.stdout.strip())
        self.assertFalse(local_cfg['debug'])
        self.assertEqual(local_cfg['cache'], 'django.core.cache.backends.locmem.LocMemCache')

        redis_env = {**clean_env, 'REDIS_URL': 'redis://127.0.0.1:6379/1'}
        res_redis = subprocess.run(
            [sys.executable, '-c', code],
            cwd=backend_dir,
            env=redis_env,
            capture_output=True,
            text=True,
            check=True,
        )
        redis_cfg = json.loads(res_redis.stdout.strip())
        self.assertEqual(redis_cfg['cache'], 'django.core.cache.backends.redis.RedisCache')

    def test_seed_products_defaults_to_20_and_generates_pillow_images(self):
        import shutil
        import tempfile
        from pathlib import Path
        from PIL import Image

        Product.objects.all().delete()
        tmp_media = tempfile.mkdtemp()
        try:
            with override_settings(MEDIA_ROOT=tmp_media):
                call_command('seed_products', stdout=StringIO())

            self.assertEqual(Product.objects.count(), 20)
            products_dir = Path(tmp_media) / 'products'
            generated_files = list(products_dir.glob('*.jpg'))
            self.assertEqual(len(generated_files), 15)
            for img_path in generated_files:
                with Image.open(img_path) as img:
                    img.verify()
        finally:
            shutil.rmtree(tmp_media, ignore_errors=True)
