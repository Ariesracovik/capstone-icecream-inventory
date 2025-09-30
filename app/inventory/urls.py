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
    path("reports/", views.report_list, name="report_list"),    # list of reports
    path("reports/generate/<str:report_type>/", views.generate_report, name="generate_report"),
    path("reports/<int:report_id>/", views.report_detail, name="report_detail"),
    path("reports/<int:report_id>/json/", views.report_detail_json, name="report_detail_json"),
    path("reports/<int:report_id>/export/<str:section>/", views.export_reports_csv, name="export_reports_csv"),
]

