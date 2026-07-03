# CarAI marketplace
RESTful API сервис для платформы объявлений по продаже автомобилей. Проект представляет собой бэкенд-приложение с интеграцией ИИ-аналитики, кэшированием запросов и автоматизированным планировщиком фоновых задач.

## Ссылки
- **API Documentation (Swagger):** [https://carai-marketplace-production.up.railway.app/api/schema/swagger-ui/](https://carai-marketplace-production.up.railway.app/api/schema/swagger-ui/)

## Содержание
- [Технологии](#технологии)
- [Ключевой функционал](#ключевой-функционал)
- [Запуск проекта](#запуск-проекта)

## Технологии
- **Backend:** Python 3.13, Django, Django REST Framework
- **Database:** PostgreSQL 18.4 (Serverless)
- **In-Memory DB / Broker:** Redis (Serverless)
- **Task Queue:** Celery
- **Deployment:** Railway, Docker

## Ключевой функционал
- **ИИ аналитика поколений авто:** Интеграция с внешним AI API для генерации детальных отчетов о "слабых местах" автомобиля. Тяжелые сетевые I/O-bound запросы полностью вынесены из основного потока Django-views в фоновые задачи Celery. 
- **Кэширование (Redis):** Для минимизации нагрузки на основную базу данных и снижения времени отклика API внедрено кэширование частых и ресурсоёмких запросов.
- **Автоматизированная фоновая синхронизация курсов валют (Celery + Celery Beat):** Логика обновления курсов валют полностью изолирована от основного веб-сервера: планировщик Celery Beat раз в сутки запускает фоновую задачу, которая запрашивает актуальные данные у API Национального банка и обновляет информацию в базе данных. В качестве брокера сообщений для Celery выступает Redis.
- **Контейнеризация и Деплой:** Веб-приложение полностью контейнеризировано с помощью Docker и развёрнуто на платформе Railway. 

## Запуск проекта

### Настройка переменных окружения (.env)
Создайте файл .env в корневой директории проекта и заполните его по следующему шаблону:
```
DEBUG=
SECRET_KEY=
DATABASE_URL=
REDIS_URL=
AI_API_KEY=
AI_BASE_URL=
AI_MODEL_NAME=
CELERY_BROKER_URL=
CELERY_RESULT_BACKEND=
CURRENCY_API_URL=
ALLOWED_HOSTS=
```


### Запуск через Docker Compose
Убедитесь, что у вас установлены Docker и Docker Compose. Этот способ одной командой поднимет само Django-приложение и Celery-воркеры с Celery Beat.
```
docker-compose up -d --build
```
После этого API будет доступно по адресу: ```http://127.0.0.1:8000/```


### Локальный запуск
Если вы хотите запустить проект локально без Docker, вам понадобятся установленный Python 3.13 и доступ к вашим облачным базам.
#### Шаг 1. Установка зависимостей и запуск Django
```
cd backend

python -m venv venv
source venv/bin/activate  # Для macOS/Linux
# venv\Scripts\activate  # Для Windows

pip install -r requirements.txt

python manage.py migrate
python manage.py runserver
```
#### Шаг 2. Запуск Celery (в отдельном терминале)
```
celery -A core worker --pool=gevent --concurrency=100 -l info

celery -A core beat -l info
```
