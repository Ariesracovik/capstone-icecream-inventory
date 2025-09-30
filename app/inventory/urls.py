from django.urls import path
from . import views

urlpatterns = [
    # Home / Auth
    path("", views.home, name="home"),
    path("signup/", views.signup, name="signup"),

    # Orders
    path("orders/", views.orders, name="orders"),
    path("orders/order", views.order, name="order"),
    path("success/", views.success, name="success"),

    # Inventory
    path("inventory/", views.flavor_list, name="inventory"),
    path("inventory/new/", views.flavor_create, name="flavor_create"),
    path("inventory/<int:pk>/edit/", views.flavor_edit, name="flavor_edit"),
    path("inventory/<int:pk>/delete/", views.flavor_delete, name="flavor_delete"),

    # Reports
    path("reports/", views.report_list, name="report_list"),
    path("reports/download/", views.report_download_view, name="report_download"),
    path("reports/generate/<str:report_type>/", views.generate_report, name="generate_report"),
    path("reports/<int:report_id>/", views.report_detail, name="report_detail"),
    path("reports/<int:report_id>/json/", views.report_detail_json, name="report_detail_json"),
    path(
        "reports/<int:report_id>/export/<str:reportSelection>/",
        views.export_reports_csv,
        name="export_reports_csv",
    ),
]
