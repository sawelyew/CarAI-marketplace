import json
from django.conf import settings
from django.core.cache.backends import redis
from openai import OpenAI
import threading
from django.db import connections
from django.core.cache import cache
from .models import CarAnalytics, CurrencyRate
from django.utils import timezone
from celery import shared_task
import requests


def get_ai_car_analytics(prompt_text):
    client = OpenAI(
        base_url = settings.AI_BASE_URL,
        api_key = settings.AI_API_KEY,
    )

    try:
        response = client.chat.completions.create(
            model=settings.AI_MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Ты профессиональный автоподборщик. Твоя задача — выдавать структурированные технические и рыночные отчёты. "
                        "Ты ОБЯЗАН отвечать СТРОГО в формате JSON. "
                        "Структура ответа должна быть следующей: "
                        '{"market_summary": "текст", "common_problems": ["проблема1", "проблема2"], "verdict": "текст"}'
                    )
                },
                {"role": "user", "content": prompt_text}
            ],
            response_format={"type": "json_object"},
            timeout=10.0,
        )

        ai_response_text = response.choices[0].message.content
        return json.loads(ai_response_text), True

    except Exception as e:
        print(f"ОШИБКА ВЫЗОВА OPENAI: {e}")
        error_dict = {
            "market_summary": f"Ошибка AI: {str(e)}",
            "common_problems": [],
            "verdict": "Повторите попытку"
        }
        return error_dict, False


def bg_fetch_ai_analytics(analytics_id, prompt_text, redis_key):
    connections.close_all()
    ai_json, is_success = get_ai_car_analytics(prompt_text)
    connections.close_all()

    try:
        analytics_obj = CarAnalytics.objects.get(id=analytics_id)
        analytics_obj.status = 'completed' if is_success else 'failed'
        analytics_obj.ai_data = ai_json
        analytics_obj.save()

        if is_success:
            cache.set(redis_key, ai_json, timeout=86400)

    except Exception as e:
        print(f"КРИТИЧЕСКАЯ ОШИБКА В ТАСКЕ: {e}")
        pass
    finally:
        connections.close_all()


class NBRBAdapter:

    @staticmethod
    def parse(json_data):
        normalized_data = {}
        for item in json_data:
            abbr = item.get('Cur_Abbreviation')
            scale = item.get('Cur_Scale', 1)
            raw_rate = item.get('Cur_OfficialRate')

            if abbr and raw_rate:
                normalized_data[abbr] = float(raw_rate) / scale
        return normalized_data


class SomeOtherBankAdapter:

    @staticmethod
    def parse(json_data):
        normalized_data = {}
        # Для формата типа: {"rates": {"USD": 3.22, "EUR": 3.50}}
        rates = json_data.get("rates", {})
        for abbr, value in rates.items():
            normalized_data[abbr] = float(value)
        return normalized_data


@shared_task
def update_exchange_rates_task():
    url = settings.CURRENCY_API_URL
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            rates_dict = NBRBAdapter.parse(response.json())

            needed_currencies = {'USD', 'EUR', 'RUB'}
            for abbr in needed_currencies:
                if abbr in rates_dict:
                    CurrencyRate.objects.update_or_create(
                        char_code=abbr,
                        defaults={'rate': rates_dict[abbr]}
                    )
            print(f"[{timezone.now()}] Курсы валют успешно обновлены.")
            return True
    except Exception as e:
        print(f"Ошибка при обновлении курсов валют: {e}")
        return False