from django.core.cache import cache
from .models import CarAnalytics
from .services import fetch_ai_analytics
from .models import CurrencyRate
from celery import shared_task
from django.conf import settings
import requests


@shared_task(bind=True, max_retries=3)
def run_analytics_task(self, analytics_id: int, prompt_text: str, redis_key: str):
    try:
        ai_json_dict = fetch_ai_analytics(prompt_text)

        analytics = CarAnalytics.objects.get(id=analytics_id)
        analytics.ai_data = ai_json_dict
        analytics.status = "completed"
        analytics.save()

        cache.set(redis_key, ai_json_dict, 86400)

    except Exception as e:
        try:
            countdown = 2 ** self.request.retries
            raise self.retry(exc=e, max_retries=countdown)
        except self.MaxRetriesExceededError:
            analytics = CarAnalytics.objects.get(id=analytics_id)
            analytics.ai_data = {"error": "Сервис аналитики временно недоступен. Попробуйте позже."}
            analytics.status = "failed"
            analytics.save()

            cache.delete(redis_key)


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def update_exchange_rates_task(self):
    url = settings.CURRENCY_API_URL
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        if response.status_code == 200:
            rates_json = response.json()
            needed_currencies = {'USD', 'EUR', 'RUB'}

            for item in rates_json:
                abbr = item.get('Cur_Abbreviation')
                if abbr in needed_currencies:
                    scale = item.get('Cur_Scale', 1)
                    raw_rate = item.get('Cur_OfficialRate')
                    if raw_rate:
                        final_rate = float(raw_rate) / scale
                        CurrencyRate.objects.update_or_create(
                            char_code=abbr,
                            defaults={'rate': final_rate}
                        )
        return True
    except (requests.RequestException, ValueError) as e:
        try:
            raise self.retry(exc=e)
        except self.MaxRetriesExceededError:
            return False