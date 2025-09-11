from django.http import HttpResponse
from rest_framework import generics
from .models import InventoryItem
from .serializers import InventoryItemSerializer

def home(request):
    return HttpResponse("Hello, world! This is my first Django app.")

class InventoryItemListCreateAPIView(generics.ListCreateAPIView):
    queryset = InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer

class InventoryItemRetrieveUpdateDestroyAPIView(generics.RetrieveUpdateDestroyAPIView):
    queryset = InventoryItem.objects.all()
    serializer_class = InventoryItemSerializer
