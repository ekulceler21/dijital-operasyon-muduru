"""Google Maps üzerinden çevredeki tedarikçi araştırması.

GOOGLE_MAPS_API_KEY ortam değişkeni tanımlıysa gerçek Places API çağrısı yapar;
tanımlı değilse test edilebilir, deterministik bir simülasyon kullanır.
Google Maps fiyat döndürmediği için tahmini birim fiyat, malzeme kategorisinin
referans piyasa fiyatından (BASE_UNIT_PRICES) türetilir.
"""

import math
import os
from copy import deepcopy
from typing import Any

import requests

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "AIzaSyAWkoUgUTHFVyZTEgdRjPtVxxbAqE9nN8Q")
DEFAULT_LOCATION = (40.9759, 29.0192)  # Kadıköy merkez

# Malzeme kategorisi -> Google Maps arama terimleri
CATEGORY_SEARCH_TERMS: dict[str, list[str]] = {
    "et_tavuk": ["tavukçuluk toptan", "tavuk toptancısı", "kanatlı et toptan"],
    "et_kirmizi": ["kasap toptan", "et toptancısı", "kırmızı et toptan"],
    "sebze": ["manav toptan", "sebze hali", "toptan manav"],
    "meyve": ["meyve hali", "toptan manav"],
    "sut_peynir": ["mandıra toptan", "süt ürünleri toptan", "peynir toptan"],
    "unlu_mamul": ["unlu mamul toptan", "fırın toptan"],
    "icecek": ["içecek toptancısı", "su toptancısı"],
    "paketli_gida": ["toptan gıda", "kuruyemiş toptancısı"],
}

# Kategori bazlı referans birim fiyatlar (₺) — tahmini fiyat üretimi için
BASE_UNIT_PRICES: dict[str, float] = {
    "et_tavuk": 150.0,
    "et_kirmizi": 420.0,
    "sebze": 32.0,
    "meyve": 28.0,
    "sut_peynir": 95.0,
    "unlu_mamul": 65.0,
    "icecek": 38.0,
    "paketli_gida": 55.0,
}

# Simülasyon satıcıları (API anahtarı yokken kullanılır)
MOCK_SUPPLIERS: dict[str, list[dict[str, Any]]] = {
    "et_tavuk": [
        {"name": "As Tavukçuluk", "address": "Caddebostan Mah. Aydınlar Sok. No:12, Kadıköy", "phone": "0216 345 12 40", "rating": 4.6, "lat": 40.9683, "lng": 29.0614},
        {"name": "Beyaz Et Toptan", "address": "Kozyatağı Mah. Barış Cad. No:8, Kadıköy", "phone": "0216 378 56 91", "rating": 4.3, "lat": 40.9751, "lng": 29.0902},
        {"name": "Marmara Kanatlı Et", "address": "Bostancı Mah. Bağdat Cad. No:254, Kadıköy", "phone": "0216 412 78 34", "rating": 4.0, "lat": 40.9660, "lng": 29.0943},
    ],
    "sebze": [
        {"name": "Yeşil Bostan Manav", "address": "Fenerbahçe Mah. Fener Cad. No:3, Kadıköy", "phone": "0216 349 22 85", "rating": 4.5, "lat": 40.9708, "lng": 29.0351},
        {"name": "Hal Toptan Sebze", "address": "Kozyatağı Toptancılar Sitesi No:7, Kadıköy", "phone": "0216 362 90 18", "rating": 4.2, "lat": 40.9765, "lng": 29.0853},
        {"name": "Mehmet Efendi Manav", "address": "Göztepe Mah. Tütüncü Mehmet Efendi Cad. No:21", "phone": "0216 385 47 62", "rating": 4.4, "lat": 40.9738, "lng": 29.0630},
    ],
    "genel": [
        {"name": "Anadolu Gıda Toptan", "address": "Kozyatağı Sanayi Sitesi No:5, Kadıköy", "phone": "0216 356 73 29", "rating": 4.1, "lat": 40.9750, "lng": 29.0870},
        {"name": "Kadıköy Gıda Market", "address": "Moda Cad. No:40, Kadıköy", "phone": "0216 414 88 05", "rating": 4.3, "lat": 40.9808, "lng": 29.0250},
        {"name": "Metro Toptancılar", "address": "Bostancı Toptancılar Çarşısı No:14", "phone": "0216 421 60 44", "rating": 4.5, "lat": 40.9685, "lng": 29.0950},
    ],
}


def is_maps_configured() -> bool:
    return bool(GOOGLE_MAPS_API_KEY)


def get_category_terms(category: str) -> list[str]:
    return CATEGORY_SEARCH_TERMS.get(category, [f"{category} toptan", "toptan gıda"])


def base_unit_price(category: str) -> float:
    return BASE_UNIT_PRICES.get(category, 45.0)


