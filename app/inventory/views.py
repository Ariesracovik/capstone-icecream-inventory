import csv
from io import TextIOWrapper
from datetime import date, datetime, timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, permission_required
from django.utils import timezone
from django.db import models, transaction
from django.http import HttpResponse, Http404
from django.contrib.auth import authenticate, login, logout, get_user_model
from .models import Item, Order, OrderItem, User, Report, ReportType, OrderStatus, Payment
from .forms import SignupForm
from django.contrib.auth import authenticate, login, logout
from .models import Item, Order, OrderItem, User, Report, ReportType, OrderStatus, Payment, ItemCategory
from .forms import SignupForm, InventoryUploadForm
from .services import (
    generate_sales_report,
    generate_inventory_report,
    generate_low_stock_report,
)
from .permissions import manager_or_higher_required
import json
import io
from django.contrib.auth import logout as auth_logout, login as auth_login
from django.contrib import messages
from decimal import Decimal
from django.db.models import Sum
from .forms import ItemForm 
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from django.utils.dateparse import parse_date
from django.contrib.auth.views import PasswordChangeView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.forms import PasswordChangeForm
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.views import LoginView



# Utility to safely get the current user
def get_current_user(request):
    return request.user 

def logout_then_login_with_message(request):
    auth_logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect("login")

# Modifies Django LoginView to check for new user flag
class CustomLoginView(LoginView):
    template_name = 'registration/login.html'

    def get_success_url(self):
        user = self.request.user

        if getattr(user, 'new_user_password', False):
            messages.info(self.request, "New Staff must change password before continuing.")
            return reverse_lazy('change_password')

        return reverse_lazy('home')

# -------------------------
# Dashboard / Home
# -------------------------
@login_required
def home(request):
    stats = {
        "low_stock": Item.objects.filter(
            stock_quantity__lte=models.F("reorder_threshold")
        ).count(),
        "order_status": Order.objects.filter(status='pending').count(),
        "total_units": Item.objects.count(),
    }
    return render(request, "inventory/home.html", {"title": "Home", "stats": stats})

# ------------------------------------------------------------------------------------------------
# Orders History with search, status/date filters, and pagination.
# ------------------------------------------------------------------------------------------------
@login_required
def orders(request):
    qs = (
        Order.objects
        .select_related('user')
        .annotate(total_items=Sum('items__quantity'))
        .order_by('-created_at')
    )

    # Filters
    q = (request.GET.get('q') or '').strip()
    if q:
        qs = qs.filter(Q(order_id__icontains=q) | Q(user__username__icontains=q))

    status = request.GET.get('status')
    if status:
        qs = qs.filter(status=status)

    d_from = parse_date(request.GET.get('from') or '')
    d_to   = parse_date(request.GET.get('to') or '')
    if d_from:
        qs = qs.filter(created_at__date__gte=d_from)
    if d_to:
        qs = qs.filter(created_at__date__lte=d_to)

    # Pagination (25 per page)
    page_obj = Paginator(qs, 25).get_page(request.GET.get('page'))

    return render(request, "inventory/orders.html", {
        "title": "Orders",
        "orders": page_obj,   #has_next/prev 
    })
# -------------------------
# Orders (New Order Creation/Processing)
# -------------------------
@login_required
def order(request):
    items = Item.objects.all()

    # Updates Order and OrderItem tables with items selected greater than zero
    if request.method == "POST":
        current_user = get_current_user(request)
        order = Order.objects.create(user=current_user)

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
        
        return redirect("payment", order_id=order.order_id)

    return render(request, 'order.html', {'items': items})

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


@login_required
def update_order_status(request, order_id):
    order = get_object_or_404(Order, pk=order_id)

    if request.method == "POST":
        new_status = request.POST.get("status")
        if new_status in [OrderStatus.COMPLETE, OrderStatus.CANCELED]:
            order.status = new_status
            order.save()
            messages.success(request, f"Order status updated to {order.get_status_display()}.")
        else:
            messages.error(request, "Invalid status selected.")

    return redirect("order_detail", order_id=order_id)


