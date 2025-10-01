from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required, permission_required
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone
from django.db import models
from django.http import HttpResponse, Http404
from django.contrib.auth import authenticate, login, logout
from .models import Flavor, Item, Order, OrderItem, User, Report, ReportType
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
        "low_stock": Flavor.objects.filter(
            units_in_stock__lte=models.F("reorder_level")
        ).count(),
        "total_units": Flavor.objects.filter(is_active=True).aggregate(
            total=models.Sum("units_in_stock")
        )["total"]
        or 0,
    }
    return render(request, "inventory/home.html", {"title": "Home", "stats": stats})


@login_required
def orders(request):
    return render(request, "inventory/orders.html", {"title": "Orders"})


# -------------------------
# Flavor CRUD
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
            # auto-login after signup
            auth_login(request, user)
            return redirect("home")
    else:
        form = UserCreationForm()
    return render(request, "registration/signup.html", {"form": form})


def dashboard(request):
    pass


# -------------------------
# Orders
# -------------------------
@login_required
def order(request):
    items = Item.objects.all()

    if request.method == "POST":
        user = User.objects.get(user_id=3)  # placeholder until login fully set up
        order = Order.objects.create(user=user)

        for item in items:
            quantity_str = request.POST.get(f"quantity_{item.item_id}")
            try:
                quantity = int(quantity_str)
            except (TypeError, ValueError):
                quantity = 0

            if quantity > 0:
                OrderItem.objects.create(
                    order=order, item=item, quantity=quantity, price_at_time=item.price
                )

        order.recalc_total()
        order.save()
        return redirect("success")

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
def export_reports_csv(request, report_id, reportSelection):
    """Export a report section to CSV with metadata attached."""
    report = get_object_or_404(Report, report_id=report_id)

    try:
        reportData = json.loads(report.content)
    except json.JSONDecodeError:
        raise Http404("Invalid report content format")

    metaData = reportData.get("report_metadata", {})
    if not metaData:
        raise Http404("Missing report metadata")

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

    if isinstance(sectionData, list) and sectionData:
        rows_with_meta = [dict(row, **metaHeader) for row in sectionData]
        fieldnames = list(rows_with_meta[0].keys())
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows_with_meta)

    elif isinstance(sectionData, dict):
        combined = dict(sectionData, **metaHeader)
        writer = csv.DictWriter(output, fieldnames=combined.keys())
        writer.writeheader()
        writer.writerow(combined)

    else:
        raise Http404("Unsupported section format.")

    response = HttpResponse(output.getvalue(), content_type="text/csv")
    response["Content-Disposition"] = (
        f'attachment; filename="{reportSelection}_report_{report_id}.csv"'
    )
    return response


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
    user = User.objects.get(user_id=3)  # placeholder until auth is set up

    if report_type == ReportType.SALES:
        report_length_days = 365
        end_date = timezone.now()
        start_date = (end_date - timedelta(days=report_length_days)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        report = generate_sales_report(user, start_date, end_date)
    elif report_type == ReportType.INVENTORY:
        report = generate_inventory_report(user)
    elif report_type == ReportType.LOW_STOCK:
        report = generate_low_stock_report(user)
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

    # Extract the section to export
    data = content.get(reportSelection)
    if not data or not isinstance(data, list):
        return HttpResponse(f"No valid data found for section '{reportSelection}'", status=404)

    # Create the CSV response
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = f'attachment; filename="{reportSelection}_report_{report_id}.csv"'

    writer = csv.writer(response)

    # Write headers from keys of the first item
    headers = data[0].keys() if data else []
    writer.writerow(headers)

    # Write data rows
    for row in data:
        writer.writerow([row.get(h, "") for h in headers])

