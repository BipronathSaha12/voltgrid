import csv
from django.contrib import admin
from django.http import StreamingHttpResponse
from django.utils.html import format_html
from .models import Order, OrderItem, ProcessedStripeEvent


class _CsvEcho:
    """Line-buffer shim enabling zero-copy csv.writer streaming."""

    def write(self, value):
        return value


class SlipDownloadedFilter(admin.SimpleListFilter):
    title = "Payment slip"
    parameter_name = "slip_downloaded"

    def lookups(self, request, model_admin):
        return (
            ("yes", "Slip downloaded"),
            ("no", "Not yet downloaded"),
        )

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(receipt_downloaded_at__isnull=False)
        if self.value() == "no":
            return queryset.filter(receipt_downloaded_at__isnull=True)
        return queryset


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    raw_id_fields = ('product',)
    readonly_fields = ('product', 'product_name', 'unit_price', 'quantity', 'item_subtotal')
    can_delete = False

    def item_subtotal(self, obj):
        if not obj.pk:
            return "$0.00"
        return f"${obj.subtotal:.2f}"
    item_subtotal.short_description = "Subtotal"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'id_short',
        'user',
        'full_name',
        'total_display',
        'status_badge',
        'needs_manual_review',
        'slip_status',
        'created_at',
    )
    list_filter = ('payment_status', 'needs_manual_review', SlipDownloadedFilter, 'created_at')
    list_select_related = ('user',)
    list_per_page = 25
    search_fields = ('id', 'user__username', 'user__email', 'full_name', 'phone', 'stripe_checkout_session_id', 'stripe_refund_id')
    readonly_fields = (
        'id', 'user', 'total_amount',
        'stripe_checkout_session_id', 'stripe_payment_intent_id', 'stripe_refund_id',
        'needs_manual_review', 'internal_note',
        'receipt_downloaded_at', 'created_at', 'updated_at'
    )
    inlines = [OrderItemInline]
    ordering = ('-created_at',)
    actions = ('export_orders_csv',)

    fieldsets = (
        ('Order Identification', {
            'fields': ('id', 'user', 'payment_status', 'total_amount')
        }),
        ('Oversell & Refund Audit', {
            'fields': ('needs_manual_review', 'internal_note', 'stripe_refund_id'),
        }),
        ('Shipping Information', {
            'fields': ('full_name', 'address', 'city', 'postal_code', 'phone')
        }),
        ('Stripe Payment Credentials (Audit)', {
            'fields': ('stripe_checkout_session_id', 'stripe_payment_intent_id'),
            'classes': ('collapse',)
        }),
        ('Timestamps & Receipt Audit', {
            'fields': ('receipt_downloaded_at', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    @admin.action(description="Export selected orders to CSV")
    def export_orders_csv(self, request, queryset):
        writer = csv.writer(_CsvEcho())

        def row_generator():
            yield writer.writerow([
                'Order ID', 'Username', 'Customer Name', 'City',
                'Total (USD)', 'Payment Status', 'Slip Downloaded At', 'Created At'
            ])
            for order in queryset.select_related('user').iterator(chunk_size=1000):
                yield writer.writerow([
                    str(order.id),
                    order.user.username,
                    order.full_name,
                    order.city,
                    f"{order.total_amount:.2f}",
                    order.payment_status,
                    order.receipt_downloaded_at.isoformat() if order.receipt_downloaded_at else '',
                    order.created_at.isoformat(),
                ])

        response = StreamingHttpResponse(row_generator(), content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="voltgrid-orders.csv"'
        return response

    def id_short(self, obj):
        return str(obj.id)[:8] + "..."
    id_short.short_description = "Order ID"

    def total_display(self, obj):
        return f"${obj.total_amount:.2f}"
    total_display.short_description = "Total"

    def slip_status(self, obj):
        if obj.receipt_downloaded_at:
            return format_html(
                '<span style="background-color: #dbeafe; color: #1d4ed8; font-weight: 600; padding: 3px 8px; border-radius: 9999px; font-size: 11px;">SLIP DOWNLOADED</span>'
            )
        return format_html('<span style="color: #475569; font-size: 11px;">Not downloaded</span>')
    slip_status.short_description = "Payment Slip"

    def status_badge(self, obj):
        if obj.payment_status == Order.STATUS_PAID:
            return format_html(
                '<span style="background-color: #dcfce7; color: #15803d; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">PAID</span>'
            )
        elif obj.payment_status == Order.STATUS_REFUNDED:
            return format_html(
                '<span style="background-color: #e0e7ff; color: #3730a3; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">REFUNDED (OVERSELL)</span>'
            )
        elif obj.payment_status == Order.STATUS_OVERSOLD_NEEDS_REFUND:
            return format_html(
                '<span style="background-color: #fecaca; color: #991b1b; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">OVERSOLD - NEEDS REFUND</span>'
            )
        elif obj.payment_status == Order.STATUS_EXPIRED:
            return format_html(
                '<span style="background-color: #f1f5f9; color: #475569; font-weight: 700; padding: 4px 10px; border-radius: 9999px; font-size: 11px;">EXPIRED</span>'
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
    list_per_page = 25
    show_full_result_count = False
    date_hierarchy = 'processed_at'
    search_fields = ('event_id', 'event_type')
    readonly_fields = ('event_id', 'event_type', 'processed_at')
