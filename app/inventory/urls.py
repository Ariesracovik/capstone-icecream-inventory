from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ItemViewSet, report_generator

router = DefaultRouter()
router.register(r'items', ItemViewSet, basename='item')

urlpatterns = [
    path('', include(router.urls)),          # API endpoints for items
    path('report/', report_generator, name='report-generator'),  # Report generator form
]
