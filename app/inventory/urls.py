<<<<<<< HEAD
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ItemViewSet, user_login, user_logout, report_generator, item_list

router = DefaultRouter()
router.register(r"items", ItemViewSet, basename="item")

urlpatterns = [
    # Django REST framework API
    path("", include(router.urls)),

    # Custom views
    path("login/", user_login, name="login"),
    path("logout/", user_logout, name="logout"),
    path("report/", report_generator, name="report"),
    path("item-list/", item_list, name="item-list"),
]
=======
from django.urls import path
from . import views

urlpatterns = [
    path("", views.home, name="home"),                 # landing page after login
    path("orders/", views.orders, name="orders"),      # orders page
    path("inventory/", views.flavor_list, name="inventory"),  # inventory list
    path("inventory/new/", views.flavor_create, name="flavor_create"),
    path("inventory/<int:pk>/edit/", views.flavor_edit, name="flavor_edit"),
    path("inventory/<int:pk>/delete/", views.flavor_delete, name="flavor_delete"),
]
>>>>>>> 16ceec9bbf4144889fcc3830a768fc8240eff522
