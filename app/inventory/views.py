from django.shortcuts import render
from django.shortcuts import redirect
from django.forms import modelformset_factory
from .models import Item, Order, OrderItem


# Create your views here.
def login(request):
    pass

def dashboard(request):
    pass

def order(request):
    items = Item.objects.all()
    return render(request, 'order.html', {'items': items})

def inventory(request):
    pass