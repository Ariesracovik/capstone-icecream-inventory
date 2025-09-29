from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from .models import Flavor
from .forms import FlavorForm
from .models import Item, Order, OrderItem, User


@login_required
def home(request):
    stats = {
        "flavors": Flavor.objects.count(),
        "low_stock": Flavor.objects.filter(units_in_stock__lte=models.F("reorder_level")).count(),
        "total_units": Flavor.objects.filter(is_active=True).aggregate(total=models.Sum("units_in_stock"))["total"] or 0,
    }
    return render(request, "inventory/home.html", {"title": "Home", "stats": stats})

@login_required
def orders(request):
    return render(request, "inventory/orders.html", {"title": "Orders"})

@login_required
def flavor_list(request):
    q = request.GET.get("q", "").strip()
    qs = Flavor.objects.all()
    if q:
        qs = qs.filter(name__icontains=q) | qs.filter(sku__icontains=q)
    return render(request, "inventory/flavor_list.html", {"flavors": qs, "q": q})

@login_required
def flavor_create(request):
    form = FlavorForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save(); return redirect("inventory")
    return render(request, "inventory/flavor_form.html", {"form": form, "mode": "Create"})

@login_required
def flavor_edit(request, pk):
    obj = get_object_or_404(Flavor, pk=pk)
    form = FlavorForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save(); return redirect("inventory")
    return render(request, "inventory/flavor_form.html", {"form": form, "mode": "Edit"})

@login_required
def flavor_delete(request, pk):
    obj = get_object_or_404(Flavor, pk=pk)
    if request.method == "POST":
        obj.delete(); return redirect("inventory")
    return render(request, "inventory/flavor_confirm_delete.html", {"flavor": obj})

def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            # auto-login after signup (optional)
            auth_login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})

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

# Binita's code for report.html render'
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.contrib.auth.forms import AuthenticationForm
from django.utils.timezone import now, timedelta
from .models import Item, Sale
import csv

# Login view
def login_view(request):
    if request.user.is_authenticated:
        return redirect('report')
    
    form = AuthenticationForm(request, data=request.POST or None)
    
    if request.method == 'POST' and form.is_valid():
        user = form.get_user()
        login(request, user)
        return redirect('report')
    
    return render(request, 'login.html', {'form': form})

# Logout view
def logout_view(request):
    logout(request)
    return redirect('login')

# Report view
@login_required
def report_view(request):
    today = now().date()
    week_ago = today - timedelta(days=7)
    
    today_sales = Sale.objects.filter(created_at__date=today)
    week_sales = Sale.objects.filter(created_at__date__gte=week_ago)
    
    return render(request, 'report.html', {
        'today_sales': today_sales,
        'week_sales': week_sales,
    })

# Export sales to CSV
@login_required
def export_sales_csv(request):
    response = HttpResponse(
        content_type='text/csv',
        headers={'Content-Disposition': 'attachment; filename="sales.csv"'},
    )
    writer = csv.writer(response)
    writer.writerow(['Item', 'Quantity', 'Price', 'Total', 'Date'])
    
    sales = Sale.objects.all().order_by('-created_at')
    for sale in sales:
        writer.writerow([
            sale.item.name,
            sale.quantity,
            sale.item.price,
            sale.quantity * sale.item.price,
            sale.created_at.strftime('%b %d, %Y %H:%M')
        ])
    
    return response