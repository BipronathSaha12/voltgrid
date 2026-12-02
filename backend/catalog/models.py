from django.core.cache import cache
from django.contrib.postgres.indexes import GinIndex, OpClass
from django.db import models
from django.db.models.functions import Upper
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.core.validators import MinValueValidator
from django.core.exceptions import ValidationError
from decimal import Decimal
import os

CATEGORY_LIST_CACHE_KEY = "voltgrid:catalog:categories:v1"

def validate_image_file(image):
    """
    Validates file extension and size (must be <= 2MB).
    """
    max_size = 2 * 1024 * 1024  # 2MB
    if image.size > max_size:
        raise ValidationError(f"Image file size cannot exceed 2MB. Current size is {image.size / (1024 * 1024):.2f}MB.")
    
    ext = os.path.splitext(image.name)[1].lower()
    valid_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    if ext not in valid_extensions:
        raise ValidationError(f"Unsupported file extension '{ext}'. Allowed extensions are: {', '.join(valid_extensions)}.")

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, db_index=True)
    description = models.TextField(blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']
        indexes = [
            GinIndex(
                OpClass(Upper('name'), name='gin_trgm_ops'),
                name='catalog_cat_upper_name_trgm',
            ),
        ]

    def __str__(self):
        return self.name

class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, db_index=True)
    description = models.TextField()
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
        db_index=True,
    )
    stock = models.PositiveIntegerField(default=0, db_index=True)
    image = models.ImageField(upload_to='products/', validators=[validate_image_file])
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
        indexes = [
            models.Index(fields=['is_active', '-created_at', '-id']),
            models.Index(fields=['category', 'is_active']),
            GinIndex(
                OpClass(Upper('name'), name='gin_trgm_ops'),
                name='catalog_prod_upper_name_trgm',
            ),
            GinIndex(
                OpClass(Upper('description'), name='gin_trgm_ops'),
                name='catalog_prod_upper_desc_trgm',
            ),
        ]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(price__gte=Decimal('0.01')),
                name='product_price_gte_0_01',
            ),
        ]

    def __str__(self):
        return f"{self.name} (${self.price})"

    @property
    def in_stock(self):
        return self.stock > 0


@receiver([post_save, post_delete], sender=Category)
def invalidate_category_list_cache(sender, **kwargs):
    cache.delete(CATEGORY_LIST_CACHE_KEY)
