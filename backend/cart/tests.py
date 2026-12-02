from decimal import Decimal
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from catalog.models import Category, Product

User = get_user_model()


class CartAPITests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='alice', password='Password123!')
        self.user2 = User.objects.create_user(username='bob', password='Password123!')

        self.category = Category.objects.create(name='Accessories', slug='accessories')

        self.product_in_stock = Product.objects.create(
            category=self.category,
            name='USB-C Hub Pro',
            slug='usb-c-hub-pro',
            description='7-in-1 multi-port adapter',
            price=Decimal('59.00'),
            stock=10,
            image='products/hub.jpg',
            is_active=True
        )

        self.product_out_of_stock = Product.objects.create(
            category=self.category,
            name='Rare Cable',
            slug='rare-cable',
            description='Special gold-plated cable',
            price=Decimal('29.00'),
            stock=0,
            image='products/cable.jpg',
            is_active=True
        )

        self.cart_url = reverse('cart_detail')
        self.add_item_url = reverse('cart_item_create')
        self.clear_cart_url = reverse('cart_clear')

    def test_unauthenticated_cart_access_fails(self):
        response = self.client.get(self.cart_url)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_add_item_to_cart_success(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.post(self.add_item_url, {
            'product_id': self.product_in_stock.id,
            'quantity': 2
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['cart']['total_items'], 2)
        self.assertEqual(Decimal(str(response.data['cart']['total_amount'])), Decimal('118.00'))

    def test_invalid_product_id_returns_400(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.post(self.add_item_url, {
            'product_id': 'not-an-int',
            'quantity': 1
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_add_out_of_stock_item_rejected(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.post(self.add_item_url, {
            'product_id': self.product_out_of_stock.id,
            'quantity': 1
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('out of stock', response.data['detail'].lower())

    def test_quantity_capped_at_live_stock(self):
        self.client.force_authenticate(user=self.user1)
        # Product has 10 units in stock. Request 15.
        response = self.client.post(self.add_item_url, {
            'product_id': self.product_in_stock.id,
            'quantity': 15
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['cart']['items'][0]['quantity'], 10)

    def test_update_quantity_above_stock_rejected(self):
        self.client.force_authenticate(user=self.user1)
        add_resp = self.client.post(self.add_item_url, {
            'product_id': self.product_in_stock.id,
            'quantity': 2
        })
        item_id = add_resp.data['cart']['items'][0]['id']
        item_url = reverse('cart_item_detail', kwargs={'pk': item_id})

        patch_resp = self.client.patch(item_url, {'quantity': 50})
        self.assertEqual(patch_resp.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cross_user_idor_isolation(self):
        # Alice adds an item to her cart
        self.client.force_authenticate(user=self.user1)
        add_resp = self.client.post(self.add_item_url, {
            'product_id': self.product_in_stock.id,
            'quantity': 1
        })
        alice_item_id = add_resp.data['cart']['items'][0]['id']

        # Bob logs in and tries to modify Alice's cart item
        self.client.force_authenticate(user=self.user2)
        item_url = reverse('cart_item_detail', kwargs={'pk': alice_item_id})

        # Bob attempts PATCH
        patch_resp = self.client.patch(item_url, {'quantity': 5})
        self.assertEqual(patch_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Bob attempts DELETE
        delete_resp = self.client.delete(item_url)
        self.assertEqual(delete_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Verify Alice's cart item remains unchanged
        self.client.force_authenticate(user=self.user1)
        alice_cart = self.client.get(self.cart_url)
        self.assertEqual(alice_cart.data['total_items'], 1)
        self.assertEqual(alice_cart.data['items'][0]['id'], alice_item_id)

    def test_cart_detail_constant_query_count_no_n_plus_one(self):
        cat2 = Category.objects.create(name='Audio Gear', slug='audio-gear')
        extra_products = [
            Product.objects.create(
                category=cat2,
                name=f'Gadget {i}',
                slug=f'gadget-{i}',
                description='Hardware item',
                price=Decimal('25.00'),
                stock=20,
                image='products/hub.jpg',
                is_active=True,
            )
            for i in range(4)
        ]

        self.client.force_authenticate(user=self.user1)
        self.client.post(self.add_item_url, {'product_id': self.product_in_stock.id, 'quantity': 1})

        with CaptureQueriesContext(connection) as queries_one_item:
            resp1 = self.client.get(self.cart_url)
        self.assertEqual(resp1.status_code, status.HTTP_200_OK)

        for p in extra_products:
            self.client.post(self.add_item_url, {'product_id': p.id, 'quantity': 2})

        with CaptureQueriesContext(connection) as queries_five_items:
            resp5 = self.client.get(self.cart_url)
        self.assertEqual(resp5.status_code, status.HTTP_200_OK)
        self.assertEqual(len(resp5.data['items']), 5)
        self.assertLessEqual(len(queries_five_items), 3)
        self.assertEqual(len(queries_one_item), len(queries_five_items))