def guess_category(name: str) -> str:
    """Serbest metin malzeme adından kategori tahmini yapar (fiyat tahmini için)."""
    text = (name or "").lower()
    rules: list[tuple[str, list[str]]] = [
        ("et_tavuk", ["tavuk", "kanatlı", "hindi", "piliç"]),
        ("et_kirmizi", ["kıyma", "dana", "kuzu", "biftek", "antrikot", "bonfile", "kavurma", "sucuk", "pastırma", "köfte"]),
        ("meyve", ["elma", "muz", "çilek", "portakal", "limon", "üzüm", "karpuz", "kavun", "armut", "şeftali", "meyve"]),
        ("sebze", ["domates", "soğan", "patates", "biber", "salatalık", "patlıcan", "kabak", "marul", "yeşillik", "maydanoz", "sarımsak", "ıspanak", "mantar", "havuç", "sebze"]),
        ("sut_peynir", ["süt", "peynir", "yoğurt", "kaymak", "krema", "tereyağı", "labne", "kaşar", "ayran"]),
        ("unlu_mamul", ["ekmek", "hamur", "pide", "simit", "baklava", "fırın"]),
        ("icecek", ["içecek", "meşrubat", "kola", "çay", "kahve", "meyve suyu", "limonata"]),
        ("paketli_gida", ["mercimek", "bulgur", "pirinç", "makarna", "zeytinyağı", "yağ", "şeker", "tuz", "baharat", "salça", "konserve", "nohut", "fasulye", "un", "gıda"]),
    ]
    for category, keys in rules:
        if any(k in text for k in keys):
            return category
    return "paketli_gida"


def _haversine(a: tuple[float, float], b: tuple[float, float]) -> float:
    r_earth = 6371.0
    lat1, lon1 = math.radians(a[0]), math.radians(a[1])
    lat2, lon2 = math.radians(b[0]), math.radians(b[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * r_earth * math.asin(math.sqrt(h))


def _places_text_search(query: str, location: tuple[float, float]) -> list[dict[str, Any]]:
    """Places API (New) Text Search ile çevredeki satıcıları arar."""
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_MAPS_API_KEY,
        "X-Goog-FieldMask": (
            "places.displayName.text,places.formattedAddress,places.nationalPhoneNumber,"
            "places.rating,places.location.latitude,places.location.longitude"
        ),
    }
    body = {
        "textQuery": query,
        "locationBias": {
            "circle": {
                "center": {"latitude": location[0], "longitude": location[1]},
                "radius": 5000.0,
            }
        },
        "languageCode": "tr",
    }
    try:
        res = requests.post(url, headers=headers, json=body, timeout=10)
        data = res.json()
    except Exception:
        return None

    if data.get("error"):
        return None

    results = []
    for r in data.get("places", [])[:5]:
        name = (r.get("displayName") or {}).get("text")
        if not name:
            continue
        loc = r.get("location") or {}
        results.append(
            {
                "name": name,
                "address": r.get("formattedAddress", ""),
                "phone": r.get("nationalPhoneNumber", ""),
                "rating": r.get("rating"),
                "lat": loc.get("latitude"),
                "lng": loc.get("longitude"),
            }
        )
    return results


def search_suppliers(
    category: str,
    query: str | None = None,
    location: tuple[float, float] = DEFAULT_LOCATION,
) -> tuple[list[dict[str, Any]], str]:
    """Kategoriye uygun çevredeki satıcıları bulur.

    API anahtarı varsa gerçek Google Maps kullanır; API hata verirse veya
    anahtar yoksa simülasyona düşer. Dönüş: (satıcılar, kaynak).
    """
    if is_maps_configured():
        terms = [query] if query else get_category_terms(category)
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        api_error = False
        for term in terms:
            suppliers = _places_text_search(term, location)
            if suppliers is None:
                api_error = True
                continue
            for s in suppliers:
                if s["name"] not in seen:
                    seen.add(s["name"])
                    out.append(s)
        if not api_error:
            return out, "google_maps"
        print("⚠️ [supplier_research] Google Maps API hatası — simülasyon kullanılıyor.")
        return deepcopy(MOCK_SUPPLIERS.get(category, MOCK_SUPPLIERS["genel"])), "simulation"
    return deepcopy(MOCK_SUPPLIERS.get(category, MOCK_SUPPLIERS["genel"])), "simulation"


def research_material(
    sku: str,
    name: str,
    category: str,
    unit: str = "kg",
    location: tuple[float, float] = DEFAULT_LOCATION,
    query: str | None = None,
) -> list[dict[str, Any]]:
    """Bir malzeme için çevredeki satıcıları araştırır ve fiyat tahminiyle döndürür.

    `query` verilirse Maps araması bu serbest metinle yapılır (kullanıcının
    yazdığı malzeme adı); verilmezse kategori terimleri kullanılır.
    """
    base = base_unit_price(category)
    suppliers, source = search_suppliers(category, query=query, location=location)
    candidates: list[dict[str, Any]] = []
    for i, s in enumerate(suppliers):
        # Referans fiyattan deterministik indirim: ilk satıcı en ucuz
        est = round(base * (1 - 0.05 * (i + 1)), 2)
        distance = round(_haversine(location, (s.get("lat", location[0]), s.get("lng", location[1]))), 1)
        candidates.append(
            {
                "supplier_id": f"sup-{i + 1}",
                "name": s["name"],
                "sku": sku,
                "material_name": name,
                "category": category,
                "address": s.get("address", ""),
                "phone": s.get("phone", ""),
                "rating": s.get("rating"),
                "lat": s.get("lat"),
                "lng": s.get("lng"),
                "unit_price_try": est,
                "unit": unit,
                "distance_km": distance,
                "source": source,
            }
        )
    return candidates
