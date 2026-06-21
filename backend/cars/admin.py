from django.contrib import admin
from .models import CarModel, CarBrand, CarAnalytics, CarImage, CarListing, CurrencyRate, CarGeneration

class CarImageInline(admin.TabularInline):
    model = CarImage
    extra = 3
    fields = ('image', 'position')


@admin.register(CarListing)
class CarListingAdmin(admin.ModelAdmin):
    list_display = ('generation', 'price_byn', 'mileage', 'user', 'created_at')
    search_fields = ('generation__name', 'generation__model__brand__name', 'description')
    list_filter = ('fuel_type', 'transmission', 'year', 'generation__model__brand')
    ordering = ('-created_at',)
    inlines = [CarImageInline]


@admin.register(CarModel)
class CarModelAdmin(admin.ModelAdmin):
    list_display = ('name', 'brand')
    list_filter = ('brand',)
    search_fields = ('name', 'brand__name')


@admin.register(CarBrand)
class CarBrandAdmin(admin.ModelAdmin):
    list_display = ('name',)
    search_fields = ('name',)


@admin.register(CarAnalytics)
class CarAnalyticsAdmin(admin.ModelAdmin):
    list_display = ('generation', 'year', 'engine_volume', 'fuel_type', 'updated_at')
    list_filter = ('fuel_type', 'year', 'generation__model__brand')
    search_fields = ('generation__model__name', 'generation__model__brand__name')


@admin.register(CurrencyRate)
class CurrencyRateAdmin(admin.ModelAdmin):
    list_display = ('char_code', 'rate', 'updated_at')

@admin.register(CarGeneration)
class CarGenerationAdmin(admin.ModelAdmin):
    list_display = ('name', 'model', 'year_start', 'year_end')
    search_fields = ('name', 'model__name', 'model__brand__name')
    list_filter = ('model__brand', 'model')