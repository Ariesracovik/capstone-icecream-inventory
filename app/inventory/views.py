from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from rest_framework import viewsets
from .models import Item
from .serializers import ItemSerializer


# -------------------------------
# REST API: Item ViewSet
# -------------------------------
class ItemViewSet(viewsets.ModelViewSet):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer


# -------------------------------
# User Login View
# -------------------------------
def user_login(request):
    if request.method == "POST":
        username = request.POST.get("username")
        password = request.POST.get("password")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            return redirect("report")  # go to report after login
        else:
            return render(request, "login.html", {"error": "Invalid username or password"})

    return render(request, "login.html")


# -------------------------------
# User Logout View
# -------------------------------
def user_logout(request):
    logout(request)
    return redirect("login")


# -------------------------------
# Report Generator (protected)
# -------------------------------
@login_required
def report_generator(request):
    items = Item.objects.all()
    report = None

    if request.method == "POST":
        flavor = request.POST.get("flavor")  # get the flavor input from the form
        if flavor:
            items = items.filter(name__icontains=flavor)  # filter by flavor
            report = f"Report for flavor: {flavor}"
        else:
            report = f"Total items in inventory: {items.count()}"

    return render(request, "report.html", {
        "items": items,
        "report": report
    })

# -------------------------------
# Item List Page (protected)
# -------------------------------
@login_required
def item_list(request):
    items = Item.objects.all()
    return render(request, "item_list.html", {"items": items})


# Imports for the order form --under further review Brandon
from django.shortcuts import render
from django.shortcuts import redirect
from django.forms import modelformset_factory
from .models import Item, Order, OrderItem, User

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

def success(request):
    return render(request, 'success.html')