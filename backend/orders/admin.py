from django.contrib import admin
from django.utils.html import format_html
from .models import Order, OrderItem, ProcessedStripeEvent

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity', 'item_subtotal')
    can_delete = False

    def item_subtotal(self, obj):
        return f"${obj.subtotal:.2f}"
    item_subtotal.short_description = "Subtotal"

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id_short', 'user', 'full_name', 'total_display', 'status_badge', 'created_at')
    list_filter = ('payment_status', 'created_at')
    search_fields = ('id', 'user__username', 'user__email', 'full_name', 'phone', 'stripe_checkout_session_id')
    readonly_fields = (
        'id', 'user', 'total_amount',
        'stripe_checkout_session_id', 'stripe_payment_intent_id',
        'created_at', 'updated_at'
    )
    inlines = [OrderItemInline]
    ordering = ('-created_at',)

    fieldsets = (
        ('Order Identification', {
            'fields': ('id', 'user', 'payment_status', 'total_amount')
        }),
        ('Shipping Information', {
            'fields': ('full_name', 'address', 'city', 'postal_code', 'phone')
        }),
        ('Stripe Payment Credentials (Audit)', {
            'fields': ('stripe_checkout_session_id', 'stripe_payment_intent_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def id_short(self, obj):
        return str(obj.id)[:8] + "..."
    id_short.short_description = "Order ID"

    def total_display(self, obj):
        return f"${obj.total_amount:.2f}"
    total_display.short_description = "Total"

    def status_badge(self, obj):
        if obj.payment_status == Order.STATUS_PAID:
            return format_html(
                '<span style="background-color: #dcfce7; color: #15803d; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">PAID</span>'
            )
        elif obj.payment_status == Order.STATUS_FAILED:
            return format_html(
                '<span style="background-color: #fee2e2; color: #b91c1c; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">FAILED</span>'
            )
        return format_html(
            '<span style="background-color: #fef3c7; color: #b45309; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">PENDING</span>'
        )
    status_badge.short_description = "Payment Status"

@admin.register(ProcessedStripeEvent)
class ProcessedStripeEventAdmin(admin.ModelAdmin):
    list_display = ('event_id', 'event_type', 'processed_at')
    search_fields = ('event_id', 'event_type')
    readonly_fields = ('event_id', 'event_type', 'processed_at')
