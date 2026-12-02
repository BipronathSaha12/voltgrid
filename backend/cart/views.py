from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from rest_framework import views, status, permissions
from rest_framework.response import Response
from .models import Cart, CartItem
from .serializers import CartSerializer
from catalog.models import Product

_CART_ITEMS_PREFETCH = Prefetch(
    'items',
    queryset=CartItem.objects.select_related('product__category').order_by('id'),
)


def _get_prefetched_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return Cart.objects.prefetch_related(_CART_ITEMS_PREFETCH).get(id=cart.id)


def _reload_prefetched_cart(cart_id):
    return Cart.objects.prefetch_related(_CART_ITEMS_PREFETCH).get(id=cart_id)


class CartDetailView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        cart = _get_prefetched_cart(request.user)
        serializer = CartSerializer(cart, context={'request': request})
        return Response(serializer.data)


class CartItemCreateView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        raw_product_id = request.data.get('product_id')
        try:
            product_id = int(raw_product_id)
            if product_id < 1:
                raise ValueError
        except (ValueError, TypeError):
            return Response(
                {"detail": "A valid positive integer product_id is required."},
                status=status.HTTP_400_BAD_REQUEST
            )

        try:
            quantity = int(request.data.get('quantity', 1))
        except (ValueError, TypeError):
            return Response(
                {"detail": "Quantity must be an integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        if quantity < 1:
            return Response(
                {"detail": "Quantity must be at least 1."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            product = get_object_or_404(
                Product.objects.select_for_update(),
                id=product_id,
                is_active=True
            )

            if product.stock == 0:
                return Response(
                    {"detail": f"'{product.name}' is currently out of stock."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            cart, _ = Cart.objects.get_or_create(user=request.user)
            cart_item = CartItem.objects.select_for_update().filter(
                cart=cart,
                product=product
            ).first()
            created = cart_item is None
            current_qty = cart_item.quantity if cart_item else 0

            new_quantity = current_qty + quantity
            if new_quantity > product.stock:
                allowed_add = max(0, product.stock - current_qty)
                if allowed_add == 0:
                    return Response(
                        {"detail": f"Cannot add more. You already have the maximum available stock ({product.stock}) in your cart."},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                if cart_item:
                    cart_item.quantity = product.stock
                    cart_item.save(update_fields=['quantity'])
                else:
                    CartItem.objects.create(cart=cart, product=product, quantity=product.stock)
                return Response(
                    {
                        "detail": f"Added {allowed_add} item(s). Quantity capped at live stock level ({product.stock}).",
                        "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
                    },
                    status=status.HTTP_200_OK
                )

            if cart_item:
                cart_item.quantity = new_quantity
                cart_item.save(update_fields=['quantity'])
            else:
                CartItem.objects.create(cart=cart, product=product, quantity=new_quantity)

        return Response(
            {
                "detail": f"Added {product.name} to cart.",
                "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
            },
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )


class CartItemUpdateDeleteView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        try:
            quantity = int(request.data.get('quantity'))
        except (ValueError, TypeError):
            return Response(
                {"detail": "Quantity must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            cart = get_object_or_404(Cart, user=request.user)
            cart_item = get_object_or_404(
                CartItem.objects.select_for_update().select_related('product'),
                id=pk,
                cart=cart
            )

            if quantity <= 0:
                cart_item.delete()
                return Response(
                    {
                        "detail": "Item removed from cart.",
                        "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
                    },
                    status=status.HTTP_200_OK
                )

            product = cart_item.product
            if product.stock == 0:
                return Response(
                    {"detail": f"'{product.name}' is currently out of stock."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            if quantity > product.stock:
                return Response(
                    {"detail": f"Requested quantity ({quantity}) exceeds available stock ({product.stock})."},
                    status=status.HTTP_400_BAD_REQUEST
                )

            cart_item.quantity = quantity
            cart_item.save(update_fields=['quantity'])

        return Response(
            {
                "detail": "Cart item updated.",
                "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )

    def delete(self, request, pk):
        cart = get_object_or_404(Cart, user=request.user)
        cart_item = get_object_or_404(CartItem, id=pk, cart=cart)
        cart_item.delete()

        return Response(
            {
                "detail": "Item removed from cart.",
                "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )


class CartClearView(views.APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        return Response(
            {
                "detail": "Cart cleared.",
                "cart": CartSerializer(_reload_prefetched_cart(cart.id), context={'request': request}).data
            },
            status=status.HTTP_200_OK
        )
