"""
URL configuration for app project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from inventory import views as inv_views

urlpatterns = [
    path("admin/", admin.site.urls),

    path("login/",  auth_views.LoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", inv_views.logout_then_login_with_message, name="logout"),
    path("signup/", inv_views.signup, name="signup"),

    path("reports/download/", inv_views.report_download_view, name='report_download_view'),
    path('reports/<int:report_id>/download/<str:reportSelection>/', inv_views.export_reports_csv, name='export_reports_csv'),

    path("", include("inventory.urls")),
]
