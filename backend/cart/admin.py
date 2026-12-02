from django.contrib import admin
from .models import Cart, CartItem


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    raw_id_fields = ('product',)
    fields = ('product', 'quantity', 'item_subtotal')
    readonly_fields = ('item_subtotal',)

    def item_subtotal(self, obj):
        if not obj.pk:
            return "$0.00"
        return f"${obj.subtotal:.2f}"
    item_subtotal.short_description = "Subtotal"


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'item_count', 'cart_total', 'updated_at')
    list_select_related = ('user',)
    list_per_page = 25
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [CartItemInline]

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related('items__product')

    def item_count(self, obj):
        return obj.total_items
    item_count.short_description = "Total Items"

    def cart_total(self, obj):
        return f"${obj.total_amount:.2f}"
    cart_total.short_description = "Cart Total"
