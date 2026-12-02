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
