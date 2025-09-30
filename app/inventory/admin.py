from django.contrib import admin
from .models import User, Item, Order, OrderItem, Report, Payment

# Register your models here.
admin.site.register(User)
admin.site.register(Item)
admin.site.register(Order)
admin.site.register(OrderItem)
admin.site.register(Report)
admin.site.register(Payment)