# -------------------------
# Inventory Management
# -------------------------
@login_required
@manager_or_higher_required
def item_list(request):
    q = request.GET.get("q", "").strip()
    low_stock = request.GET.get("low_stock")
    
    qs = Item.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)

    # filter request for item_list.html with low stock items
    if low_stock:
        qs = qs.filter(stock_quantity__lte=models.F("reorder_threshold"))

    return render(request, "inventory/item_list.html", {"items": qs, "q": q, "low_stock": low_stock})

@login_required
@manager_or_higher_required
def item_create(request):
    form = ItemForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("inventory")
    return render(request, "inventory/item_form.html", {"form": form, "mode": "Create"})

# Added flavor_create view function to match URL pattern
@login_required
@manager_or_higher_required
def flavor_create(request):
    """
    Handles the creation of a new flavor to resolve the NoReverseMatch error.
    (Assuming 'flavor' is a type of 'Item' and uses the same ItemForm or a similar form.)
    """
    # NOTE: You may need to create a specific FlavorForm if flavor creation is different.
    # Using ItemForm as a placeholder, similar to item_create.
    form = ItemForm(request.POST or None) 
    
    if request.method == "POST" and form.is_valid():
        # You might want to ensure the 'category' is set to 'flavor' here if not handled by the form
        flavor = form.save(commit=False)
        # flavor.category = 'flavor' 
        flavor.save()
        return redirect("inventory") # Redirect to the main inventory list

    
    return render(request, "inventory/flavor_form.html", {"form": form, "mode": "Create Flavor"})

@login_required
@manager_or_higher_required
def item_edit(request, pk):
    obj = get_object_or_404(Item, pk=pk)
    form = ItemForm(request.POST or None, instance=obj)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("inventory")
    return render(request, "inventory/item_form.html", {"form": form, "mode": "Edit"})

@login_required
@manager_or_higher_required
def item_delete(request, pk):
    obj = get_object_or_404(Item, pk=pk)
    if request.method == "POST":
        obj.delete()
        return redirect("inventory")
    return render(request, "inventory/item_confirm_delete.html", {"item": obj})

@login_required
@manager_or_higher_required
def upload_inventory(request):
    """
    View to handle bulk inventory upload via CSV file.
    Expects a CSV with columns: name, category, stock_quantity, price, reorder_threshold
    """
    if request.method == 'POST':
        form = InventoryUploadForm(request.POST, request.FILES)
        if form.is_valid():
            csv_file = TextIOWrapper(request.FILES['file'].file, encoding='utf-8')
            reader = csv.DictReader(csv_file)

            # Validate headers
            required_fields = {'name', 'category', 'stock_quantity', 'price', 'reorder_threshold'}
            if not required_fields.issubset(reader.fieldnames):
                messages.error(request, f"CSV must contain headers: {', '.join(required_fields)}")
                return redirect('upload_inventory')
            
            valid_categories = {c.upper(): c for c in ItemCategory.values}

            success_count = 0
            errors = []   # accumulate all row-level errors

            for row_num, row in enumerate(reader, start=2):  

                # Clean data
                try:
                    name = row.get('name', '').strip()
                    quantity = row.get('stock_quantity', '').strip()
                    reorder = row.get('reorder_threshold', '').strip()
                    price = row.get('price', '').strip()
                    category_raw = row.get('category', '').strip()
                except Exception as e:
                    errors.append(f"Row {row_num}: error reading data - {str(e)}")
                    continue

                # Validate category (case-insensitive)
                category_upper = category_raw.upper()
                if category_upper not in valid_categories:
                    errors.append(
                        f"Row {row_num}: invalid category '{category_raw}'. "
                        f"Allowed: {', '.join(valid_categories.values())}."
                    )
                    continue
                category = valid_categories[category_upper]

                # Validate required numeric fields
                try:
                    quantity = int(quantity)
                    if quantity < 0:
                        raise ValueError
                except:
                    errors.append(f"Row {row_num}: stock_quantity '{quantity}' is not a non-negative integer.")
                    continue

                try:
                    reorder = int(reorder)
                    if reorder < 0:
                        raise ValueError
                except:
                    errors.append(f"Row {row_num}: reorder_threshold '{reorder}' is not a non-negative integer.")
                    continue

                try:
                    price = Decimal(price)
                    if price < 0:
                        raise ValueError
                except:
                    errors.append(f"Row {row_num}: price '{price}' is invalid.")
                    continue

                # If all validation passes, import/update item
                Item.objects.update_or_create(
                    name=name,
                    defaults={
                        'category': category,
                        'stock_quantity': quantity,
                        'price': price,
                        'reorder_threshold': reorder,
                    }
                )
                success_count += 1

            # Provide summary feedback
            if success_count > 0:
                messages.success(request, f"Successfully imported {success_count} items.")

            if errors:
                messages.error(request, f"{len(errors)} rows failed to import:")
                for error in errors:
                    messages.error(request, error)
            
            return redirect('upload_inventory')
    else:
        form = InventoryUploadForm()

    return render(request, 'inventory/upload_inventory.html', {'form': form})

