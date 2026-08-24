"""OpenWeatherMap entegrasyonu ve hava durumuna göre işletme özelinde
stok / satın alma önerileri üreten deterministik motor."""

import datetime
import json
import math
import os
import time
from typing import Any

import requests

import data_store

OWM_KEY = os.getenv("OPENWEATHER_API_KEY", "")
OWM_CURRENT_URL = "https://api.openweathermap.org/data/2.5/weather"
OWM_FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"

# Yapışkan/cache katmanı: API'yi ağ başarısızlıklarında ve hızlı ankette
# gereksiz yormamak için sonuçları disk + bellek üzerinden 30 dk saklar.
WEATHER_CACHE_TTL_SEC = 30 * 60
WEATHER_CACHE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "weather_cache.json")

_mem_cache: dict[str, dict[str, Any]] = {}


def _cache_key(lat: float, lon: float) -> str:
    return f"{round(float(lat), 2)}:{round(float(lon), 2)}"


def _read_disk_cache() -> dict[str, Any]:
    try:
        with open(WEATHER_CACHE_FILE, encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return {}


def _write_disk_cache(entries: dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(WEATHER_CACHE_FILE), exist_ok=True)
        with open(WEATHER_CACHE_FILE, "w", encoding="utf-8") as fh:
            json.dump(entries, fh, ensure_ascii=False)
    except OSError:
        pass


def _cache_get(lat: float, lon: float) -> dict[str, Any] | None:
    key = _cache_key(lat, lon)
    mem = _mem_cache.get(key)
    if mem and time.time() - mem.get("fetched_at", 0) <= WEATHER_CACHE_TTL_SEC:
        if mem.get("payload"):
            return mem["payload"]
    disk = _read_disk_cache().get(key)
    if disk and time.time() - disk.get("fetched_at", 0) <= WEATHER_CACHE_TTL_SEC:
        if disk.get("payload"):
            return disk["payload"]
    return None


def _cache_put(lat: float, lon: float, payload: dict[str, Any]) -> None:
    key = _cache_key(lat, lon)
    entry = {"fetched_at": time.time(), "payload": payload}
    _mem_cache[key] = entry
    disk = _read_disk_cache()
    disk[key] = entry
    disk = {k: v for k, v in sorted(disk.items(), key=lambda kv: kv[1].get("fetched_at", 0))[-16:]}
    _write_disk_cache(disk)

# Ürün kategorisi / adı anahtar kelimeleri -> hava durumu talebi profili
DEMAND_PROFILES: dict[str, dict[str, list[str]]] = {
    "hot": {
        "keywords": [
            "ayran", "soda", "limonata", "dondurma", "soğuk içecek", "soğuk",
            "içecek", "meşrubat", "gazoz", "meyve suyu", "salata", "yeşillik",
            "mevsim salata", "taze", "buzlu",
        ],
        "categories": ["İçecek", "Soğuk İçecek", "Salata", "Tatlı"],
    },
    "cold": {
        "keywords": [
            "çorba", "sıcak", "çay", "kahve", "sahlep", "salep", "kumpir",
            "mantı", "sıcak sandviç", "wok", "kızartma",
        ],
        "categories": ["Çorba", "Sıcak İçecek", "Ana Yemek"],
    },
    "rain": {
        "keywords": ["paket", "kutu", "ambalaj", "poşet", "bardak", "servis"],
        "categories": ["Paketleme", "Sarf"],
    },
    "dairy": {
        "keywords": ["süt", "yoğurt", "peynir", "kaymak", "krema", "tereyağ"],
        "categories": ["Süt Ürünleri"],
    },
    "ice": {
        "keywords": ["buz", "dondurma", "soğuk"],
        "categories": ["Soğuk Depo", "İçecek"],
    },
}


def is_configured() -> bool:
    return bool(OWM_KEY)


def _parse_weather(json_body: dict[str, Any]) -> dict[str, Any]:
    main = json_body.get("main", {})
    cond = (json_body.get("weather") or [{}])[0]
    return {
        "temp": round(main.get("temp", 0), 1),
        "feels_like": round(main.get("feels_like", 0), 1),
        "humidity": main.get("humidity", 0),
        "pressure": main.get("pressure", 0),
        "wind_speed": round((json_body.get("wind") or {}).get("speed", 0), 1),
        "condition_code": cond.get("id", 800),
        "description": cond.get("description", ""),
        "icon": cond.get("icon", "01d"),
        "clouds": (json_body.get("clouds") or {}).get("all", 0),
    }


def get_weather(lat: float, lon: float) -> dict[str, Any] | None:
    """OpenWeatherMap'ten anlık hava + 24 saatlik (3 saatlik aralıklarla)
    tahmin çeker. Ağ hatasında son güncel cache'e düşer; yoksa None döner."""
    if not OWM_KEY:
        return None

    cached = _cache_get(lat, lon)
    if cached:
        return cached

    params = {
        "lat": lat,
        "lon": lon,
        "units": "metric",
        "lang": "tr",
        "appid": OWM_KEY,
    }
    try:
        current = requests.get(OWM_CURRENT_URL, params=params, timeout=6)
        current.raise_for_status()
        forecast = requests.get(OWM_FORECAST_URL, params={**params, "cnt": 8}, timeout=6)
        forecast.raise_for_status()
    except requests.RequestException:
        # Ağ yok / key hatalı: eski cache'i kullan (varsa)
        return cached

    current_body = current.json()
    forecast_body = forecast.json()

    city = current_body.get("name") or forecast_body.get("city", {}).get("name") or "Konum"

    forecast_list: list[dict[str, Any]] = []
    for slot in (forecast_body.get("list") or [])[:8]:
        ts = slot.get("dt")
        main = slot.get("main", {})
        cond = (slot.get("weather") or [{}])[0]
        rain = (slot.get("rain") or {}).get("3h", 0)
        snow = (slot.get("snow") or {}).get("3h", 0)
        forecast_list.append(
            {
                "dt": ts,
                "time": datetime.datetime.fromtimestamp(ts).strftime("%H:%M") if ts else "",
                "temp": round(main.get("temp", 0), 1),
                "condition_code": cond.get("id", 800),
                "description": cond.get("description", ""),
                "icon": cond.get("icon", "01d"),
                "precipitation_mm": round(float(rain or snow or 0), 1),
            }
        )

    payload = {
        "city": city,
        "current": _parse_weather(current_body),
        "forecast": forecast_list,
    }
    _cache_put(lat, lon, payload)
    return payload


def _precipitation_mm(forecast: list[dict[str, Any]]) -> float:
    return round(sum(float(f.get("precipitation_mm", 0)) for f in forecast), 1)


def _classify(current: dict[str, Any], forecast: list[dict[str, Any]]) -> dict[str, bool]:
    temp = float(current.get("temp", 20))
    code = int(current.get("condition_code", 800))
    rain_total = _precipitation_mm(forecast)
    return {
        "hot": temp >= 26,
        "cold": temp <= 8,
        "rain": rain_total >= 1.0 or (100 <= code < 600),
        "snow": 600 <= code < 700,
        "storm": 200 <= code < 300,
        "fog": 700 <= code < 800,
    }


def _avg_daily_consumption(data: dict[str, Any], sku: str) -> float:
    today = datetime.date.today()
    cutoff = (today - datetime.timedelta(days=14)).isoformat()
    total = 0.0
    count = 0
    for row in data.get("pos_sales", []):
        d = row.get("date")
        if d and d >= cutoff and row.get("sku") == sku:
            total += float(row.get("consumed_qty", 0) or 0)
            count += 1
    if count == 0:
        return 0.0
    days = max(1, (today - datetime.date.fromisoformat(cutoff)).days)
    return round(total / days, 3)


def _matches_product(product: dict[str, Any], profile: dict[str, list[str]]) -> bool:
    name = (product.get("name") or "").lower()
    cat = (product.get("category") or "").lower()
    keywords = [k.lower() for k in profile.get("keywords", [])]
    categories = [c.lower() for c in profile.get("categories", [])]
    if any(k in name for k in keywords):
        return True
    if any(c in cat for c in categories):
        return True
    return False


def _build_reorder_advice(
    data: dict[str, Any],
    weather: dict[str, bool],
    boost: float,
) -> tuple[list[dict[str, Any]], list[str]]:
    """Hava durumuna göre talep artışı beklenen ürünlerin malzemeleri için
    yeniden sipariş önerisi üretir."""
    products = data.get("products", [])
    affected: list[dict[str, Any]] = []
    affected_names: set[str] = set()

    for profile_key in ("hot", "cold", "rain"):
        if not weather.get(profile_key):
            continue
        profile = DEMAND_PROFILES.get(profile_key, {})
        for product in products:
            if _matches_product(product, profile):
                affected.append(product)
                affected_names.add(product.get("name", ""))

    if not affected:
        return [], sorted(affected_names)

    inventory = {i["sku"]: i for i in data.get("inventory", [])}
    recipe_need: dict[str, float] = {}
    for product in affected:
        for ing in data_store.parse_recipe(product.get("recipe")):
            sku = ing.get("sku")
            if not sku or sku not in inventory:
                continue
            qty = float(ing.get("qty", 0) or 0)
            recipe_need[sku] = recipe_need.get(sku, 0) + qty

    items: list[dict[str, Any]] = []
    for sku, per_unit in recipe_need.items():
        mat = inventory[sku]
        avg = _avg_daily_consumption(data, sku)
        projected = avg * boost
        if projected <= 0:
            projected = per_unit * 0.5
        current = float(mat.get("current_stock", 0) or 0)
        days_cover = (current / projected) if projected > 0 else 999
        if days_cover < 3:
            target = projected * 7
            suggested = round(max(0, target - current) + float(mat.get("min_reorder_qty", 0) or 0), 2)
            items.append(
                {
                    "sku": sku,
                    "name": mat.get("name", sku),
                    "unit": mat.get("unit", "kg"),
                    "current_stock": current,
                    "projected_daily": round(projected, 2),
                    "days_cover": round(days_cover, 1),
                    "suggested_order_qty": suggested,
                    "critical_threshold": mat.get("critical_threshold", 0),
                }
            )
    items.sort(key=lambda i: i["days_cover"])
    return items, sorted(affected_names)


def build_recommendations(
    current: dict[str, Any],
    forecast: list[dict[str, Any]],
    data: dict[str, Any],
) -> list[dict[str, Any]]:
    """Hava durumu + işletme verisinden stok/satın alma önerileri üretir."""
    weather = _classify(current, forecast)
    recs: list[dict[str, Any]] = []
    boost = 1.0

    if weather["hot"]:
        boost = 1.4
        items, names = _build_reorder_advice(data, weather, boost)
        detail = f"Soğuk ürün/salata talebi artar: {', '.join(names) or 'eşleşen ürün yok'}"
        recs.append(
            {
                "severity": "warning" if items else "info",
                "type": "sipariş",
                "title": "Sıcak hava — soğuk ürün stoklayın",
                "detail": detail,
                "items": items,
            }
        )
        dairy_items, _ = _build_reorder_advice(
            {"products": [p for p in data.get("products", []) if _matches_product(p, DEMAND_PROFILES["dairy"])],
             "inventory": data.get("inventory", []),
             "pos_sales": data.get("pos_sales", [])},
            weather, 1.0,
        )
        recs.append(
            {
                "severity": "info",
                "type": "uyarı",
                "title": "Süt ürünlerini az alın",
                "detail": "Sıcakta süt/yoğurt/peynir bozulması hızlanır — günlük/daha kısa vadeli satın alma yapın.",
                "items": dairy_items,
            }
        )
        ice_items, _ = _build_reorder_advice(
            {"products": [p for p in data.get("products", []) if _matches_product(p, DEMAND_PROFILES["ice"])],
             "inventory": data.get("inventory", []),
             "pos_sales": data.get("pos_sales", [])},
            weather, boost,
        )
        recs.append(
            {
                "severity": "info" if not ice_items else "warning",
                "type": "sipariş",
                "title": "Buz / soğuk içecek tedariki",
                "detail": "Sıcak günlerde buz ve soğuk içecek tüketimi artar; deponuzu kontrol edin.",
                "items": ice_items,
            }
        )

    if weather["cold"]:
        boost = max(boost, 1.3)
        items, names = _build_reorder_advice(data, weather, boost)
        recs.append(
            {
                "severity": "warning" if items else "info",
                "type": "sipariş",
                "title": "Soğuk hava — sıcak yemek/çorba stoklayın",
                "detail": f"Çorba, sıcak içecek ve ısıtan yemek talebi artar: {', '.join(names) or 'eşleşen ürün yok'}",
                "items": items,
            }
        )

    if weather["rain"]:
        items, names = _build_reorder_advice(data, {"rain": True, "hot": False, "cold": False}, 1.3)
        recs.append(
            {
                "severity": "warning" if items else "info",
                "type": "sipariş",
                "title": "Yağmur — paket/delivery talebi artar",
                "detail": f"Yağışlı günlerde paket servis yükselir: {', '.join(names) or 'paketleme malzemelerinizi kontrol edin'}",
                "items": items,
            }
        )

    if weather["snow"]:
        recs.append(
            {
                "severity": "warning",
                "type": "uyarı",
                "title": "Kar — tedarik gecikebilir",
                "detail": "Kar yağışında tedarik zinciri yavaşlar; kritik malzemeleri erken ve fazla sipariş edin, güvenlik stoğunu artırın.",
                "items": [],
            }
        )

    if weather["storm"]:
        recs.append(
            {
                "severity": "warning",
                "type": "uyarı",
                "title": "Fırtına — müşteri akışı düşebilir",
                "detail": "Şiddetli hava, müşteri akışını azaltır; çabuk bozulan stokta risk oluşur — bugünkü üretimi dengeleyin.",
                "items": [],
            }
        )

    critical = [
        i for i in data.get("inventory", [])
        if float(i.get("current_stock", 0) or 0) < float(i.get("critical_threshold", 0) or 0)
    ]
    if critical:
        recs.append(
            {
                "severity": "critical",
                "type": "uyarı",
                "title": "Kritik stoklar — hemen sipariş",
                "detail": "Hava koşullarından bağımsız olarak bu kalemler eşik altında; talebin artabileceği bugün yeniden sipariş verin.",
                "items": [
                    {
                        "sku": i.get("sku"),
                        "name": i.get("name", i.get("sku")),
                        "unit": i.get("unit", "kg"),
                        "current_stock": float(i.get("current_stock", 0) or 0),
                        "critical_threshold": float(i.get("critical_threshold", 0) or 0),
                        "suggested_order_qty": round(
                            max(float(i.get("min_reorder_qty", 0) or 0),
                                float(i.get("critical_threshold", 0) or 0) - float(i.get("current_stock", 0) or 0)),
                            2,
                        ),
                    }
                    for i in critical
                ],
            }
        )

    if not recs:
        recs.append(
            {
                "severity": "info",
                "type": "bilgi",
                "title": "Hava koşulları dengeli",
                "detail": "Bugün için özel bir stok aksiyonu gerekmiyor; rutin tedarik planınıza devam edin.",
                "items": [],
            }
        )

    return recs


def weather_insight(lat: float, lon: float) -> dict[str, Any]:
    """Ana endpoint için birleşik yanıt üretir; her koşulda zarif düşer."""
    if not OWM_KEY:
        return {
            "status": "no_key",
            "source": "openweathermap",
            "configured": False,
            "error": "OPENWEATHER_API_KEY ortam değişkeni tanımlı değil — hava durumu çekilemedi.",
            "current": None,
            "forecast": [],
            "recommendations": [],
        }

    weather = get_weather(lat, lon)
    if not weather:
        return {
            "status": "error",
            "source": "openweathermap",
            "configured": True,
            "error": "OpenWeatherMap API çağrısı başarısız — ağ/kimlik doğrulama hatası olabilir.",
            "current": None,
            "forecast": [],
            "recommendations": [],
        }

    data = data_store.load_data()
    recommendations = build_recommendations(weather["current"], weather["forecast"], data)

    return {
        "status": "ok",
        "source": "openweathermap",
        "configured": True,
        "error": None,
        **weather,
        "recommendations": recommendations,
    }
