from __future__ import annotations

from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.db.models import Sum


class TimeStampedModel(models.Model):
    # Abstract base class for automatic date tracking
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


# -------------------------
# User and Authentication Models
# -------------------------

class UserRole(models.TextChoices):
    STAFF = "staff", "Staff"
    MANAGER = "manager", "Manager"
    ADMIN = "admin", "Admin"


class User(TimeStampedModel):
    user_id = models.BigAutoField(primary_key=True)
    username = models.CharField(max_length=150, unique=True)
    password_hash = models.CharField(max_length=256)
    role = models.CharField(max_length=20, choices=UserRole.choices, default=UserRole.STAFF)
    comments = models.TextField(blank=True)

    class Meta:
        db_table = "users"
        ordering = ["user_id"]

    def __str__(self) -> str:
        return f"{self.username} ({self.role})"

# -------------------------
# Inventory Models
# -------------------------

class ItemCategory(models.TextChoices):
    FLAVOR = "flavor", "Flavor"
    TOPPING = "topping", "Topping"
    CONE = "cone", "Cone"
    OTHER = "other", "Other"


# Note: Retained the redundant 'Flavor' model as per your code
class Flavor(models.Model):
    name = models.CharField(max_length=100, unique=True)
    sku = models.CharField("SKU", max_length=32, unique=True)
    units_in_stock = models.PositiveIntegerField(default=0)
    unit_cost = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    reorder_level = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)
    
    def __str__(self) -> str:
        return self.name


class Item(TimeStampedModel):
    item_id = models.BigAutoField(primary_key=True)
    name = models.CharField(max_length=120, unique=True)
    category = models.CharField(max_length=20, choices=ItemCategory.choices)
    stock_quantity = models.IntegerField(default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    reorder_threshold = models.IntegerField(default=0)

    class Meta:
        db_table = "items"
        indexes = [
            models.Index(fields=["category"]),
            models.Index(fields=["stock_quantity"]),
        ]
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.category})"

# -------------------------
# Order Models
# -------------------------

class OrderStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    COMPLETE = "complete", "Complete"
    CANCELED = "canceled", "Canceled"


class Order(TimeStampedModel):
    order_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="orders")
    total_price = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    status = models.CharField(max_length=20, choices=OrderStatus.choices, default=OrderStatus.PENDING)
    comments = models.TextField(blank=True)

    class Meta:
        db_table = "orders"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["status"]),
            models.Index(fields=["created_at"]),
        ]

    def __str__(self) -> str:
        return f"Order #{self.order_id} ({self.status})"

    def recalc_total(self) -> Decimal:
        """Calculates and updates the total price based on associated OrderItems."""
        total = self.items.aggregate(
            _sum=Sum(models.F("quantity") * models.F("price_at_time"), output_field=models.DecimalField(max_digits=12, decimal_places=2))
        )["_sum"] or Decimal("0.00")
        self.total_price = total
        self.save() # Save the updated total
        return total
        
    def confirm(self) -> None:
        """
        Finalize the order, deduct stock (via service), and set status to COMPLETE.
        NOTE: Requires update_inventory function in services.py
        """
        from .services import update_inventory
        update_inventory(self)
        self.status = OrderStatus.COMPLETE
        self.save()


class OrderItem(TimeStampedModel):
    order_item_id = models.BigAutoField(primary_key=True)
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    item = models.ForeignKey(Item, on_delete=models.PROTECT, related_name="order_items")
    quantity = models.PositiveIntegerField()
    price_at_time = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        db_table = "order_items"
        unique_together = ("order", "item")
        indexes = [
            models.Index(fields=["order"]),
            models.Index(fields=["item"]),
        ]

    def __str__(self) -> str:
        return f"{self.quantity} × {self.item.name} for Order #{self.order_id}"
    
    @property
    def subtotal(self):
        return self.quantity * self.price_at_time


# -------------------------
# Payment and Reporting Models
# -------------------------

class PaymentStatus(models.TextChoices):
    INITIATED = "initiated", "Initiated"
    APPROVED = "approved", "Approved"
    DECLINED = "declined", "Declined"
    VOIDED = "voided", "Voided"


class PaymentMethod(models.TextChoices):
    MOCK_CARD = "mock_card", "Mock Card"
    CASHLESS = "cashless", "Cashless (Simulated)"
    OTHER = "other", "Other (Simulated)"


class Payment(TimeStampedModel):
    payment_id = models.BigAutoField(primary_key=True)
    order = models.OneToOneField(Order, on_delete=models.CASCADE, related_name="payment")
    payment_method = models.CharField(max_length=30, choices=PaymentMethod.choices, default=PaymentMethod.MOCK_CARD)
    card_number = models.CharField(max_length=32, blank=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=PaymentStatus.choices, default=PaymentStatus.INITIATED)
    comments = models.TextField(blank=True)

    class Meta:
        db_table = "payments"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self) -> str:
        return f"Payment #{self.payment_id} for Order #{self.order_id} ({self.status})"


class ReportType(models.TextChoices):
    SALES = "sales", "Sales"
    INVENTORY = "inventory", "Inventory"
    LOW_STOCK = "low_stock", "Low Stock"
    OTHER = "other", "Other"


class Report(TimeStampedModel):
    report_id = models.BigAutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name="reports")
    report_type = models.CharField(max_length=30, choices=ReportType.choices)
    generated_at = models.DateTimeField(default=timezone.now)
    content = models.TextField(blank=True)

    class Meta:
        db_table = "reports"
        ordering = ["-generated_at"]

    def __str__(self) -> str:
        return f"{self.report_type} report #{self.report_id}"
