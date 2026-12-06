import hashlib
import hmac
import json
import time
import uuid
from decimal import Decimal
from unittest.mock import patch, MagicMock
from django.contrib.admin.sites import AdminSite
from django.db import connection
from django.http import StreamingHttpResponse
from django.test import RequestFactory, override_settings
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase
from catalog.models import Category, Product
from cart.models import Cart, CartItem
from .models import Order, OrderItem, ProcessedStripeEvent
from .services import fulfill_paid_order

User = get_user_model()


def generate_stripe_signature(payload_bytes, secret):
    timestamp = int(time.time())
    signed_payload = f"{timestamp}.{payload_bytes.decode('utf-8')}".encode('utf-8')
    sig = hmac.new(secret.encode('utf-8'), signed_payload, hashlib.sha256).hexdigest()
    return f"t={timestamp},v1={sig}"


class OrdersCheckoutAndStripeTests(APITestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='customer1', email='c1@example.com', password='Password123!')
        self.user2 = User.objects.create_user(username='customer2', email='c2@example.com', password='Password123!')

        self.category = Category.objects.create(name='Power & Charging', slug='power-charging')

        self.product = Product.objects.create(
            category=self.category,
            name='GaN Fast Charger',
            slug='gan-fast-charger',
            description='65W fast charger',
            price=Decimal('45.00'),
            stock=10,
            image='products/charger.jpg',
            is_active=True
        )

        self.checkout_url = reverse('order_checkout')
        self.verify_url = reverse('verify_session')
        self.orders_list_url = reverse('order_list')
        self.webhook_url = reverse('stripe_webhook')

        self.shipping_payload = {
            'full_name': 'Jane Doe',
            'address': '123 Tech Boulevard',
            'city': 'San Jose',
            'postal_code': '95110',
            'phone': '+1 (555) 012-3456',
        }

    def test_checkout_empty_cart_fails(self):
        self.client.force_authenticate(user=self.user1)
        response = self.client.post(self.checkout_url, self.shipping_payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('cart is empty', response.data['detail'].lower())

    @patch('orders.views.stripe.checkout.Session.create')
    def test_server_side_price_enforcement(self, mock_session_create):
        """
        Verify that client-supplied prices are strictly ignored;
        the server computes line amounts and total sums exclusively from PostgreSQL.
        """
        mock_session = MagicMock()
        mock_session.id = 'cs_test_server_price_123'
        mock_session.url = 'https://checkout.stripe.com/pay/cs_test_server_price_123'
        mock_session_create.return_value = mock_session

        self.client.force_authenticate(user=self.user1)
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        tampered_payload = self.shipping_payload.copy()
        tampered_payload['price'] = '1.00'
        tampered_payload['total_amount'] = '2.00'

        response = self.client.post(self.checkout_url, tampered_payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        order = Order.objects.get(id=response.data['order_id'])
        self.assertEqual(order.total_amount, Decimal('90.00'))
        self.assertEqual(order.payment_status, Order.STATUS_PENDING)
        self.assertEqual(order.stripe_checkout_session_id, 'cs_test_server_price_123')
        create_kwargs = mock_session_create.call_args.kwargs
        self.assertEqual(create_kwargs.get('allowed_payment_method_types'), ['card'])
        self.assertNotIn('payment_method_types', create_kwargs)

    @patch('orders.views.stripe.checkout.Session.create', side_effect=Exception("Stripe unavailable"))
    def test_checkout_fails_closed_in_production_when_stripe_errors(self, mock_session_create):
        """
        When DEBUG=False (production), if Stripe fails, checkout MUST NOT silently
        issue a mock session or succeed; it must roll back and return 502.
        """
        self.client.force_authenticate(user=self.user1)
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)

        response = self.client.post(self.checkout_url, self.shipping_payload)
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertEqual(Order.objects.count(), 0)

    def test_fulfill_paid_order_and_idempotency(self):
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=3)

        initial_stock = self.product.stock
        mock_session_id = f"cs_test_idempotent_{uuid.uuid4().hex}"

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('135.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id=mock_session_id,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=3
        )

        fulfilled_order = fulfill_paid_order(mock_session_id, 'pi_test_123', amount_total=13500, currency='usd')
        self.assertEqual(fulfilled_order.payment_status, Order.STATUS_PAID)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, initial_stock - 3)
        self.assertFalse(CartItem.objects.filter(cart=cart).exists())

        duplicate_fulfillment = fulfill_paid_order(mock_session_id, 'pi_test_123', amount_total=13500, currency='usd')
        self.assertEqual(duplicate_fulfillment.payment_status, Order.STATUS_PAID)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 7)

    def test_fulfill_paid_order_rejects_amount_mismatch(self):
        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('90.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_mismatch_1',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=2
        )

        with self.assertRaises(ValueError):
            fulfill_paid_order('cs_mismatch_1', 'pi_bad', amount_total=100, currency='usd')

        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_PENDING)
        self.assertEqual(self.product.stock, 10)

    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_webhook_cryptographic_signature_and_duplicate_idempotency(self):
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('90.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_webhook_valid_1',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=2
        )

        event_payload = {
            'id': 'evt_test_webhook_001',
            'type': 'checkout.session.completed',
            'data': {
                'object': {
                    'id': 'cs_webhook_valid_1',
                    'payment_intent': 'pi_webhook_001',
                    'payment_status': 'paid',
                    'amount_total': 9000,
                    'currency': 'usd',
                }
            }
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')

        # 1. Invalid signature must be rejected
        bad_resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE='t=12345,v1=deadbeef'
        )
        self.assertEqual(bad_resp.status_code, status.HTTP_400_BAD_REQUEST)

        # 2. Valid signed event succeeds and decrements stock once
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')
        ok_resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header
        )
        self.assertEqual(ok_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(ok_resp.data['status'], 'success')

        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_PAID)
        self.assertEqual(self.product.stock, 8)
        self.assertTrue(ProcessedStripeEvent.objects.filter(event_id='evt_test_webhook_001').exists())

        # 3. Duplicate event delivery returns 200 duplicate_ignored and does NOT double-decrement stock
        dup_resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dup_resp.data['status'], 'duplicate_ignored')
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 8)

    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_webhook_session_expired_marks_expired_without_stock_loss(self):
        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_expired_001',
        )
        event_payload = {
            'id': 'evt_expired_001',
            'type': 'checkout.session.expired',
            'data': {
                'object': {'id': 'cs_expired_001'}
            }
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')

        resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_EXPIRED)
        self.assertEqual(self.product.stock, 10)

        # Duplicate expired event is idempotent
        dup_resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header
        )
        self.assertEqual(dup_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(dup_resp.data['status'], 'duplicate_ignored')

    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_webhook_session_expired_does_not_override_paid_order(self):
        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_already_paid_001',
        )
        event_payload = {
            'id': 'evt_expired_paid_001',
            'type': 'checkout.session.expired',
            'data': {'object': {'id': 'cs_already_paid_001'}},
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')

        resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_PAID)

    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_webhook_payment_intent_failed_marks_failed(self):
        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_pi_failed_001',
            stripe_payment_intent_id='pi_failed_001',
        )
        event_payload = {
            'id': 'evt_pi_failed_001',
            'type': 'payment_intent.payment_failed',
            'data': {'object': {'id': 'pi_failed_001', 'metadata': {'order_id': str(order.id)}}},
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')

        resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_FAILED)

    @patch('orders.services.stripe.Refund.create')
    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_oversell_stock_underflow_issues_automatic_refund_and_preserves_stock_and_cart(self, mock_refund_create):
        """
        If another customer purchases the last units while a second customer pays,
        fulfillment must NOT clamp stock to 0 or mark Paid; it must preserve all stock,
        keep the cart intact, mark the order Refunded, and call stripe.Refund.create.
        """
        mock_refund_create.return_value = {'id': 're_oversell_123'}

        product_two = Product.objects.create(
            category=self.category,
            name='Limited Edition Dock',
            slug='limited-edition-dock',
            description='Last unit dock',
            price=Decimal('100.00'),
            stock=1,
            image='products/dock.jpg',
            is_active=True,
        )
        self.product.stock = 5
        self.product.save(update_fields=['stock'])

        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=2)
        CartItem.objects.create(cart=cart, product=product_two, quantity=2)

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('290.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_oversell_001',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=2,
        )
        OrderItem.objects.create(
            order=order,
            product=product_two,
            product_name=product_two.name,
            unit_price=product_two.price,
            quantity=2,  # Only 1 left in stock!
        )

        event_payload = {
            'id': 'evt_oversell_001',
            'type': 'checkout.session.completed',
            'data': {
                'object': {
                    'id': 'cs_oversell_001',
                    'payment_intent': 'pi_oversell_001',
                    'payment_status': 'paid',
                    'amount_total': 29000,
                    'currency': 'usd',
                }
            },
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')

        resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        order.refresh_from_db()
        self.product.refresh_from_db()
        product_two.refresh_from_db()

        self.assertEqual(order.payment_status, Order.STATUS_REFUNDED)
        self.assertEqual(order.stripe_payment_intent_id, 'pi_oversell_001')
        self.assertEqual(order.stripe_refund_id, 're_oversell_123')
        self.assertIn('Limited Edition Dock', order.internal_note)
        self.assertEqual(self.product.stock, 5)
        self.assertEqual(product_two.stock, 1)
        self.assertEqual(CartItem.objects.filter(cart=cart).count(), 2)

        mock_refund_create.assert_called_once_with(
            payment_intent='pi_oversell_001',
            idempotency_key=f'oversell-refund-{order.id}',
        )

        # Calling fulfill_paid_order again must be idempotent and not issue a duplicate refund
        fulfill_paid_order('cs_oversell_001', 'pi_oversell_001', amount_total=29000, currency='usd')
        self.assertEqual(mock_refund_create.call_count, 1)

    @patch('orders.services.stripe.Refund.create')
    @override_settings(STRIPE_WEBHOOK_SECRET='whsec_test_secret_value')
    def test_oversell_refund_api_failure_marks_oversold_needs_refund_flag(self, mock_refund_create):
        import stripe as stripe_lib

        mock_refund_create.side_effect = stripe_lib.error.APIConnectionError("Stripe network error")

        self.product.stock = 0
        self.product.save(update_fields=['stock'])

        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_oversell_fail_001',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )

        event_payload = {
            'id': 'evt_oversell_fail_001',
            'type': 'checkout.session.completed',
            'data': {
                'object': {
                    'id': 'cs_oversell_fail_001',
                    'payment_intent': 'pi_oversell_fail_001',
                    'payment_status': 'paid',
                    'amount_total': 4500,
                    'currency': 'usd',
                }
            },
        }
        body_bytes = json.dumps(event_payload).encode('utf-8')
        sig_header = generate_stripe_signature(body_bytes, 'whsec_test_secret_value')

        resp = self.client.post(
            self.webhook_url,
            data=body_bytes,
            content_type='application/json',
            HTTP_STRIPE_SIGNATURE=sig_header,
        )
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_OVERSOLD_NEEDS_REFUND)
        self.assertTrue(order.needs_manual_review)
        self.assertIn('Automatic Stripe refund failed', order.internal_note)
        self.assertEqual(self.product.stock, 0)
        self.assertEqual(CartItem.objects.filter(cart=cart).count(), 1)
        self.assertTrue(ProcessedStripeEvent.objects.filter(event_id='evt_oversell_fail_001').exists())

    @patch('orders.services.stripe.Refund.create')
    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_verify_session_returns_409_when_oversold_triggers_refund(self, mock_retrieve, mock_refund_create):
        mock_session = MagicMock()
        mock_session.payment_status = 'paid'
        mock_session.payment_intent = 'pi_verify_oversell_1'
        mock_session.amount_total = 4500
        mock_session.currency = 'usd'
        mock_retrieve.return_value = mock_session
        mock_refund_create.return_value = {'id': 're_verify_oversell_1'}

        self.product.stock = 0
        self.product.save(update_fields=['stock'])

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_verify_oversell_1',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )

        self.client.force_authenticate(user=self.user1)
        resp = self.client.post(self.verify_url, {'session_id': 'cs_verify_oversell_1'})
        self.assertEqual(resp.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(resp.data['order']['payment_status'], Order.STATUS_REFUNDED)

    @patch('orders.views.stripe.checkout.Session.retrieve')
    def test_verify_session_endpoint_fulfills_order(self, mock_retrieve):
        mock_session = MagicMock()
        mock_session.payment_status = 'paid'
        mock_session.payment_intent = 'pi_verify_123'
        mock_session.amount_total = 4500
        mock_session.currency = 'usd'
        mock_retrieve.return_value = mock_session

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_verify_123',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1
        )

        self.client.force_authenticate(user=self.user1)
        resp = self.client.post(self.verify_url, {'session_id': 'cs_verify_123'})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data['order']['payment_status'], Order.STATUS_PAID)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 9)

    def test_cancel_pending_order_marks_failed_without_reducing_stock(self):
        initial_stock = self.product.stock
        order = Order.objects.create(
            user=self.user1,
            full_name='Test',
            address='123 Road',
            city='City',
            postal_code='12345',
            phone='123456789',
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_cancel_test'
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=2
        )

        self.client.force_authenticate(user=self.user1)
        cancel_url = reverse('order_cancel', kwargs={'pk': str(order.id)})
        response = self.client.post(cancel_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.payment_status, Order.STATUS_FAILED)

        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, initial_stock)

    def test_cross_user_order_idor_isolation(self):
        order = Order.objects.create(
            user=self.user1,
            full_name='Customer 1',
            address='Private Address 1',
            city='Secret City',
            postal_code='99999',
            phone='111222333',
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
        )

        self.client.force_authenticate(user=self.user2)
        detail_url = reverse('order_detail', kwargs={'pk': str(order.id)})
        response = self.client.get(detail_url)
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        list_response = self.client.get(self.orders_list_url)
        order_ids = [o['id'] for o in list_response.data.get('results', list_response.data)]
        self.assertNotIn(str(order.id), order_ids)

    def test_record_slip_download_for_paid_order(self):
        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_slip_paid_1',
            stripe_payment_intent_id='pi_slip_paid_1',
        )
        url = reverse('order_record_slip_download', kwargs={'pk': str(order.id)})

        self.client.force_authenticate(user=self.user1)
        resp = self.client.post(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIsNotNone(resp.data['order']['receipt_downloaded_at'])
        self.assertEqual(resp.data['order']['payment_reference'], 'pi_slip_paid_1')

        order.refresh_from_db()
        self.assertIsNotNone(order.receipt_downloaded_at)

    def test_record_slip_download_rejects_unpaid_order_and_unauthorized(self):
        paid_order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_slip_paid_2',
        )
        pending_order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_slip_pending_2',
        )

        # Unauthenticated rejected
        paid_url = reverse('order_record_slip_download', kwargs={'pk': str(paid_order.id)})
        unauth_resp = self.client.post(paid_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        # Cross-user IDOR returns 404
        self.client.force_authenticate(user=self.user2)
        idor_resp = self.client.post(paid_url)
        self.assertEqual(idor_resp.status_code, status.HTTP_404_NOT_FOUND)

        # Owner cannot record slip for unpaid order
        self.client.force_authenticate(user=self.user1)
        pending_url = reverse('order_record_slip_download', kwargs={'pk': str(pending_order.id)})
        pending_resp = self.client.post(pending_url)
        self.assertEqual(pending_resp.status_code, status.HTTP_400_BAD_REQUEST)
        pending_order.refresh_from_db()
        self.assertIsNone(pending_order.receipt_downloaded_at)

    @patch('orders.views.stripe.checkout.Session.create')
    def test_stripe_session_create_runs_outside_atomic_transaction(self, mock_session_create):
        baseline_atomic_depth = len(connection.atomic_blocks)
        observed_depths = []

        def fake_create(**kwargs):
            observed_depths.append(len(connection.atomic_blocks))
            mock_session = MagicMock()
            mock_session.id = 'cs_test_no_lock_123'
            mock_session.url = 'https://checkout.stripe.com/pay/cs_test_no_lock_123'
            return mock_session

        mock_session_create.side_effect = fake_create

        self.client.force_authenticate(user=self.user1)
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)

        response = self.client.post(self.checkout_url, self.shipping_payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(observed_depths, [baseline_atomic_depth])

    @patch('orders.views.stripe.checkout.Session.expire')
    @patch('orders.views.stripe.checkout.Session.create')
    def test_checkout_aborts_and_expires_session_on_midflight_stock_loss(self, mock_create, mock_expire):
        def deplete_stock_during_stripe(**kwargs):
            Product.objects.filter(id=self.product.id).update(stock=0)
            mock_session = MagicMock()
            mock_session.id = 'cs_test_raced_123'
            mock_session.url = 'https://checkout.stripe.com/pay/cs_test_raced_123'
            return mock_session

        mock_create.side_effect = deplete_stock_during_stripe

        self.client.force_authenticate(user=self.user1)
        cart, _ = Cart.objects.get_or_create(user=self.user1)
        CartItem.objects.create(cart=cart, product=self.product, quantity=1)

        response = self.client.post(self.checkout_url, self.shipping_payload)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Order.objects.count(), 0)
        mock_expire.assert_called_once_with('cs_test_raced_123')

    def test_order_admin_export_csv_uses_streaming_response(self):
        from .admin import OrderAdmin

        order = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_csv_stream_1',
        )
        admin_instance = OrderAdmin(Order, AdminSite())
        request = RequestFactory().get('/admin/orders/order/')
        response = admin_instance.export_orders_csv(request, Order.objects.filter(id=order.id))

        self.assertIsInstance(response, StreamingHttpResponse)
        csv_body = b"".join(response.streaming_content).decode('utf-8')
        self.assertIn(str(order.id), csv_body)
        self.assertIn('Paid', csv_body)

    def test_prune_stale_records_expires_pending_orders_webhooks_and_tokens(self):
        from datetime import timedelta
        from io import StringIO
        from django.core.management import call_command
        from django.utils import timezone
        from rest_framework_simplejwt.token_blacklist.models import OutstandingToken

        now = timezone.now()
        old_pending = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_stale_pending',
        )
        Order.objects.filter(id=old_pending.id).update(created_at=now - timedelta(hours=30))

        fresh_pending = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PENDING,
            stripe_checkout_session_id='cs_fresh_pending',
        )
        old_paid = Order.objects.create(
            user=self.user1,
            **self.shipping_payload,
            total_amount=Decimal('45.00'),
            payment_status=Order.STATUS_PAID,
            stripe_checkout_session_id='cs_old_paid',
        )
        Order.objects.filter(id=old_paid.id).update(created_at=now - timedelta(hours=72))

        old_evt = ProcessedStripeEvent.objects.create(event_id='evt_old_1', event_type='checkout.session.completed')
        ProcessedStripeEvent.objects.filter(event_id=old_evt.event_id).update(processed_at=now - timedelta(days=100))
        fresh_evt = ProcessedStripeEvent.objects.create(event_id='evt_fresh_1', event_type='checkout.session.completed')

        OutstandingToken.objects.create(
            user=self.user1,
            jti=uuid.uuid4().hex,
            token='expired.jwt.token',
            created_at=now - timedelta(days=10),
            expires_at=now - timedelta(days=1),
        )

        # Dry run leaves everything untouched
        dry_out = StringIO()
        call_command('prune_stale_records', '--dry-run', stdout=dry_out)
        old_pending.refresh_from_db()
        self.assertEqual(old_pending.payment_status, Order.STATUS_PENDING)
        self.assertTrue(ProcessedStripeEvent.objects.filter(event_id='evt_old_1').exists())

        # Actual run prunes stale rows cleanly
        out = StringIO()
        call_command('prune_stale_records', '--pending-hours', '24', '--webhook-days', '90', stdout=out)

        old_pending.refresh_from_db()
        fresh_pending.refresh_from_db()
        old_paid.refresh_from_db()
        self.assertEqual(old_pending.payment_status, Order.STATUS_FAILED)
        self.assertEqual(fresh_pending.payment_status, Order.STATUS_PENDING)
        self.assertEqual(old_paid.payment_status, Order.STATUS_PAID)
        self.assertFalse(ProcessedStripeEvent.objects.filter(event_id='evt_old_1').exists())
        self.assertTrue(ProcessedStripeEvent.objects.filter(event_id='evt_fresh_1').exists())
        self.assertEqual(OutstandingToken.objects.count(), 0)
