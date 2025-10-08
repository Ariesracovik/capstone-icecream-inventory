from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db import models, transaction
from django.http import HttpResponse, Http404
from django.contrib.auth import authenticate, login, logout
from .models import Flavor, Item, Order, OrderItem, User, Report, ReportType, OrderStatus
from .forms import FlavorForm
from .services import (
    generate_sales_report,
    generate_inventory_report,
    generate_low_stock_report,
)
from datetime import datetime, timedelta
import json
import csv
import io
from django.contrib.auth import logout
from django.contrib import messages
from django.shortcuts import redirect
from decimal import Decimal
from django.db.models import Sum


# Utility to safely get the current user
def get_current_user(request):
    # This assumes request.user is linked to your custom User model or can be treated as such
    return request.user 

def logout_then_login_with_message(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("login")

# -------------------------
# Dashboard / Home
# -------------------------
@login_required
def home(request):
    stats = {
        "flavors": Flavor.objects.count(), 
        "low_stock": Item.objects.filter(
            stock_quantity__lte=models.F("reorder_threshold")
        ).count(),
        "total_units": Item.objects.filter(category='flavor').aggregate(
            total=models.Sum("stock_quantity")
        )["total"]
        or 0,
    }
    return render(request, "inventory/home.html", {"title": "Home", "stats": stats})


@login_required
def orders(request):
    """
    Fetches the list of all historical orders (Orders History)
    """
    all_orders = Order.objects.all().order_by('-created_at')
    
    # Annotate orders with total item count for display on the list page
    for order in all_orders:
        # Use the related_name 'items' defined in OrderItem model
        order.total_items = order.items.aggregate(Sum('quantity'))['quantity__sum'] or 0

    return render(request, "inventory/orders.html", {"title": "Orders", "orders": all_orders})


@login_required
def order_detail(request, order_id):
    """
    Displays the details of a single order, including all purchased items.
    """
    # Use select_related to optimize fetching the related User
    order = get_object_or_404(Order.objects.select_related('user'), pk=order_id)
    
    # Use select_related to optimize fetching the related Item for each OrderItem
    order_items = order.items.select_related('item')
    
    # Calculate the total quantity of items
    total_quantity = order_items.aggregate(Sum('quantity'))['quantity__sum'] or 0

    context = {
        'title': f'Order #{order.order_id} Details',
        'order': order,
        'order_items': order_items,
        'total_quantity': total_quantity,
    }
    return render(request, "inventory/order_detail.html", context)


# -------------------------
# Flavor CRUD (retained from your original code)
# -------------------------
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
        form.save()
        return redirect("inventory")
    return render(request, "inventory/flavor_form.html", {"form": form, "mode": "Create"})


@login_required
def flavor_edit(request, pk):
    obj = get_object_or_404(Flavor, pk=pk)
    form = FlavorForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("inventory")
    return render(request, "inventory/flavor_form.html", {"form": form, "mode": "Edit"})


@login_required
def flavor_delete(request, pk):
    obj = get_object_or_404(Flavor, pk=pk)
    if request.method == "POST":
        obj.delete()
        return redirect("inventory")
    return render(request, "inventory/flavor_confirm_delete.html", {"flavor": obj})


# -------------------------
# Auth
# -------------------------
def signup(request):
    if request.method == "POST":
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


def dashboard(request):
    pass


# -------------------------
# Orders (New Order Creation/Processing)
# -------------------------
@login_required
def order(request):
    """
    Handles displaying the new order form (GET) and processing the order submission (POST).
    """
    items = Item.objects.all().order_by('category', 'name')
    current_user = get_current_user(request)

    if request.method == "POST":
        
        try:
            with transaction.atomic():
                
                order = Order.objects.create(user=current_user, status=OrderStatus.PENDING)
                
                items_to_add = []
                order_successful = False
                
                for item in items: 
                    quantity_str = request.POST.get(f"quantity_{item.item_id}")
                    
                    try:
                        quantity = int(quantity_str)
                    except (TypeError, ValueError):
                        quantity = 0

                    if quantity > 0:
                        order_successful = True
                        
                        # Stock check
                        if item.stock_quantity < quantity:
                            messages.error(request, f"Insufficient stock: {item.name} has only {item.stock_quantity} in stock.")
                            raise ValueError("Stock check failed")
                            
                        # Prepare data for OrderItem creation
                        items_to_add.append({
                            'order': order,
                            'item': item,
                            'quantity': quantity,
                            'price_at_time': item.price
                        })
                
                if not order_successful:
                    order.delete()
                    messages.warning(request, "Order cancelled: No items were selected.")
                    return redirect('order')
                
                # Create all OrderItems in bulk
                OrderItem.objects.bulk_create([OrderItem(**data) for data in items_to_add])
                
                # Finalize order (calculate total and deduct stock)
                order.recalc_total() 
                order.confirm()      
                
                messages.success(request, f"Order #{order.order_id} completed successfully! Total: ${order.total_price:.2f}")
                return redirect("success")

        except ValueError as e:
            if str(e) == "Stock check failed":
                return render(request, "order.html", {"items": items}) 
            
            messages.error(request, "An unexpected error occurred during order processing.")
            return render(request, "order.html", {"items": items})
        except Exception:
            messages.error(request, "An unexpected server error occurred.")
            return render(request, "order.html", {"items": items})


    return render(request, "order.html", {"items": items})


@login_required
def success(request):
    return render(request, "success.html")


# -------------------------
# Reports
# -------------------------
@login_required
def report_download_view(request):
    """Choose and download reports."""
    user_reports = Report.objects.order_by("-generated_at")
    selected_report = None

    if request.method == "POST":
        selected_id = request.POST.get("report_id")
        if selected_id:
            selected_report = user_reports.filter(report_id=selected_id).first()
        else:
            selected_report = user_reports.first()
    else:
        selected_report = user_reports.first()

    return render(
        request, "report_download.html", {"report": selected_report, "reports": user_reports}
    )


@login_required
def report_list(request):
    """List all reports, newest first."""
    reports = Report.objects.all()
    return render(request, "inventory/report_list.html", {"reports": reports})


@login_required
def report_detail(request, report_id):
    """Display a single report with parsed JSON content."""
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        content = {"error": "Invalid JSON content"}

    if "report_metadata" in content and "date_range" in content["report_metadata"]:
        date_range_start_str = content["report_metadata"]["date_range"]["start"]
        content["report_metadata"]["date_range"]["start"] = datetime.fromisoformat(
            date_range_start_str
        )
        date_range_end_str = content["report_metadata"]["date_range"]["end"]
        content["report_metadata"]["date_range"]["end"] = datetime.fromisoformat(
            date_range_end_str
        )

    return render(
        request, "inventory/report_detail.html", {"report": report, "content": content}
    )


@login_required
def report_detail_json(request, report_id):
    """Show a single report with raw JSON content (for debugging)."""
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        content = {"error": "Invalid JSON content"}
    return render(
        request, "inventory/report_detail_json.html", {"report": report, "content": content}
    )


@login_required
@permission_required("reports.add_report", raise_exception=True)
def generate_report(request, report_type):
    """Generate a new report of the given type."""
    current_user = get_current_user(request)

    if report_type == ReportType.SALES:
        report_length_days = 365
        end_date = timezone.now()
        start_date = (end_date - timedelta(days=report_length_days)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        report = generate_sales_report(current_user, start_date, end_date)
    elif report_type == ReportType.INVENTORY:
        report = generate_inventory_report(current_user)
    elif report_type == ReportType.LOW_STOCK:
        report = generate_low_stock_report(current_user)
    else:
        return redirect("report_list")

    return redirect("report_detail", report_id=report.report_id)

@login_required
def export_reports_csv(request, report_id, reportSelection):
    """Export a section of the report as CSV."""
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        return HttpResponse("Invalid JSON content", status=400)

    data = content.get(reportSelection)
    if not data or not isinstance(data, list):
        return HttpResponse(f"No valid data found for section '{reportSelection}'", status=404)

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{reportSelection}_report_{report_id}.csv"'

    writer = csv.writer(response)

    headers = data[0].keys() if data else []
    writer.writerow(headers)

    for row in data:
        writer.writerow([row.get(h, "") for h in headers])

    return response
