from django.shortcuts import render
from django.shortcuts import redirect
from django.forms import modelformset_factory
from .models import Item, Order, OrderItem, User


# Create your views here.
def login(request):
    pass

def dashboard(request):
    pass

def order(request):
    items = Item.objects.all()

    # Updates Order and OrderItem tables with items selected greater than zero
    if request.method == "POST":
        user = User.objects.get(user_id=3) # Placeholder User ID of the admin carl
        order = Order.objects.create(user=user) # need to have user login for this feature / user is placeholder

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
        return redirect("success")

    return render(request, 'order.html', {'items': items})

def inventory(request):
    pass

def success(request):
    return render(request, 'success.html')