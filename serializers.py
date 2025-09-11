from rest_framework import serializers
from .models import InventoryItem  # Import your model

class InventoryItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = InventoryItem
        fields = '__all__'
