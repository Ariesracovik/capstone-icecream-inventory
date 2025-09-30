from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db import models
from .models import Flavor
from .forms import FlavorForm
from .models import Item, Order, OrderItem, User, Report, ReportType
from .services import generate_sales_report, generate_inventory_report, generate_low_stock_report
from datetime import datetime, timedelta
import json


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
from .models import Item, Report
import csv

# Report view
@login_required
def report_download_view(request):
    # Get all reports
    user_reports = Report.objects.order_by('-generated_at')

    selected_report = None

    if request.method == "POST":
        selected_id = request.POST.get("report_id")
        if selected_id:
            selected_report = user_reports.filter(report_id=selected_id).first()
        else:
            selected_report = user_reports.first()

    else:
        selected_report = user_reports.first()

    return render(request, 'report_download.html', {
        'report': selected_report,
        'reports': user_reports,
    })


import json
import csv
import io
from django.http import HttpResponse, Http404
from django.shortcuts import get_object_or_404

# Export reports to CSV
@login_required
def export_reports_csv(request, report_id, reportSelection):
    report = get_object_or_404(Report, report_id=report_id)

    try:
        reportData = json.loads(report.content)
    except json.JSONDecodeError:
        raise Http404("Invalid report content format")

    metaData = reportData.get("report_metadata", {})
    if not metaData:
        raise Http404("Missing report metadata")

    # Creates report header
    metaHeader = {
        "report_type": metaData.get("report_type"),
        "generated_at": metaData.get("generated_at"),
        "start_date": metaData.get("date_range", {}).get("start"),
        "end_date": metaData.get("date_range", {}).get("end"),
        "days": metaData.get("date_range", {}).get("days"),
    }
    sectionData = reportData.get(reportSelection)
    if not sectionData:
        raise Http404("Section not found")

    output = io.StringIO()

    # Combines meta data with the selection section of report
    if isinstance(section_data, list) and section_data:
        # Add metadata to each row
        rows_with_meta = [dict(row, **metaHeader) for row in sectionData]
        fieldnames = list(rows_with_meta[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_with_meta)

    # combines meta data with the selected report field 
    elif isinstance(section_data, dict):
        combined = dict(section_data, **metaHeader)
        writer = csv.DictWriter(output, fieldnames=combined.keys())
        writer.writeheader()
        writer.writerow(combined)

    else:
        raise Http404("Unsupported section format.")

    response = HttpResponse(output.getvalue(), content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename=\"{reportSelection}_report_{report_id}.csv\"'
    return response
    return render(request, 'success.html')

@login_required
def report_list(request):
    """List all reports, newest first."""
    reports = Report.objects.all()
    return render(request, "inventory/report_list.html", {"reports": reports})

@login_required
def report_detail(request, report_id):
    """Display a single report with parsed content."""
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        content = {"error": "Invalid JSON content"}
        
    if 'report_metadata' in content and 'date_range' in content['report_metadata']:
        # Convert ISO date strings back to date objects for display
        date_range_start_str = content['report_metadata']['date_range']['start']
        content['report_metadata']['date_range']['start'] = datetime.fromisoformat(date_range_start_str)
        date_range_end_str = content['report_metadata']['date_range']['end']
        content['report_metadata']['date_range']['end'] = datetime.fromisoformat(date_range_end_str)

    return render(request, "inventory/report_detail.html", {"report": report, "content": content})

# Display report contents as json, mainly for debugging
@login_required
def report_detail_json(request, report_id):
    """Show a single report with formatted JSON content."""
    report = get_object_or_404(Report, pk=report_id)
    try:
        content = json.loads(report.content) if report.content else {}
    except json.JSONDecodeError:
        content = {"error": "Invalid JSON content"}
    return render(request, "inventory/report_detail_json.html", {"report": report, "content": content})

@login_required
@permission_required("reports.add_report", raise_exception=True)
def generate_report(request, report_type):
    """Generate a new report of the given type."""
    #user = request.user
    user = User.objects.get(user_id=3)  # Placeholder user until auth is fully set up

    if report_type == ReportType.SALES:
        # Example: last 7 days by default
        report_length_days = 365    # (TEST using 365 days for more data)
        end_date = timezone.now()   # Include all current data up to now by default
        start_date = (end_date - timedelta(days=report_length_days)).replace(
            hour=0, minute=0, second=0, microsecond=0)  # Start of day
        report = generate_sales_report(user, start_date, end_date)
    elif report_type == ReportType.INVENTORY:
        report = generate_inventory_report(user)
    elif report_type == ReportType.LOW_STOCK:
        report = generate_low_stock_report(user)
    else:
        return redirect("report_list")

    return redirect("report_detail", report_id=report.report_id)
