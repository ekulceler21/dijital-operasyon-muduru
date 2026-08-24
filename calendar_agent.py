"""Google Calendar (Türkiye resmi tatilleri + dini bayramlar) takvimi
entegrasyonu. Kamuya açık ICS beslemesini çeker, önbelleğe alır ve
bayram/resmi tatil sınıflandırmasıyla döndürür."""

import datetime
import json
import os
import re
from typing import Any

import requests

CALENDAR_DIR = os.path.join(os.path.dirname(__file__), "data")
CALENDAR_CACHE = os.path.join(CALENDAR_DIR, "tr_holidays_cache.json")
HOLIDAY_FEED = "https://calendar.google.com/calendar/ical/tr.turkish%23holiday@group.v.calendar.google.com/public/basic.ics"
CACHE_TTL_DAYS = 14
FETCH_TIMEOUT_SEC = 6

_RE_VDATE = re.compile(r"DTSTART;VALUE=DATE:(\d{4})(\d{2})(\d{2})")
_RE_SUMMARY = re.compile(r"SUMMARY:(.*?)(?:\r?\n|$)")

# İşlem içinde tekrarlayan takvim okumaları için hafıza önbelleği.
_mem: dict[str, Any] = {"date": None, "events": None}


def _mem_valid() -> bool:
    return _mem["events"] is not None and _mem["date"] == datetime.date.today()


def invalidate_mem_cache() -> None:
    _mem["date"] = None
    _mem["events"] = None


def _classify(summary: str) -> str:
    lower = summary.lower()
    if "arife" in lower:
        return "arife"
    # Dini bayramlar (Ramazan/Kurban) ve Ramazan'ın 1. günü
    if any(k in lower for k in ("ramazan bayram", "kurban bayram", "1 ramazan", "sacrifice", "feast")):
        return "bayram"
    # Diğer bayramlar/resmi tatiller (23 Nisan, 19 Mayıs, Yılbaşı, Cumhuriyet...)
    return "resmi"


def _parse_ics(content: str) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for block in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", content, re.S):
        m = _RE_VDATE.search(block)
        s = _RE_SUMMARY.search(block)
        if not m or not s:
            continue
        date = f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
        summary = s.group(1).strip().replace("\\,", ",").strip()
        if not summary or (date, summary) in seen:
            continue
        seen.add((date, summary))
        events.append(
            {
                "date": date,
                "name": summary,
                "type": _classify(summary),
                "half_day": "yarım gün" in summary.lower(),
            }
        )
    events.sort(key=lambda e: e["date"])
    return events


def fetch_holidays(force: bool = False, use_cache_only: bool = False) -> list[dict[str, Any]]:
    """Google Calendar Türkiye takvimini çeker ve önbelleğe alır.

    use_cache_only=True: ağ çağrısı yapmaz — sadece hafıza/disk önbelleğini
    döner (okun hızı ve ağ yokluğu için fast-path).
    """
    if not force and _mem_valid():
        return _mem["events"]

    os.makedirs(CALENDAR_DIR, exist_ok=True)
    if not force and os.path.exists(CALENDAR_CACHE):
        try:
            with open(CALENDAR_CACHE, encoding="utf-8") as f:
                cache = json.load(f)
            fetched_at = datetime.date.fromisoformat(cache.get("fetched_at", "2000-01-01"))
            if (datetime.date.today() - fetched_at).days <= CACHE_TTL_DAYS:
                _mem["date"] = datetime.date.today()
                _mem["events"] = cache.get("events", [])
                return _mem["events"]
        except (json.JSONDecodeError, ValueError, OSError):
            pass

    if use_cache_only:
        # Ağa hiç çıkma; eski (varsa) disk önbelleğini kullan
        try:
            with open(CALENDAR_CACHE, encoding="utf-8") as f:
                events = json.load(f).get("events", [])
            _mem["date"] = datetime.date.today()
            _mem["events"] = events
            return events
        except (json.JSONDecodeError, OSError):
            return []

    try:
        resp = requests.get(HOLIDAY_FEED, timeout=FETCH_TIMEOUT_SEC)
        resp.raise_for_status()
        events = _parse_ics(resp.text)
    except requests.RequestException:
        # Ağ hatasında eski önbelleğe düş
        if os.path.exists(CALENDAR_CACHE):
            try:
                with open(CALENDAR_CACHE, encoding="utf-8") as f:
                    events = json.load(f).get("events", [])
                _mem["date"] = datetime.date.today()
                _mem["events"] = events
                return events
            except (json.JSONDecodeError, OSError):
                pass
        return []

    _mem["date"] = datetime.date.today()
    _mem["events"] = events
    try:
        with open(CALENDAR_CACHE, "w", encoding="utf-8") as f:
            json.dump({"fetched_at": datetime.date.today().isoformat(), "events": events}, f, ensure_ascii=False)
    except OSError:
        pass
    return events
