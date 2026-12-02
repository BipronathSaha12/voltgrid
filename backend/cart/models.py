from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from catalog.models import Product

class Cart(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='cart')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Cart of {self.user.username}"

    @property
    def total_amount(self):
        if 'items' in getattr(self, '_prefetched_objects_cache', {}):
            items = self.items.all()
        else:
            items = self.items.select_related('product').all()
        return sum(item.subtotal for item in items)

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveIntegerField(default=1, validators=[MinValueValidator(1)])

    class Meta:
        unique_together = ('cart', 'product')
        ordering = ['id']
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='cartitem_quantity_gte_1',
            ),
        ]

    def __str__(self):
        return f"{self.quantity}x {self.product.name} in cart #{self.cart.id}"

    @property
    def subtotal(self):
        return self.product.price * self.quantity
