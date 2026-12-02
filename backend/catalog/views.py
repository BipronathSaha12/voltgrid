from django.core.cache import cache
from django.db.models import Count, Q
from rest_framework import viewsets, generics
from rest_framework.permissions import AllowAny
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Category, Product, CATEGORY_LIST_CACHE_KEY
from .serializers import CategorySerializer, ProductSerializer
from .filters import ProductFilter


class CategoryListView(generics.ListAPIView):
    queryset = (
        Category.objects.annotate(
            active_product_count=Count('products', filter=Q(products__is_active=True))
        )
        .order_by('name')
    )
    serializer_class = CategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def list(self, request, *args, **kwargs):
        cached_data = cache.get(CATEGORY_LIST_CACHE_KEY)
        if cached_data is not None:
            return Response(cached_data)
        serializer = self.get_serializer(self.get_queryset(), many=True)
        cache.set(CATEGORY_LIST_CACHE_KEY, serializer.data, timeout=600)
        return Response(serializer.data)

class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public read-only ViewSet for Products.
    Zero mutation endpoints permitted.
    """
    queryset = Product.objects.filter(is_active=True).select_related('category')
    serializer_class = ProductSerializer
    permission_classes = [AllowAny]
    lookup_field = 'slug'
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_class = ProductFilter
    search_fields = ['name', 'description', 'category__name']
    ordering_fields = ['price', 'created_at', 'name', 'stock']
    ordering = ['-created_at', '-id']