# -------------------------
# Auth
# -------------------------
# Labled as Admin in Nav bar
@login_required
@manager_or_higher_required
def signup(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()  
            return redirect("home")
    else:
        form = SignupForm()

    users = get_user_model().objects.all().order_by("user_id")
    return render(request, "registration/signup.html", {"form": form, "users": users})

@login_required
@manager_or_higher_required
def delete_user(request, user_id):
    user = get_object_or_404(get_user_model(), pk=user_id)
    user.delete()
    return redirect("signup")


@login_required
def change_password(request):
    # flag for login page redirect via JS
    success_popup = False
    if request.method == 'POST':
        form = PasswordChangeForm(user=request.user, data=request.POST)
        if form.is_valid():
            # Save the new password
            form.save()
            # Keep user logged in
            update_session_auth_hash(request, form.user)
            # Change new user to false
            request.user.new_user_password = False
            request.user.save()
            messages.success(request, "Your password has been changed!")
            # Reset form after success
            form = PasswordChangeForm(user=request.user)
            success_popup = True
            
        else:
            messages.error(request, "Please correct the errors below.")
    else:
        form = PasswordChangeForm(user=request.user)

    return render(request, 'registration/change_password.html', {'form': form, 'success_popup': success_popup})


# -------------------------
# New Payment View
# -------------------------
@login_required
def payment(request, order_id):
    """
    Simulated payment processing page to finalize transaction after submitting an order.
    """
    order = get_object_or_404(Order, order_id=order_id)

    # Create a Payment if not already initiated
    payment, created = Payment.objects.get_or_create(
        order=order,
        defaults={'amount': order.recalc_total(), 'status': 'initiated'}
    )

    if request.method == 'POST':
        # Simulate successful payment
        payment.status = 'approved'
        payment.save()

        # Deduct stock from inventory and change order status to complete
        order.confirm()

        return redirect('orders')

    context = {
        'title': 'Complete Payment',
        'order_id': order_id,
    }
    
    return render(request, "inventory/payment.html", context) 

@login_required
def success(request):
    return render(request, "success.html")


# -------------------------
# Reports
# -------------------------

@login_required
@manager_or_higher_required
def date_range_form(request):
    """
    [NEW VIEW] Displays a form to select the start and end dates for a sales report.
    This view resolves the 'NoReverseMatch' error for 'date_range_form'.
    """
    return render(request, "inventory/date_range_form.html")


@login_required
@manager_or_higher_required
@permission_required("reports.add_report", raise_exception=True)
def generate_custom_sales_report(request):
    """
    [NEW VIEW] Generates a sales report based on a user-provided date range
    by calling the existing service layer function.
    """
    if request.method == "POST":
        current_user = get_current_user(request)
        
        start_date_str = request.POST.get('start_date')
        end_date_str = request.POST.get('end_date')

        try:
            # Parse dates and ensure they are datetime objects for the service function
            start_date = datetime.strptime(start_date_str, '%Y-%m-%d').replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            # End date set to the end of the day for inclusive filtering
            end_date = datetime.strptime(end_date_str, '%Y-%m-%d').replace(
                hour=23, minute=59, second=59, microsecond=999999
            )
        except (ValueError, TypeError):
            messages.error(request, "Invalid date format provided. Please use YYYY-MM-DD.")
            return redirect("date_range_form")

        if start_date >= end_date:
            messages.error(request, "Start date must be before the end date.")
            return redirect("date_range_form")

        # Call the existing service function
        report = generate_sales_report(current_user, start_date, end_date)
        
        # Redirect to the detail page of the newly generated report
        return redirect("report_detail", report_id=report.report_id)

    # If accessed via GET, redirect to the form
    return redirect("date_range_form")


@login_required
@manager_or_higher_required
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
@manager_or_higher_required
def report_list(request):
    """List all reports, newest first."""
    reports = Report.objects.all()

    # Define per-type default sections for CSV export
    default_sections = {
        "sales": "top_products",
        "inventory": "items",
        "low_stock": "alerts",
    }
    # Annotate each report with its top-level sections for displaying CSV export options
    for r in reports:
        try:
            data = json.loads(r.content) if r.content else {}
        except json.JSONDecodeError:
            data = {}
        # Extract top-level keys as sections
        r.sections = [k for k in data.keys() if k != "report_metadata"]  # exclude 'report_metadata'
        # Pick a default
        r.default_section = default_sections.get(r.report_type)
        # Fall back to the first available section
        if not r.default_section and r.sections:
            r.default_section = r.sections[0]
        # If no sections, set to None
        if not r.sections:
            r.default_section = None
        
    return render(request, "inventory/report_list.html", {"reports": reports})


@login_required
@manager_or_higher_required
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
@manager_or_higher_required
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
@manager_or_higher_required
@permission_required("reports.add_report", raise_exception=True)
def generate_report(request, report_type):
    """Generate a new report of the given type (default sales report is 7 days)."""
    current_user = get_current_user(request)

    if report_type == ReportType.SALES:
         # Determine report length from POST data
        if request.method == 'POST':
            try:
                time_qty = int(request.POST.get('time_qty', 0))
                time_unit = request.POST.get('time_unit', 'days')
            except ValueError:
                return HttpResponse("Invalid input", status=400)
        else:
            # Default to last 7 days if no input provided
            time_qty = 7
            time_unit = 'days'
        # Conversion to days
        conversion_factors = {
            'days': 1,
            'weeks': 7,
            'months': 30,   # approximate
            'years': 365,   # approximate
        }
        report_length_days = time_qty * conversion_factors.get(time_unit, 1)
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
@manager_or_higher_required
def export_reports_csv(request, report_id):
    """Export a section of the report as CSV."""
    reportSelection = request.GET.get("section")
    if not reportSelection:
        return HttpResponse("No section specified", status=400)
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        return HttpResponse("Invalid JSON content", status=400)

    data = content.get(reportSelection)
    if not data or not (isinstance(data, list) or isinstance(data, dict)):
        return HttpResponse(f"No valid data found for section '{reportSelection}'", status=404)
    # Ensure list type (list of dicts) for uniform processing
    data = data if isinstance(data, list) else [data]

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{reportSelection}_report_{report_id}.csv"'

    writer = csv.writer(response)

    headers = data[0].keys() if data else []
    if headers:
        writer.writerow(headers)

    for row in data:
        writer.writerow([row.get(h, "") for h in headers])

    return response

@login_required
def update_order_status(request, order_id):
    order = get_object_or_404(Order, order_id=order_id)

    if request.method == "POST":
        new_status = request.POST.get("status")

        if new_status in ["pending", "processing", "complete", "cancelled"]:
            order.status = new_status
            order.save()

        return redirect("order_detail", order_id=order_id)

