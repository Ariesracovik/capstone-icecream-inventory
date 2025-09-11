from django.urls import path
from .views import InventoryItemListCreateAPIView, InventoryItemRetrieveUpdateDestroyAPIView

urlpatterns = [
    path('api/inventory/', InventoryItemListCreateAPIView.as_view(), name='inventory-list-create'),
    path('api/inventory/<int:pk>/', InventoryItemRetrieveUpdateDestroyAPIView.as_view(), name='inventory-detail'),
]
