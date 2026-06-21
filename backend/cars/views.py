import threading
from rest_framework import status, mixins, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated, IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.response import Response
from rest_framework.exceptions import ValidationError, NotFound
from .models import CarBrand, CarModel, CarGeneration, CarListing, CarImage, CarAnalytics, CurrencyRate
from .permissions import IsAdminOrReadOnly, IsOwnerOrReadOnly
from .serializers import CarBrandSerializer, CarModelSerializer, CarGenerationSerializer, CarListingSerializer, \
    CarImageUploadSerializer, CurrencyRateSerializer
from django.core.cache import cache
from .services import get_ai_car_analytics, bg_fetch_ai_analytics
from django_filters.rest_framework import DjangoFilterBackend
from .filters import CarModelFilter, CarGenerationFilter, CarListingFilter
from drf_spectacular.utils import extend_schema, OpenApiParameter
from drf_spectacular.types import OpenApiTypes


class CarBrandViewSet(viewsets.ModelViewSet):
    queryset = CarBrand.objects.all()
    serializer_class = CarBrandSerializer
    permission_classes = [IsAdminOrReadOnly]


class CarModelViewSet(viewsets.ModelViewSet):
    queryset = CarModel.objects.all().order_by("name")
    serializer_class = CarModelSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_class = CarModelFilter

    def filter_queryset(self, queryset):
        if self.detail:
            return queryset
        return super().filter_queryset(queryset)



class CarGenerationViewSet(viewsets.ModelViewSet):
    serializer_class = CarGenerationSerializer
    permission_classes = [IsAdminOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_class = CarGenerationFilter

    def get_queryset(self):
        if self.detail:
            return CarGeneration.objects.all().select_related("model__brand")
        return CarGeneration.objects.all().order_by("year_start")

    def filter_queryset(self, queryset):
        if self.detail:
            return queryset
        return super().filter_queryset(queryset)


    @extend_schema(
        summary="ИИ аналитика автомобиля",
        parameters=[
            OpenApiParameter('year', OpenApiTypes.INT, required=True, description="Год выпуска"),
            OpenApiParameter('fuel_type', OpenApiTypes.STR, required=True, description="Тип топлива"),
            OpenApiParameter('engine_volume', OpenApiTypes.NUMBER, required=True,
                             description="Объем двигателя (например, 2.0)"),
            OpenApiParameter('transmission', OpenApiTypes.STR, required=True, description="Коробка передач"),
        ]
    )
    @action(detail=True, methods=["GET"], url_path="ai-valuation")
    def ai_valuation(self, request, pk=None):
        generation = self.get_object()
        car_model = generation.model

        year = request.query_params.get('year')
        fuel_type = request.query_params.get('fuel_type')
        engine_volume = request.query_params.get('engine_volume')
        transmission = request.query_params.get('transmission')

        if not all([year, fuel_type, engine_volume]):
            return Response(
                {"detail": "Параметры year, fuel_type, engine_volume и transmission обязательны."},
                status=status.HTTP_400_BAD_REQUEST
            )

        redis_key = f"ai_val_model_{generation.id}_{year}_{fuel_type}_{engine_volume}_{transmission}"
        cached_response = cache.get(redis_key)
        if cached_response:
            return Response({"status": "completed", "ai_data": cached_response}, status=status.HTTP_200_OK)

        analytics_obj = CarAnalytics.objects.filter(
            generation=generation, year=year, fuel_type=fuel_type,
            engine_volume=engine_volume, transmission=transmission
        ).first()

        if analytics_obj:
            if analytics_obj.status == "completed":
                cache.set(redis_key, analytics_obj.ai_data, 86400)
                return Response({"status": "completed", "ai_data": analytics_obj.ai_data}, status=status.HTTP_200_OK)

            elif analytics_obj.status == "pending":
                return Response(
                    {"status": "pending",
                     "message": "Аналитика генерируется нейросетью. Пожалуйста, обновите страницу через несколько секунд."},
                    status=status.HTTP_202_ACCEPTED,
                )
            elif analytics_obj.status == "failed":
                analytics_obj.delete()

        new_analytics = CarAnalytics.objects.create(
            generation=generation, year=year, fuel_type=fuel_type,
            engine_volume=engine_volume, transmission=transmission,
            status='pending'
        )

        brand_name = car_model.brand.name
        prompt = (
            f"Сделай подробный экспертный анализ автомобиля {brand_name} {car_model.name} ({generation.name}). "
            f"Год выпуска: {year}, Тип топлива: {fuel_type}, Объем двигателя: {engine_volume}л., Коробка передач: {transmission}"
            f"Опиши болячки, надежность этой связки мотора и коробки, а также вердикт по рынку. "
            f"Ответ верни строго в формате JSON с ключами: market_summary (строка), common_problems (массив строк), verdict (строка)."
        )

        t = threading.Thread(
            target=bg_fetch_ai_analytics,
            args=(new_analytics.id, prompt, redis_key),
        )
        t.start()

        return Response({
            "status": "pending",
            "message": "Процесс аналитики успешно запущен. Результат будет готов через 10-30 секунд."
        }, status=status.HTTP_202_ACCEPTED)


class CarListingViewSet(viewsets.ModelViewSet):
    queryset = CarListing.objects.all()
    serializer_class = CarListingSerializer
    permission_classes = [IsAuthenticatedOrReadOnly, IsOwnerOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_class = CarListingFilter


    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


    @action(detail=False, methods=["GET"], permission_classes=[IsAuthenticated])
    def my(self, request):
        user_listings = CarListing.objects.filter(user=request.user).order_by("-created_at")
        serializer = CarListingSerializer(user_listings, many=True)
        return Response(serializer.data)


    @action(detail=True, methods=["POST"], permission_classes=[IsAuthenticated], serializer_class=CarImageUploadSerializer)
    def upload_image(self, request, pk=None):
        listing = self.get_object()

        if listing.user != request.user:
            return Response(
                {"detail": "Вы можете добавлять фото только в свои объявления"},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CarImageUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        urls = serializer.validated_data["urls"]
        image_objects = []

        for index, url in enumerate(urls):
            image_objects.append(
                CarImage(listing=listing, image_url=url, position=index)
            )

        CarImage.objects.bulk_create(image_objects)
        return Response(
            {"status": f"Успешно привязано {len(image_objects)} картинок."},
            status=status.HTTP_201_CREATED,
        )


class CurrencyRateViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CurrencyRate.objects.all()
    serializer_class = CurrencyRateSerializer
    permission_classes = [AllowAny]