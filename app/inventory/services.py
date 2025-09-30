from django.core.exceptions import ValidationError
from django.db.models import Sum, Count, F, DecimalField, Q
from django.utils import timezone
from decimal import Decimal
from datetime import datetime, date
import json

from .models import Order, OrderItem, Payment, Report, ReportType, OrderStatus, User, Item

def update_inventory(order: Order) -> None:
    """
    Deduct stock for all items in an order.
    """
    for order_item in order.items.all():
        inventory_item = order_item.item
        if inventory_item.stock_quantity < order_item.quantity:
            raise ValidationError(f"Not enough stock for {inventory_item}")
        inventory_item.stock_quantity -= order_item.quantity
        inventory_item.updated_at = timezone.now()
        inventory_item.save()


# JSON Report Generation

# Custom JSON Encoder for Decimal and datetime
class DecimalEncoder(json.JSONEncoder):
    """
    JSONEncoder that handles Decimal objects and datetime/date objects.
    """
    def default(self, o):
        if isinstance(o, Decimal):
            return str(o)
        elif isinstance(o, (datetime, date)):
            return o.isoformat()
        return super().default(o)


# Sales Report
def generate_sales_report(user: User, start_date: datetime, end_date: datetime) -> Report:
    """
    Generate a sales report for all orders created within the given date range.
    Saves the JSON result into the Report model.
    """

    # --- 1. Query Orders in Range ---
    orders = Order.objects.filter(
        created_at__gte=start_date,
        created_at__lt=end_date,
    )

    completed_orders = orders.filter(status=OrderStatus.COMPLETE)
    canceled_orders = orders.filter(status=OrderStatus.CANCELED)

    # --- 2. Sales Summary ---
    sales_summary = completed_orders.aggregate(
        total_revenue=Sum("total_price", output_field=DecimalField(max_digits=12, decimal_places=2)),
        total_orders_completed=Count("order_id"),
    )

    total_revenue = sales_summary["total_revenue"] or Decimal("0.00")
    total_orders_completed = sales_summary["total_orders_completed"] or 0

    sales_summary.update({
        "canceled_orders": canceled_orders.count(),
        "total_units_sold": OrderItem.objects.filter(order__in=completed_orders).aggregate(
            units=Sum("quantity")
        )["units"] or 0,
        "average_order_value": (total_revenue / total_orders_completed) if total_orders_completed > 0 else Decimal("0.00"),
    })

    # --- 3. Payment Summary ---
    payment_summary = (
        Payment.objects.filter(order__in=orders)
        .values("payment_method")
        .annotate(
            total_amount=Sum("amount"),
            transaction_count=Count("payment_id"),
            approved_count=Count("payment_id", filter=Q(status="approved")),
            declined_count=Count("payment_id", filter=Q(status="declined")),
        )
    )

    # Convert queryset to plain list of dicts
    payment_summary = list(payment_summary)

    # --- 4. Top Products ---
    product_sales = (
        OrderItem.objects.filter(order__in=completed_orders)
        .values("item__item_id", "item__name")  # Group the queryset by item
        .annotate(
            units_sold=Sum("quantity"),
            revenue_generated=Sum(F("quantity") * F("price_at_time"), output_field=DecimalField(max_digits=12, decimal_places=2))
        )
        .values(
        item_id=F("item__item_id"),  # Renames 'item__item_id' to 'item_id'
        name=F("item__name"),        # Renames 'item__name' to 'name'
        units_sold=F("units_sold"),  # Keep the annotated field
        revenue_generated=F("revenue_generated") # Keep the annotated field
        )
        .order_by("-units_sold")[:10]  # top 10 products
    )

    top_products = list(product_sales)

    # --- 5. Optional: Order Details (audit) ---
    order_details = list(
        completed_orders.values(
            "order_id", "user_id", "status", "total_price", "created_at"
        )
    )

    # --- 6. Assemble Report Content ---
    report_content = {
        "report_metadata": {
            "report_type": "sales",
            "generated_at": timezone.now().isoformat(),
            "date_range": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
                "days": (end_date - start_date).days,
            },
        },
        "sales_summary": sales_summary,
        "payment_summary": payment_summary,
        "top_products": top_products,
        "orders": order_details,
    }

    # --- 7. Save Report Snapshot ---
    report = Report.objects.create(
        user=user,
        report_type=ReportType.SALES,
        content=json.dumps(report_content, indent=2, cls=DecimalEncoder),
    )

    return report


# Inventory Report
def generate_inventory_report(user: User) -> Report:
    """
    Generate a snapshot of the current inventory.
    Saves the JSON result into the Report model.
    """

    # --- 1. Query Items ---
    items_qs = Item.objects.all()

    # --- 2. Inventory Summary ---
    summary = items_qs.aggregate(
        total_items_count=Count("item_id"),
        total_stock_value=Sum(
            F("stock_quantity") * F("price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
        low_stock_items_count=Count(
            "item_id", filter=Q(stock_quantity__lte=F("reorder_threshold"))
        ),
    )

    # Handle null values
    summary["total_stock_value"] = summary["total_stock_value"] or Decimal("0.00")

    # --- 3. Item Details ---
    items = []
    for item in items_qs:
        stock_value = item.stock_quantity * item.price
        below_threshold = item.stock_quantity <= item.reorder_threshold
        items.append({
            "item_id": item.item_id,
            "name": item.name,
            "category": item.category,
            "stock_quantity": item.stock_quantity,
            "reorder_threshold": item.reorder_threshold,
            "price": item.price,  # Decimal, use str() or float() if needed
            "stock_value": stock_value, # Decimal
            "below_threshold": below_threshold,
        })

    # --- 4. Assemble Report Content ---
    report_content = {
        "report_metadata": {
            "report_type": "inventory",
            "generated_at": timezone.now().isoformat(),
        },
        "inventory_summary": {
            "total_items_count": summary["total_items_count"] or 0,
            "total_stock_value": summary["total_stock_value"],  # Decimal
            "low_stock_items_count": summary["low_stock_items_count"] or 0,
        },
        "items": items,
    }

    # --- 5. Save Report Snapshot ---
    report = Report.objects.create(
        user=user,
        report_type=ReportType.INVENTORY,
        content=json.dumps(report_content, indent=2, cls=DecimalEncoder),
    )

    return report


# Low Stock Alert Report
def generate_low_stock_report(user: User) -> Report:
    """
    Generate a report of all items below or equal to their reorder threshold.
    Saves the JSON result into the Report model.
    """

    # --- 1. Query Low-Stock Items ---
    low_stock_items = Item.objects.filter(stock_quantity__lte=F("reorder_threshold"))

    # --- 2. Build Alerts List ---
    alerts = []
    for item in low_stock_items:
        shortfall = max(item.reorder_threshold - item.stock_quantity, 0)
        alerts.append({
            "item_id": item.item_id,
            "name": item.name,
            "category": item.category,
            "stock_quantity": item.stock_quantity,
            "reorder_threshold": item.reorder_threshold,
            "shortfall_amount": shortfall,
            "last_updated": item.updated_at.isoformat(),
        })

    # --- 3. Assemble Report Content ---
    report_content = {
        "report_metadata": {
            "report_type": "low_stock",
            "generated_at": timezone.now().isoformat(),
        },
        "alerts": alerts,
    }

    # --- 4. Save Report Snapshot ---
    report = Report.objects.create(
        user=user,
        report_type=ReportType.LOW_STOCK,
        content=json.dumps(report_content, indent=2),
    )

    return report
