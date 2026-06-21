from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CarBrandViewSet, CarModelViewSet, CarGenerationViewSet, CarListingViewSet, CurrencyRateViewSet

router = DefaultRouter()
router.register(r'brands', CarBrandViewSet)
router.register(r'models', CarModelViewSet, basename='model')
router.register(r'generations', CarGenerationViewSet, basename='generation')
router.register(r'listings', CarListingViewSet)
router.register(r'currencies', CurrencyRateViewSet)

urlpatterns = [
    path('', include(router.urls)),
]