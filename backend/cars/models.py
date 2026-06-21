import uuid
import os
from django.db import models
from django.contrib.auth.models import User


class CarBrand(models.Model):
    name = models.CharField(max_length = 100)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'car_brand'
        verbose_name = 'Car Brand'
        verbose_name_plural = 'Car Brands'
        ordering = ['name']


class CarModel(models.Model):
    name = models.CharField(max_length = 100)
    brand = models.ForeignKey(CarBrand, on_delete = models.CASCADE)

    def __str__(self):
        return self.name

    class Meta:
        db_table = 'car_model'
        verbose_name = 'Car Model'
        verbose_name_plural = 'Car Models'
        ordering = ['name']


class CarGeneration(models.Model):
    model = models.ForeignKey(
        'CarModel',
        on_delete=models.CASCADE,
        related_name='generations',
        verbose_name="Model"
    )
    name = models.CharField(max_length=50, verbose_name="Generation Name")
    year_start = models.PositiveIntegerField(verbose_name="Start Year")
    year_end = models.PositiveIntegerField(null=True, blank=True, verbose_name="End Year")

    class Meta:
        verbose_name = "Car Generation"
        verbose_name_plural = "Car Generations"

    def __str__(self):
        return f"{self.model.brand.name} {self.model.name} ({self.name})"


class FuelType(models.TextChoices):
    PETROL = 'petrol', 'Бензин'
    DIESEL = 'diesel', 'Дизель'
    ELECTRIC = 'electric', 'Электро'
    HYBRID = 'hybrid', 'Гибрид'


class TransmissionType(models.TextChoices):
    MANUAL = 'manual', 'Механика'
    AUTOMATIC = 'automatic', 'Автомат'
    ROBOT = 'robot', 'Робот'
    CVT = 'cvt', 'Вариатор'


class CarListing(models.Model):
    user = models.ForeignKey(User, on_delete = models.CASCADE)
    generation = models.ForeignKey(
        CarGeneration,
        on_delete=models.PROTECT,
        related_name='listings',
        verbose_name="Generation"
    )
    year = models.PositiveIntegerField()
    price_byn = models.DecimalField(
        max_digits = 10,
        decimal_places = 2,
        verbose_name = "Цена (BYN)"
    )
    mileage = models.PositiveIntegerField()
    engine_volume = models.DecimalField(
        max_digits = 3,
        decimal_places = 1,
        verbose_name = "Объем двигателя"
    )
    fuel_type = models.CharField(max_length = 20, choices = FuelType.choices)
    transmission = models.CharField(max_length = 20, choices=TransmissionType.choices)
    description = models.TextField(max_length = 500)
    created_at = models.DateTimeField(auto_now_add = True)

    @property
    def title(self):
        return f"{self.model.brand.name} {self.model.name}, {self.year} г."

    def __str__(self):
        return self.title

    class Meta:
        db_table = 'car_listing'
        verbose_name = 'Car Listing'
        verbose_name_plural = 'Car Listings'
        ordering = ['-created_at']


class CarImage(models.Model):
    listing = models.ForeignKey(CarListing, on_delete = models.CASCADE, related_name = 'images', verbose_name = "Объявление")
    image_url = models.URLField(max_length=500, verbose_name = "Ссылка на фото")
    position = models.PositiveIntegerField(default = 0, verbose_name = "Позиция")

    def __str__(self):
        return f"Фото для объявления #{self.listing_id} (Поз. {self.position})"

    class Meta:
        db_table = 'car_image'
        verbose_name = 'Car Image'
        verbose_name_plural = 'Car Images'
        ordering = ['position']


class CarAnalytics(models.Model):
    STATUS_CHOICES = (
        ('pending', 'В очереди/Генерация'),
        ('completed', 'Завершено'),
        ('failed', 'Ошибка генерации'),
    )
    generation = models.ForeignKey(CarGeneration, related_name='analytics', verbose_name="Поколение авто", on_delete=models.CASCADE)
    engine_volume = models.DecimalField(max_digits=3, decimal_places=1, verbose_name="Объем двигателя")
    year = models.PositiveIntegerField(verbose_name="Год выпуска")
    fuel_type = models.CharField(max_length=20, choices=FuelType.choices, verbose_name="Тип топлива")
    ai_data = models.JSONField(verbose_name="Данные ИИ-аналитики", null=True, blank=True)
    updated_at = models.DateTimeField(auto_now = True, verbose_name="Дата обновления данных")
    transmission = models.CharField(max_length = 20, choices = TransmissionType.choices)
    status = models.CharField(max_length = 20, choices = STATUS_CHOICES, default="pending")

    class Meta:
        db_table = 'car_analytics'
        verbose_name = 'AI Car Analytics'
        verbose_name_plural = 'AI Car Analytics'
        constraints = [
            models.UniqueConstraint(
                fields=['generation', 'year', 'fuel_type', 'engine_volume'],
                name='unique_car_analytics_combination'
            )
        ]

    def __str__(self):
        return f"Аналитика: {self.generation.model.name} {self.generation.name}, {self.year} г., {self.fuel_type}, {self.engine_volume}"


class CurrencyRate(models.Model):
    char_code = models.CharField(max_length = 3, unique = True, verbose_name="Код валюты (USD, EUR)")
    rate = models.DecimalField(max_digits = 7, decimal_places = 4, verbose_name="Курс к BYN")
    updated_at = models.DateTimeField(auto_now = True, verbose_name="Дата обновления курса")

    class Meta:
        db_table = 'currency_rates'
        verbose_name = 'Currency Rate'
        verbose_name_plural = 'Currency Rates'

    def __str__(self):
        return f"{self.char_code}: {self.rate}"