from django.db import models

# Create your models here.
from django.db import models

class InventoryItem(models.Model):
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50)  # e.g. flavor, cone, topping
    stock_quantity = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=6, decimal_places=2)  # price per unit
    reorder_threshold = models.IntegerField(default=10)  # when to trigger low stock alert

    def __str__(self):
        return self.name
