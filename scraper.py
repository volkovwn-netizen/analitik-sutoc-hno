"""Avito scraper for daily apartment rentals in Moscow."""

import random
import re
import time
from datetime import datetime, timedelta, timezone

import httpx
from bs4 import BeautifulSoup

from metro_stations import METRO_STATIONS

MSK = timezone(timedelta(hours=3))

BASE_URL = (
    "https://www.avito.ru/moskva/kvartiry/sdam/posutochno"
    "-ASgBAgICAkSSA8gQ8AeQUg"
)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": (
        "text/html,application/xhtml+xml,application/xml;"
        "q=0.9,image/avif,image/webp,*/*;q=0.8"
    ),
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Accept-Encoding": "gzip, deflate, br",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
    "Sec-Fetch-Dest": "document",
    "Sec-Fetch-Mode": "navigate",
    "Sec-Fetch-Site": "none",
    "Sec-Fetch-User": "?1",
}


def _build_url(
    metro_station: str,
    walk_minutes: int,
    max_price: int,
    checkin_date: str,
    checkout_date: str,
) -> str:
    """Build an Avito search URL.

    Args:
        metro_station: Name of the Moscow metro station.
        walk_minutes: Maximum walking distance in minutes.
        max_price: Upper price limit (0 means no limit).
        checkin_date: Check-in date as ``YYYY-MM-DD``.
        checkout_date: Check-out date as ``YYYY-MM-DD``.

    Returns:
        Fully-qualified Avito search URL.

    Raises:
        ValueError: If the metro station is not found.
    """
    metro_id = METRO_STATIONS.get(metro_station)
    if metro_id is None:
        raise ValueError(f"Unknown metro station: {metro_station}")

    params: dict[str, str | int] = {
        "metro": metro_id,
        "foot": walk_minutes,
        "checkin": checkin_date,
        "checkout": checkout_date,
    }
    if max_price > 0:
        params["pmax"] = max_price

    query = "&".join(f"{k}={v}" for k, v in params.items())
    return f"{BASE_URL}?{query}"


def _parse_count(html: str) -> int:
    """Extract the total number of listings from an Avito results page."""
    soup = BeautifulSoup(html, "lxml")

    # Avito typically shows a count like "N объявлений" or "Найдено N объявлений"
    count_tag = soup.find("span", {"data-marker": "page-title/count"})
    if count_tag:
        digits = re.sub(r"\D", "", count_tag.get_text())
        if digits:
            return int(digits)

    # Fallback: look for text matching common listing-count patterns
    for pattern in (
        r"(\d[\d\s]*)\s+объявлен",
        r"Найден[оа]?\s+(\d[\d\s]*)",
    ):
        match = re.search(pattern, html)
        if match:
            digits = re.sub(r"\D", "", match.group(1))
            if digits:
                return int(digits)

    return 0


def search_apartments(
    metro_station: str,
    walk_minutes: int,
    max_price: int,
    checkin_date: str,
    checkout_date: str,
) -> dict:
    """Search Avito for daily apartment rentals near a metro station.

    Args:
        metro_station: Name of the Moscow metro station.
        walk_minutes: Maximum walking distance in minutes.
        max_price: Upper price limit (0 means no limit).
        checkin_date: Check-in date as ``YYYY-MM-DD``.
        checkout_date: Check-out date as ``YYYY-MM-DD``.

    Returns:
        Dict with ``count`` (number of listings found) and ``url``.
    """
    url = _build_url(metro_station, walk_minutes, max_price, checkin_date, checkout_date)
    try:
        with httpx.Client(headers=HEADERS, follow_redirects=True, timeout=15) as client:
            response = client.get(url)
            response.raise_for_status()
        count = _parse_count(response.text)
    except (httpx.HTTPError, OSError):
        count = 0
    return {"count": count, "url": url}


def get_results_for_three_days(
    metro_station: str,
    walk_minutes: int,
    max_price: int,
) -> list[dict]:
    """Search for today, tomorrow, and the day after (Moscow time).

    Args:
        metro_station: Name of the Moscow metro station.
        walk_minutes: Maximum walking distance in minutes.
        max_price: Upper price limit (0 means no limit).

    Returns:
        List of 3 dicts, each with ``checkin`` (DD.MM.YYYY), ``count``, and ``url``.
    """
    today = datetime.now(tz=MSK).date()
    results: list[dict] = []

    for offset in range(3):
        checkin = today + timedelta(days=offset)
        checkout = checkin + timedelta(days=1)

        data = search_apartments(
            metro_station=metro_station,
            walk_minutes=walk_minutes,
            max_price=max_price,
            checkin_date=checkin.strftime("%Y-%m-%d"),
            checkout_date=checkout.strftime("%Y-%m-%d"),
        )

        results.append(
            {
                "checkin": checkin.strftime("%d.%m.%Y"),
                "count": data["count"],
                "url": data["url"],
            }
        )

        if offset < 2:
            time.sleep(random.uniform(1, 3))

    return results
