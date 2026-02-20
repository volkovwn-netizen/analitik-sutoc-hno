# 🏠 Avito Daily Rentals Analytics Bot

> Аналитический бот для мониторинга посуточных квартир на Авито.
> Считает доступные предложения по заданным фильтрам, запускается по расписанию и отправляет отчёт менеджеру в Telegram.

## 📌 Описание проекта

Веб-приложение с графическим интерфейсом, которое:

- Парсит сайт **avito.ru** — раздел «Квартиры посуточно» (Москва)
- Позволяет задавать фильтры: метро, расстояние, дата, цена
- Считает количество доступных квартир за **сегодня / завтра / послезавтра**
- Запускается автоматически **каждый день в заданное время**
- Отправляет **отчёт в Telegram** менеджеру

## 🛠 Технический стек

| Компонент | Технология |
|-----------|-----------|
| Backend | Python 3.11+, Flask |
| Парсинг | httpx + BeautifulSoup4 |
| Планировщик | APScheduler |
| Telegram | Telegram Bot API (httpx) |
| Frontend | HTML5 + CSS3 + Vanilla JS |
| Конфиг | config.json, .env |

## 📁 Структура проекта

```
├── app.py                  # Flask сервер, API-эндпоинты
├── scraper.py              # Парсинг Авито
├── metro_stations.py       # Словарь станций метро МСК → ID Авито
├── telegram_notifier.py    # Отправка отчётов в Telegram
├── scheduler.py            # Ежедневное расписание (APScheduler)
├── config.json             # Сохранённые настройки
├── .env                    # Секреты (токен, chat_id)
├── .env.example            # Шаблон
├── requirements.txt
└── templates/
    └── index.html          # Веб-интерфейс
```

## ⚙️ Установка и запуск

### 1. Клонировать репозиторий

```bash
git clone https://github.com/your-username/avito-analytics-bot.git
cd avito-analytics-bot
```

### 2. Установить зависимости

```bash
pip install -r requirements.txt
```

### 3. Настроить переменные окружения

```bash
cp .env.example .env
```

Заполнить `.env`:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here
```

### 4. Запустить

```bash
python app.py
```

Открыть в браузере: **http://localhost:5001**

## 🔌 API-эндпоинты

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `GET` | `/` | Главная страница (UI) |
| `POST` | `/api/search` | Запуск поиска с фильтрами |
| `POST` | `/api/save-settings` | Сохранить настройки |
| `POST` | `/api/test-telegram` | Тест подключения к Telegram |
| `POST` | `/api/send-report` | Отправить отчёт вручную |
| `POST` | `/api/set-schedule` | Установить расписание |
| `GET` | `/api/schedule-status` | Статус расписания |
| `GET` | `/api/get-settings` | Текущие настройки |
| `GET` | `/api/metro-search?q=` | Поиск станции метро |

## 📄 Лицензия

MIT