from rest_framework import serializers
from .models import Category, Product

class CategorySummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ('id', 'name', 'slug', 'description', 'product_count', 'created_at')

    def get_product_count(self, obj):
        if hasattr(obj, 'active_product_count'):
            return obj.active_product_count
        return obj.products.filter(is_active=True).count()


class ProductSerializer(serializers.ModelSerializer):
    category = CategorySummarySerializer(read_only=True)
    in_stock = serializers.BooleanField(read_only=True)
    image_url = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = (
            'id', 'category', 'name', 'slug', 'description',
            'price', 'stock', 'in_stock', 'image', 'image_url',
            'is_active', 'created_at', 'updated_at'
        )

    def get_image_url(self, obj):
        if not obj.image:
            return None
        request = self.context.get('request')
        if request is not None:
            return request.build_absolute_uri(obj.image.url)
        return obj.image.url
