import httpx

TELEGRAM_API = "https://api.telegram.org/bot{token}/sendMessage"


def _pluralize_apartments(count: int) -> str:
    """Return the correct Russian plural form for 'квартира'."""
    remainder100 = abs(count) % 100
    remainder10 = abs(count) % 10
    if 11 <= remainder100 <= 19:
        return "квартир"
    if remainder10 == 1:
        return "квартира"
    if 2 <= remainder10 <= 4:
        return "квартиры"
    return "квартир"


def _send_message(bot_token: str, chat_id: str, text: str) -> dict:
    """Send a message via the Telegram Bot API."""
    url = TELEGRAM_API.format(token=bot_token)
    try:
        resp = httpx.post(
            url,
            json={"chat_id": chat_id, "text": text, "parse_mode": "HTML"},
            timeout=30,
        )
        resp.raise_for_status()
        return {"ok": True}
    except httpx.HTTPStatusError as exc:
        return {"ok": False, "error": f"HTTP {exc.response.status_code}: {exc.response.text}"}
    except httpx.RequestError as exc:
        return {"ok": False, "error": str(exc)}


def send_report(
    bot_token: str,
    chat_id: str,
    metro_station: str,
    walk_minutes: int,
    max_price: int,
    results: list[dict],
) -> dict:
    """Format and send a daily report to Telegram."""
    price_line = (
        "💰 Цена: без ограничений"
        if max_price == 0
        else f"💰 Цена: до {max_price} ₽"
    )

    if len(results) < 3:
        return {"ok": False, "error": "results must contain at least 3 entries"}

    d1, d2, d3 = results[0], results[1], results[2]
    p1 = _pluralize_apartments(d1["count"])
    p2 = _pluralize_apartments(d2["count"])
    p3 = _pluralize_apartments(d3["count"])

    text = (
        f"📊 Отчёт Авито — Посуточная аренда\n"
        f"🚇 Метро: {metro_station}\n"
        f"🚶 Удалённость: до {walk_minutes} мин\n"
        f"{price_line}\n"
        f"\n"
        f"📅 Сегодня ({d1['checkin']}):       {d1['count']} {p1}\n"
        f"📆 Завтра ({d2['checkin']}):        {d2['count']} {p2}\n"
        f"🗓 Послезавтра ({d3['checkin']}):   {d3['count']} {p3}\n"
        f"\n"
        f"→ Смотреть на Авито: {d1['url']}"
    )

    return _send_message(bot_token, chat_id, text)


def test_connection(bot_token: str, chat_id: str) -> dict:
    """Send a test message to verify the bot is connected."""
    return _send_message(bot_token, chat_id, "✅ Бот подключён! Отчёты будут приходить сюда.")
