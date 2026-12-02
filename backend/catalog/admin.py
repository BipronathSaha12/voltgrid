from django.contrib import admin
from django.db.models import Count, F
from django.utils.html import format_html
from .models import Category, Product


class StockLevelFilter(admin.SimpleListFilter):
    title = "Stock level"
    parameter_name = "stock_level"

    def lookups(self, request, model_admin):
        return (
            ("in_stock", "In stock (> 5)"),
            ("low_stock", "Low stock (1 - 5)"),
            ("out_of_stock", "Out of stock (0)"),
        )

    def queryset(self, request, queryset):
        value = self.value()
        if value == "in_stock":
            return queryset.filter(stock__gt=5)
        if value == "low_stock":
            return queryset.filter(stock__gte=1, stock__lte=5)
        if value == "out_of_stock":
            return queryset.filter(stock=0)
        return queryset


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'product_count', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')
    ordering = ('name',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_product_count=Count('products'))

    def product_count(self, obj):
        return getattr(obj, '_product_count', obj.products.count())
    product_count.short_description = "Products"
    product_count.admin_order_field = '_product_count'


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'thumbnail_preview',
        'name',
        'category',
        'price',
        'stock_indicator',
        'stock',
        'is_active',
        'updated_at',
    )
    list_editable = ('price', 'stock', 'is_active')
    list_filter = ('category', StockLevelFilter, 'is_active', 'created_at')
    search_fields = ('name', 'slug', 'description', 'category__name')
    list_select_related = ('category',)
    list_per_page = 25
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('thumbnail_preview_large', 'created_at', 'updated_at')
    actions = ('restock_add_20', 'mark_out_of_stock', 'activate_products', 'deactivate_products')
    fieldsets = (
        ('Overview', {
            'fields': ('name', 'slug', 'category', 'description')
        }),
        ('Pricing & Inventory', {
            'fields': ('price', 'stock', 'is_active')
        }),
        ('Imagery', {
            'fields': ('image', 'thumbnail_preview_large')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    @admin.action(description="Restock selected products (+20 units)")
    def restock_add_20(self, request, queryset):
        updated = queryset.update(stock=F('stock') + 20)
        self.message_user(request, f"Added 20 stock units to {updated} product(s).")

    @admin.action(description="Mark selected products Out of Stock (0)")
    def mark_out_of_stock(self, request, queryset):
        updated = queryset.update(stock=0)
        self.message_user(request, f"Marked {updated} product(s) as out of stock.")

    @admin.action(description="Activate selected products")
    def activate_products(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"Activated {updated} product(s).")

    @admin.action(description="Deactivate selected products")
    def deactivate_products(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"Deactivated {updated} product(s).")

    def thumbnail_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 44px; height: 44px; object-fit: cover; border-radius: 6px; border: 1px solid #e2e8f0;" />',
                obj.image.url
            )
        return format_html('<span style="color: #475569; font-size: 11px;">No image</span>')
    thumbnail_preview.short_description = "Preview"

    def thumbnail_preview_large(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 280px; max-height: 280px; object-fit: contain; border-radius: 8px; border: 1px solid #cbd5e1;" />',
                obj.image.url
            )
        return "No image uploaded."
    thumbnail_preview_large.short_description = "Image Preview"

    def stock_indicator(self, obj):
        if obj.stock == 0:
            return format_html(
                '<span style="background-color: #fee2e2; color: #b91c1c; font-weight: 700; padding: 3px 8px; border-radius: 9999px; font-size: 11px;">OUT OF STOCK</span>'
            )
        elif obj.stock <= 5:
            return format_html(
                '<span style="background-color: #fef3c7; color: #b45309; font-weight: 600; padding: 3px 8px; border-radius: 9999px; font-size: 11px;">LOW STOCK ({})</span>',
                obj.stock
            )
        return format_html(
            '<span style="background-color: #dcfce7; color: #15803d; font-weight: 600; padding: 3px 8px; border-radius: 9999px; font-size: 11px;">IN STOCK ({})</span>',
            obj.stock
        )
    stock_indicator.short_description = "Status"
