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

    
    if request.method == "POST":
            order = Order.objects.create(user=request.user)

            for item in items:
                quantity_str = request.POST.get(f"quantity_{item.item_id}")
                try:
                    quantity = int(quantity_str)
                except (TypeError, ValueError):
                    quantity = 0

                if quantity > 0:
                    OrderItem.objects.create(
                        order=order,
                        item=item,
                        quantity=quantity,
                        price_at_time=item.price
                    )

            order.recalc_total()
            order.save()
            # have a success page redirect?

    return render(request, 'order.html', {'items': items})

def inventory(request):
    pass