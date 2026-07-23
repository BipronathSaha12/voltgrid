from django.urls import path
from .views import CartDetailView, CartItemCreateView, CartItemUpdateDeleteView, CartClearView

urlpatterns = [
    path('', CartDetailView.as_view(), name='cart_detail'),
    path('items/', CartItemCreateView.as_view(), name='cart_item_create'),
    path('items/<int:pk>/', CartItemUpdateDeleteView.as_view(), name='cart_item_detail'),
    path('clear/', CartClearView.as_view(), name='cart_clear'),
]
