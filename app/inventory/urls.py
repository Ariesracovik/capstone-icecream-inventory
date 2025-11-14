# inventory/urls.py

from django.urls import path
from . import views

urlpatterns = [
    # Home / Auth
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),
    path('change_password/', views.change_password, name='change_password'),

    # Orders
    path("orders/", views.orders, name="orders"),
    path("orders/<int:order_id>/", views.order_detail, name="order_detail"),
    # Corrected the 'order' path to use a trailing slash 
    path("orders/new/", views.order, name="order"),
    # Path for the simulated payment view
    path("orders/<int:order_id>/payment/", views.payment, name="payment"),
    path("orders/<int:order_id>/update-status/", views.update_order_status, name="update_order_status"),

    # Inventory
    path("inventory/", views.item_list, name="inventory"),
    path("inventory/new/", views.item_create, name="item_create"),
    path("inventory/<int:pk>/edit/", views.item_edit, name="item_edit"),
    path("inventory/<int:pk>/delete/", views.item_delete, name="item_delete"),
    path("inventory/upload/", views.upload_inventory, name="upload_inventory"),

    #Update Order Status
    path('orders/<int:order_id>/update-status/', views.update_order_status, name='update_order_status'),

    
    # Reports
    path("reports/", views.report_list, name="report_list"),
    path("reports/generate/<str:report_type>/", views.generate_report, name="generate_report"),
    path("reports/<int:report_id>/", views.report_detail, name="report_detail"),
    path("reports/<int:report_id>/json/", views.report_detail_json, name="report_detail_json"),
    path("reports/<int:report_id>/export/", views.export_reports_csv, name="export_reports_csv"),
    path("reports/date-range/", views.date_range_form, name="date_range_form"),
]

