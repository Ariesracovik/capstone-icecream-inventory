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
