from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import Category, Product

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'product_count', 'created_at')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'slug')
    ordering = ('name',)

    def product_count(self, obj):
        return obj.products.count()
    product_count.short_description = "Products"

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('thumbnail_preview', 'name', 'category', 'price', 'stock_indicator', 'stock', 'is_active', 'updated_at')
    list_filter = ('category', 'is_active', 'created_at')
    search_fields = ('name', 'slug', 'description', 'category__name')
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('thumbnail_preview_large', 'created_at', 'updated_at')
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

    def thumbnail_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 44px; height: 44px; object-fit: cover; border-radius: 6px; border: 1px solid #e2e8f0;" />',
                obj.image.url
            )
        return format_html('<span style="color: #94a3b8; font-size: 11px;">No image</span>')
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
