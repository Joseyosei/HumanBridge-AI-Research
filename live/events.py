"""Small, server-side adapter for current Ticketmaster Discovery listings."""
from datetime import datetime, timezone
import json
import os
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


EVENT_HOSTS = (
    "ticketmaster.com",
    "ticketmaster.co.uk",
    "ticketmaster.ie",
    "ticketmaster.ca",
    "ticketmaster.com.au",
    "ticketmaster.com.mx",
    "ticketmaster.co.nz",
    "ticketmaster.de",
    "ticketmaster.fr",
    "ticketmaster.nl",
    "ticketmaster.es",
    "ticketmaster.be",
    "ticketweb.com",
    "universe.com",
    "frontgatetickets.com",
    "moshtix.com",
)


class EventSourceError(Exception):
    """The upstream event source could not return a usable response."""


def _safe_event_url(value):
    try:
        parsed = urlsplit(value or "")
        host = (parsed.hostname or "").lower()
        allowed = any(host == domain or host.endswith("." + domain) for domain in EVENT_HOSTS)
        return value if parsed.scheme == "https" and allowed else None
    except ValueError:
        return None


def _event(item):
    dates = item.get("dates") or {}
    start = dates.get("start") or {}
    start_at = start.get("dateTime") or start.get("localDate")
    if not start_at or start.get("dateTBA") or start.get("dateTBD"):
        return None
    link = _safe_event_url(item.get("url"))
    if not link:
        return None

    venues = (item.get("_embedded") or {}).get("venues") or []
    venue = venues[0] if venues else {}
    city = (venue.get("city") or {}).get("name") or ""
    country = (venue.get("country") or {}).get("name") or ""
    price_ranges = item.get("priceRanges") or []
    price = None
    if price_ranges:
        first = price_ranges[0]
        currency = first.get("currency") or ""
        low, high = first.get("min"), first.get("max")
        if low is not None and high is not None:
            price = f"{currency} {low:g}–{high:g}".strip()
        elif low is not None:
            price = f"From {currency} {low:g}".strip()

    return {
        "id": str(item.get("id") or ""),
        "title": str(item.get("name") or "Event listing"),
        "date": str(start_at),
        "venue": str(venue.get("name") or "Venue not listed"),
        "city": city,
        "country": country,
        "price": price,
        "url": link,
        "source": "Ticketmaster Discovery",
    }


def search_events(keyword, city, country_code, env=None):
    values = os.environ if env is None else env
    api_key = values.get("TICKETMASTER_API_KEY", "").strip()
    if not api_key:
        return {"configured": False, "events": []}
    if not keyword.strip() or not city.strip() or len(keyword) > 120 or len(city) > 100:
        raise ValueError("Enter an interest and a city or region.")
    country_code = country_code.strip().upper()
    if len(country_code) != 2 or not country_code.isalpha():
        raise ValueError("Choose a two-letter country code.")

    params = urlencode({
        "apikey": api_key,
        "keyword": keyword[:120],
        "city": city[:100],
        "countryCode": country_code,
        "startDateTime": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "size": 40,
        "sort": "eventDate,date.asc",
        "includeTBA": "no",
        "includeTBD": "no",
    })
    request = Request(
        "https://app.ticketmaster.com/discovery/v2/events.json?" + params,
        headers={"Accept": "application/json", "User-Agent": "HumanBridge-Research/1.0"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read(2_000_001))
    except (HTTPError, URLError, TimeoutError, OSError, json.JSONDecodeError) as exc:
        raise EventSourceError("The event source is temporarily unavailable.") from exc

    results = (payload.get("_embedded") or {}).get("events") or []
    events = [event for item in results if (event := _event(item))]
    return {
        "configured": True,
        "fetchedAt": datetime.now(timezone.utc).isoformat(),
        "events": events[:12],
    }
