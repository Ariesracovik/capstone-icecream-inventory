from django.core.exceptions import ValidationError

from app.inventory.models import Order

def update_inventory(order: Order) -> None:
    """
    Deduct stock for all items in an order.
    """
    for order_item in order.items.all():
        inventory_item = order_item.item
        if inventory_item.stock_quantity < order_item.quantity:
            raise ValidationError(f"Not enough stock for {inventory_item.name}")
        inventory_item.stock_quantity -= order_item.quantity
        inventory_item.save()
