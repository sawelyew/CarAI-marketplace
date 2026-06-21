from rest_framework import serializers
from .models import CarBrand, CarModel, CarGeneration, CarListing, CarImage, CurrencyRate


class CarBrandSerializer(serializers.ModelSerializer):

    class Meta:
        model = CarBrand
        fields = ['id', 'name']

    def validate_name(self, value):
        if value.isdigit():
            raise serializers.ValidationError("Название бренда не может состоять только из цифр")
        if len(value) < 3:
            raise serializers.ValidationError("Название слишком короткое.")
        return value


class CarModelSerializer(serializers.ModelSerializer):
    brand_name = serializers.CharField(source="brand.name", read_only=True)

    class Meta:
        model = CarModel
        fields = ['id', 'name', 'brand', 'brand_name']


class CarGenerationSerializer(serializers.ModelSerializer):
    model_name = serializers.CharField(source="model.name", read_only=True)

    class Meta:
        model = CarGeneration
        fields = ['id', 'name', 'year_start', 'year_end', 'model', 'model_name']


class CarImageUploadSerializer(serializers.Serializer):
    urls = serializers.ListField(
        child=serializers.URLField(max_length=500),
        allow_empty=False
    )


class CarImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = CarImage
        fields = ['id', 'image_url', 'position']


class CarListingSerializer(serializers.ModelSerializer):
    user = serializers.CharField(source="user.username", read_only=True)
    images = CarImageSerializer(many=True, read_only=True)

    class Meta:
        model = CarListing
        fields = [
            'id', 'user', 'generation', 'year',
            'price_byn', 'mileage', 'engine_volume', 'fuel_type',
            'transmission', 'description', 'created_at', 'images',
        ]

    def to_representation(self, instance):
        representation = super().to_representation(instance)

        representation['car_details'] = {
            'brand': instance.generation.model.brand.name,
            'model': instance.generation.model.name,
            'generation': instance.generation.name,
        }

        return representation


class CurrencyRateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CurrencyRate
        fields = ['char_code', 'rate', 'updated_at']