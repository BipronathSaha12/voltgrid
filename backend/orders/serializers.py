from rest_framework import serializers
from .models import Order, OrderItem
from accounts.serializers import UserSerializer


class OrderItemSerializer(serializers.ModelSerializer):
    subtotal = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    product_slug = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = ('id', 'product', 'product_slug', 'product_name', 'unit_price', 'quantity', 'subtotal')
        read_only_fields = ('id', 'product', 'product_slug', 'product_name', 'unit_price', 'quantity', 'subtotal')

    def get_product_slug(self, obj):
        return obj.product.slug if obj.product else None


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    user = UserSerializer(read_only=True)
    payment_reference = serializers.SerializerMethodField()

    class Meta:
        model = Order
        fields = (
            'id', 'user', 'full_name', 'address', 'city',
            'postal_code', 'phone', 'total_amount', 'payment_status',
            'stripe_checkout_session_id', 'payment_reference',
            'receipt_downloaded_at', 'created_at', 'updated_at',
            'items'
        )
        read_only_fields = (
            'id', 'user', 'total_amount', 'payment_status',
            'stripe_checkout_session_id', 'payment_reference',
            'receipt_downloaded_at', 'created_at', 'updated_at',
            'items'
        )

    def get_payment_reference(self, obj):
        return obj.stripe_payment_intent_id or None


class CheckoutRequestSerializer(serializers.Serializer):
    full_name = serializers.CharField(max_length=255)
    address = serializers.CharField()
    city = serializers.CharField(max_length=100)
    postal_code = serializers.CharField(max_length=20)
    phone = serializers.CharField(max_length=30)
