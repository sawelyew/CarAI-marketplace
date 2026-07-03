import json
from django.conf import settings
from openai import OpenAI


def generate_prompt_text(brand_name, car_model_name, generation_name, year, fuel_type, engine_volume, transmission):
     return (
        f"Сделай подробный экспертный анализ автомобиля {brand_name} {car_model_name} ({generation_name}). "
        f"Год выпуска: {year}, Тип топлива: {fuel_type}, Объем двигателя: {engine_volume}л., Коробка передач: {transmission}"
        f"Опиши болячки, надежность этой связки мотора и коробки, а также вердикт по рынку. "
        f"Ответ верни строго в формате JSON с ключами: market_summary (строка), common_problems (массив строк), verdict (строка)."
    )


def fetch_ai_analytics(prompt_text: str) -> str:
    client = OpenAI(api_key=settings.AI_API_KEY, base_url=settings.AI_BASE_URL)
    response = client.chat.completions.create(
        model=settings.AI_MODEL_NAME,
        messages=[
        {
            "role": "system",
            "content": (
                "Ты - профессиональный автомобильный эксперт. "
                "Отвечай СТРОГО в формате валидного JSON-объекта. "
                "JSON должен содержать ровно три ключа: \n"
                "1. 'market_summary' (строка с общим обзором рынка)\n"
                "2. 'common_problems' (список/массив строк с частыми болячками машины)\n"
                "3. 'verdict' (строка с итоговым выводом и рекомендацией к покупке).\n"
                "Не добавляй никаких markdown-разметок (типа ``json) снаружи ответа, только чистый JSON."
            )
        },
        {"role": "user", "content": prompt_text}
    ],
        response_format={"type": "json_object"},
        timeout=60.0,
    )
    raw_json_content = response.choices[0].message.content.strip()
    try:
        ai_json_dict = json.loads(raw_json_content)
        return ai_json_dict
    except json.JSONDecodeError:
        return {
            "market_summary": "Ошибка парсинга ответа нейросети.",
            "common_problems": ["Не удалось извлечь данные"],
            "verdict": raw_json_content
        }