from django.contrib import admin
from django.urls import path, include
from django.contrib.auth import views as auth_views
from inventory import views

urlpatterns = [
    path("admin/", admin.site.urls),

    # 🔑 Authentication
    path(
        "accounts/login/",
        auth_views.LoginView.as_view(template_name="login.html"),
        name="login",
    ),
    path(
        "accounts/logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # 📦 Your app routes
    path("", include("inventory.urls")),  # inventory/urls.py will handle report, item_list, etc.
    path('login/', views.login, name='login'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('order/',views.order, name='order'),
    path('inventory/', views.inventory, name='inventory'),
    path('success/', views.success, name='success'),
]
