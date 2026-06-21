from django_filters import rest_framework as filters
from .models import CarModel, CarGeneration, CarListing

class CarModelFilter(filters.FilterSet):
    brand = filters.NumberFilter(field_name="brand_id", required=True, help_text="ID бренда для фильтрации моделей")

    class Meta:
        model = CarModel
        fields = ['brand']


class CarGenerationFilter(filters.FilterSet):
    model = filters.NumberFilter(field_name="model_id", required=True, help_text="ID модели для получения поколений")

    class Meta:
        model = CarGeneration
        fields = ['model']


class CarListingFilter(filters.FilterSet):
    price_from = filters.NumberFilter(field_name="price_byn", lookup_expr='gte', label="Цена от")
    price_to = filters.NumberFilter(field_name="price_byn", lookup_expr='lte', label="Цена до")

    year_from = filters.NumberFilter(field_name="year", lookup_expr='gte', label="Год от")
    year_to = filters.NumberFilter(field_name="year", lookup_expr='lte', label="Год до")

    mileage_from = filters.NumberFilter(field_name="mileage", lookup_expr='gte', label="Пробег от")
    mileage_to = filters.NumberFilter(field_name="mileage", lookup_expr='lte', label="Пробег до")

    class Meta:
        model = CarListing
        fields = {
            'generation__model__brand': ['exact'],
            'generation__model': ['exact'],
            'transmission': ['exact'],
            'fuel_type': ['exact'],
        }