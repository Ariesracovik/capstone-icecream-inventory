from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),                 # landing page after login
    path("orders/", views.orders, name="orders"),      # orders page
    path("orders/order", views.order, name="order"),
    path("inventory/", views.flavor_list, name="inventory"),  # inventory list
    path("inventory/new/", views.flavor_create, name="flavor_create"),
    path("inventory/<int:pk>/edit/", views.flavor_edit, name="flavor_edit"),
    path("inventory/<int:pk>/delete/", views.flavor_delete, name="flavor_delete"),
]

