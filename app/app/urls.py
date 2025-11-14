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
from inventory.forms import LoginForm

urlpatterns = [
    path("admin/", admin.site.urls),

    path("login/",  inv_views.CustomLoginView.as_view(template_name="registration/login.html"), name="login"),
    path("logout/", inv_views.logout_then_login_with_message, name="logout"),
    path("signup/", inv_views.signup, name="signup"),
    path("delete_user/<int:user_id>/", inv_views.delete_user, name="delete_user"),


    path("", include("inventory.urls")),

    path("login/", auth_views.LoginView.as_view(template_name="registration/login.html", authentication_form=LoginForm,), name="login",),
]
