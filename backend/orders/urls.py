from django.urls import path
from .views import (
    CheckoutView,
    StripeWebhookView,
    VerifySessionView,
    CancelOrderView,
    OrderListView,
    OrderDetailView
)

urlpatterns = [
    path('checkout/', CheckoutView.as_view(), name='order_checkout'),
    path('webhook/stripe/', StripeWebhookView.as_view(), name='stripe_webhook'),
    path('verify-session/', VerifySessionView.as_view(), name='verify_session'),
    path('<uuid:pk>/cancel/', CancelOrderView.as_view(), name='order_cancel'),
    path('', OrderListView.as_view(), name='order_list'),
    path('<uuid:pk>/', OrderDetailView.as_view(), name='order_detail'),
]
