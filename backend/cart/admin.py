from django.contrib import admin
from .models import Cart, CartItem

class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    fields = ('product', 'quantity', 'item_subtotal')
    readonly_fields = ('item_subtotal',)

    def item_subtotal(self, obj):
        return f"${obj.subtotal:.2f}"
    item_subtotal.short_description = "Subtotal"

@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'item_count', 'cart_total', 'updated_at')
    search_fields = ('user__username', 'user__email')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [CartItemInline]

    def item_count(self, obj):
        return obj.total_items
    item_count.short_description = "Total Items"

    def cart_total(self, obj):
        return f"${obj.total_amount:.2f}"
    cart_total.short_description = "Cart Total"
