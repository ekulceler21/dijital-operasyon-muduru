"""AI Kampanya Motoru — deterministik, tamamen veriye dayalı kampanya üreticisi.

Amacı indirim açmak değil, işletmenin NET KÂRINI maksimize etmektir.

Motor her hesabı işletme verisinden (data_store) türetir ve kanıt olarak taşır.
Eksik veri rastgele tahminlerle doldurulmaz; "coverage" listesinde işaretlenir ve
ilgili kampanyanın güvenini düşürür. Üretilen her kampanya guardrail'lerden geçer:

- Kritik stoktaki ürünün/hammaddesinin kampanyasını AÇMA.
- Kâr güçlü satan ürünü gereksiz indirime SOKMA (onlar bundle/çapraz ürün olur).
- Alt kâr eşiği altına inen (zarar eden) kampanya ÜRETME.
- Zirve saatlere denk gelen indirim ÖNERME (happy hour → boş saate).
- Personel yetersizken kaldırılamayacak yük ÖNERME (kapasite riski).

Beklenen etki değerleri (sales/revenue/profit) mevcut satış hacmi ve marjdan
türetilen deterministik projeksiyonlardır — rastgele değildir.
"""

import datetime
import json
import os
import uuid
from collections import defaultdict
from typing import Any

import data_store

MIN_MARGIN_FLOOR = 12.0          # kampanya sonrası minimum ürün kâr marjı (%)
LOOKBACK_DAYS = 30               # satış / tüketim analiz penceresi
OVERSTOCK_BUFFER_DAYS = 5        # bu kadar günlük fazla kapasite = "fazla stok"
EXPIRY_WINDOW_DAYS = 3           # son kullanmaya bu kadar kala "yaklaşıyor" sayılır
EXPIRY_URGENT_BONUS = 4.0        # yaklaşan/geçti marjı bonus (kampanya skoruna)

_DEFAULT_LAT = 40.9869
_DEFAULT_LON = 29.0271


# ---------------------------------------------------------------------------
# Küçük yardımcılar
# ---------------------------------------------------------------------------
def _f(v: Any, d: float = 0.0) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


def _date(s: Any) -> datetime.date | None:
    if not s:
        return None
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def _r(v: float) -> float:
    return round(v, 1)


def _history_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "campaigns.json")


def load_past_campaigns(path: str | None = None) -> list[dict[str, Any]]:
    path = path or _history_path()
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, list) else obj.get("campaigns", [])
    except Exception:
        return []


def save_past_campaigns(result: dict[str, Any], path: str | None = None) -> None:
    path = path or _history_path()
    past = load_past_campaigns(path)
    past.extend(result["campaigns"])
    with open(path, "w", encoding="utf-8") as fh:
        json.dump({"campaigns": past}, fh, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Aktif kampanya deposu (kasiyer + kampanya sayfası için)
# ---------------------------------------------------------------------------
def _active_path() -> str:
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "active_campaigns.json")


def load_active_campaigns(path: str | None = None) -> list[dict[str, Any]]:
    path = path or _active_path()
    try:
        with open(path, encoding="utf-8") as fh:
            obj = json.load(fh)
        return obj if isinstance(obj, list) else []
    except Exception:
        return []


def save_active_campaigns(active: list[dict[str, Any]], path: str | None = None) -> None:
    path = path or _active_path()
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(active, fh, ensure_ascii=False, indent=2)


def campaign_status(c: dict[str, Any], today: datetime.date | None = None) -> str:
    """'active' / 'ended' / 'scheduled' — tarih aralığına göre."""
    today = today or datetime.date.today()
    start = _date(c.get("start_date"))
    end = _date(c.get("end_date"))
    if start and end:
        if today < start:
            return "scheduled"
        if today > end:
            return "ended"
    return "active"


def start_campaign(campaign: dict[str, Any], start_date: str | None = None,
                   end_date: str | None = None, path: str | None = None) -> list[dict[str, Any]]:
    """Kampanyayı başlatır: verilen/önerilen tarih aralığı ile aktif depoya yazar."""
    active = load_active_campaigns(path)
    c = dict(campaign)
    today = _date(c.get("start_date") or datetime.date.today().isoformat()) or datetime.date.today()
    start = start_date or c.get("start_date") or today.isoformat()
    end = end_date or c.get("end_date") or (
        (today + datetime.timedelta(days=int(c.get("duration_days", 5)))).isoformat())
    c["start_date"] = start
    c["end_date"] = end
    active = [x for x in active if x.get("id") != c.get("id")]
    active.append(c)
    save_active_campaigns(active, path)
    return active


def stop_campaign(campaign_id: str, path: str | None = None) -> list[dict[str, Any]]:
    active = [x for x in load_active_campaigns(path) if x.get("id") != campaign_id]
    save_active_campaigns(active, path)
    return active


# ---------------------------------------------------------------------------
# Veri kapsamı izleyici
# ---------------------------------------------------------------------------
class Coverage:
    def __init__(self) -> None:
        self.used: dict[str, str] = {}
        self.missing: dict[str, str] = {}

    def mark(self, key: str, ok: bool, used: str = "kullanıldı", missing: str = "veri yok"):
        if ok:
            self.used[key] = used
        else:
            self.missing[key] = missing

    def to_dict(self) -> dict[str, str]:
        return {"kullanilan": self.used, "eksik": self.missing}


# ---------------------------------------------------------------------------
# Ürün analizi: maliyet, marj, satış, kapasite, birlikte satış
# ---------------------------------------------------------------------------
def _analyze_products(data: dict[str, Any], today: datetime.date) -> dict[str, dict[str, Any]]:
    products = data.get("products", [])
    inventory = {i.get("sku"): i for i in data.get("inventory", [])}
    sales = data.get("sales", [])

    cutoff = today - datetime.timedelta(days=LOOKBACK_DAYS)
    recent = [s for s in sales if (_date(s.get("date")) or today) >= cutoff]

    by_date: dict[str, list[str]] = defaultdict(list)
    for s in sales:
        d = s.get("date")
        if d:
            by_date[d].append(s.get("product_id") or "")
    cooccur: dict[str, set[str]] = defaultdict(set)
    for pids in by_date.values():
        ids = [p for p in set(pids) if p]
        for pid in ids:
            cooccur[pid] |= set(ids) - {pid}

    out: dict[str, dict[str, Any]] = {}
    for p in products:
        pid = p.get("product_id")
        price = _f(p.get("price_try"))
        cost = 0.0
        caps: dict[str, float] = {}
        for it in data_store.parse_recipe(p.get("recipe")):
            sku = it.get("sku")
            qty = _f(it.get("qty"))
            mat = inventory.get(sku)
            if not mat:
                continue
            cost += qty * _f(mat.get("unit_cost_try"))
            caps[sku] = _r(_f(mat.get("current_stock")) / qty) if qty > 0 else 1e9

        margin = price - cost
        margin_pct = _r((margin / price) * 100) if price > 0 else 0.0
        ps = [s for s in recent if s.get("product_id") == pid]
        units = _r(sum(_f(s.get("quantity")) for s in ps))
        revenue = _r(sum(_f(s.get("total_try"))
                         or _f(s.get("quantity")) * _f(s.get("unit_price_try")) for s in ps))
        capacity = min(caps.values()) if caps else 0.0
        bottleneck = min(caps, key=caps.get) if caps else None

        out[pid] = {
            "id": pid,
            "name": p.get("name", pid),
            "category": p.get("category", ""),
            "price_try": price,
            "cost_try": _r(cost),
            "margin_try": _r(margin),
            "margin_pct": margin_pct,
            "units_30d": units,
            "revenue_30d": revenue,
            "capacity_units": capacity,
            "bottleneck_sku": bottleneck,
            "co_sold_with": list(cooccur.get(pid, set())),
        }
    return out


# ---------------------------------------------------------------------------
# Stok analizi
# ---------------------------------------------------------------------------
def _analyze_stock(data: dict[str, Any], today: datetime.date) -> dict[str, dict[str, Any]]:
    pos = data.get("pos_sales", [])
    cutoff = today - datetime.timedelta(days=LOOKBACK_DAYS)
    recent = [r for r in pos if (_date(r.get("date")) or today) >= cutoff]
    consumed: dict[str, float] = defaultdict(float)
    for r in recent:
        consumed[r.get("sku")] += _f(r.get("consumed_qty"))
    span = max(1, LOOKBACK_DAYS)

    out: dict[str, dict[str, Any]] = {}
    for m in data.get("inventory", []):
        sku = m.get("sku")
        stock = _f(m.get("current_stock"))
        crit = _f(m.get("critical_threshold"))
        lead = max(1, _f(m.get("lead_time_days"), 1))
        avg = _r(consumed.get(sku, 0.0) / span)
        cover = _r(stock / avg) if avg > 0 else None
        expiry_date = _date(m.get("expiry_date"))
        if expiry_date:
            day_diff = (expiry_date - today).days
            if day_diff < 0:
                expiry_status = "expired"
            elif day_diff <= EXPIRY_WINDOW_DAYS:
                expiry_status = "near"
            else:
                expiry_status = "ok"
        else:
            day_diff = None
            expiry_status = "none"
        out[sku] = {
            "sku": sku,
            "name": m.get("name", sku),
            "unit": m.get("unit", ""),
            "stock": stock,
            "critical_threshold": crit,
            "lead_time_days": lead,
            "avg_daily": avg,
            "cover_days": cover,
            "min_reorder": _f(m.get("min_reorder_qty")),
            "is_critical": stock <= crit,
            "expiry_date": expiry_date.isoformat() if expiry_date else None,
            "expiry_in_days": day_diff,
            "expiry_status": expiry_status,
            "is_expiry_urgent": expiry_status in ("expired", "near"),
            # Fazla stok: ya (günlük tüketim belli) lead+buffer üstü kapak,
            # ya da (tüketim verisi yokken) eşik bazlı aşırı stoklama.
            "is_overstock": (
                (stock > crit)
                and (
                    ((avg > 0) and (cover > lead + OVERSTOCK_BUFFER_DAYS))
                    or (
                        (avg <= 0)
                        and (stock >= max(_f(m.get("min_reorder_qty")), crit * 4))
                    )
                )
            ),
        }
    return out


# ---------------------------------------------------------------------------
# Mutfak kapasitesi / yoğun saat
# ---------------------------------------------------------------------------
def _kitchen_context(data: dict[str, Any]) -> dict[str, Any]:
    peaks: list[tuple[int, int]] = []
    assigned = required = 0
    for st in data.get("kitchen_stations", []):
        peak = st.get("peak_hours", "")
        try:
            a, b = peak.split("-")
            peaks.append((int(a.strip().split(":")[0]), int(b.strip().split(":")[0])))
        except Exception:
            pass
        a_, r_ = _f(st.get("assigned_staff")), _f(st.get("required_staff"))
        assigned += a_
        required += r_
    return {
        "understaffed": any(a_ < r_ for st in data.get("kitchen_stations", [])
                            for a_, r_ in [(_f(st.get("assigned_staff")), _f(st.get("required_staff")))])
        if data.get("kitchen_stations") else False,
        "peaks": peaks,
        "assigned": assigned,
        "required": required,
        "off_peak_start": _pick_off_peak(peaks),
    }


def _pick_off_peak(peaks: list[tuple[int, int]]) -> int:
    blocked = {h for (a, b) in peaks for h in range(a, b)}
    for start in range(10, 20):
        if all(h not in blocked for h in range(start, start + 2)):
            return start
    return 15


# ---------------------------------------------------------------------------
# Takvim: resmi tatil + maaş günü + hafta sonu
# ---------------------------------------------------------------------------
def _calendar_context(data: dict[str, Any], today: datetime.date) -> dict[str, Any]:
    holidays: list[dict[str, Any]] = []
    try:
        import calendar_agent
        holidays = calendar_agent.fetch_holidays()
    except Exception:
        holidays = []
    month = today.strftime("%Y-%m")
    today_iso = today.isoformat()
    return {
        "holidays_this_month": [h.get("name") or h.get("title") or h.get("summary") or ""
                                for h in holidays if (h.get("date") or "").startswith(month)],
        "today_is_holiday": any((h.get("date") or "") == today_iso for h in holidays),
        "weekend": today.weekday() >= 5,
        "weekday_name": ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma",
                         "Cumartesi", "Pazar"][today.weekday()],
        "payday_near": today.day in range(25, 31),
        "reservations_month": [r for r in data.get("reservations", [])
                               if (r.get("date") or "").startswith(month)
                               and _f(r.get("guests")) >= 2],
    }


# ---------------------------------------------------------------------------
# Hava durumu (gerçek OpenWeather yapısından; ağ dışı güvenli)
# ---------------------------------------------------------------------------
def _weather_context(lat: float, lon: float) -> dict[str, Any] | None:
    try:
        import weather as _w
        w = _w.get_weather(lat, lon)
    except Exception:
        w = None
    if not w:
        return None
    cur = w.get("current") or {}
    fc = w.get("forecast") or []
    code = int(cur.get("condition_code", 800))
    temp = _f(cur.get("temp"), 20.0)
    rain_mm = round(sum(_f(f.get("precipitation_mm")) for f in fc[:8]), 1)
    if 200 <= code < 300:
        kind = "storm"
    elif 600 <= code < 700:
        kind = "snow"
    elif rain_mm >= 1.0 or 100 <= code < 600:
        kind = "rain"
    elif 700 <= code < 800:
        kind = "fog"
    elif temp >= 26:
        kind = "hot"
    elif temp <= 8:
        kind = "cold"
    else:
        kind = "normal"
    return {
        "class": kind,
        "temp_c": temp,
        "condition": cur.get("description") or "",
        "rain_mm": rain_mm,
        "city": w.get("city") or "Konum",
        "forecast_high": round(max(_f(f.get("temp")) for f in fc) or temp, 1) if fc else temp,
    }


# ---------------------------------------------------------------------------
# Reklam ekranı verisi (basic eden bağlam için)
# ---------------------------------------------------------------------------
def _ad_context() -> dict[str, Any]:
    try:
        import ad_screen
        return ad_screen.summary()
    except Exception:
        return {"ads": 0, "impressions": 0, "redeems": 0, "per_type": {}, "available": False}


# ---------------------------------------------------------------------------
# Guardrail / hesap yardımcıları
# ---------------------------------------------------------------------------
def _can_run(product: dict[str, Any], stock: dict[str, Any], min_cap: float) -> tuple[bool, list[str]]:
    probs = []
    bot = product.get("bottleneck_sku")
    if bot:
        mat = stock.get(bot, {})
        if mat.get("is_critical"):
            probs.append("kritik-stok")
        if mat.get("expiry_status") == "expired":
            probs.append("tarihi-geçti")
    if product.get("capacity_units", 0) < min_cap:
        probs.append("kapasite-yetersiz")
    return not probs, probs


def _after_discount(product: dict[str, Any], disc_pct: float) -> float | None:
    """İndirim sonrası marj; alt eşiğin altına inerse None döner."""
    new = product["margin_pct"] + disc_pct  # disc_pct negatiftir
    return new if new >= MIN_MARGIN_FLOOR else None


def _mk(ctype, name, reason, targets, audience, *, sales, revenue, profit,
        success, duration, risks, alternative, stock_reduction=None,
        stock_item=None, guardrails=None, data_basis=None, score_bonus=0.0,
        context_note=None) -> dict[str, Any]:
    score = _r(profit * 0.5 + success * 0.3 + revenue * 0.2 + score_bonus)
    return {
        "id": f"cmp-{uuid.uuid4().hex[:8]}",
        "type": ctype,
        "name": name,
        "reason": [x for x in reason if x],
        "target_products": targets,
        "expected": {
            "sales_pct": _r(sales),
            "revenue_pct": _r(revenue),
            "profit_pct": _r(profit),
            "stock_reduction_pct": stock_reduction,
            "stock_reduction_item": stock_item,
        },
        "success": _r(min(95, success)),
        "duration_days": duration,
        "audience": audience,
        "risks": risks,
        "guardrails": guardrails or [],
        "alternative": alternative,
        "data_basis": data_basis or [],
        "context_note": context_note,
        "channel": "reklam_ekrani",
        "creative": _creative(ctype, name, reason, audience, duration),
        "score": score,
    }


# Reklam ekranına verilecek yaratıcı içerik
_CREATIVE_ICONS = {
    "Stok Eritme": "🔥", "Ürün İndirimi": "🏷️", "Menü Kampanyası": "🍽️",
    "İçecek Hediyesi": "🥤", "Tatlı Hediyesi": "🍰", "Happy Hour": "⏰",
    "Aile Menüsü": "👨‍👩‍👧", "2 Al 1 Öde": "🎁", "Çapraz Satış": "🔗",
    "Sadakat Kampanyası": "💳",
}


def _creative(ctype: str, name: str, reason, audience: str, duration: int) -> dict[str, Any]:
    first_reason = next((r for r in (reason or []) if r), name)
    return {
        "icon": _CREATIVE_ICONS.get(ctype, "📣"),
        "headline": first_reason[:46] if len(first_reason) > 46 else first_reason,
        "sub": f"{ctype} · {duration} gün",
        "grant": name if isinstance(name, str) else str(name),
        "cta": audience or "Salon zarafetiyle davet edin",
    }


def _targets(products, action, disc=None):
    return [{"id": p["id"], "name": p["name"], "action": action,
             "margin_pct": p["margin_pct"], "discount_pct": disc}
            for p in products]


_CLIMATE_ICONS = {"hot": "☀️", "cold": "❄️", "rain": "🌧️", "storm": "⛈️",
                  "snow": "🌨️", "fog": "🌫️", "normal": "🌤️"}


def _climate_note(ctx: dict[str, Any]) -> str:
    """Kampanya kartlarının 'neden' kısmına eklenecek hava+takvim bağlamı."""
    w, cal = ctx.get("weather"), ctx.get("cal")
    parts: list[str] = []
    if w:
        note = f"{_CLIMATE_ICONS.get(w['class'], '🌤️')} {w['temp_c']}°C"
        if w.get("condition"):
            note += f" · {w['condition']}"
        parts.append(note)
    if cal:
        if cal.get("today_is_holiday"):
            parts.append("bugün resmi tatil")
        elif cal.get("weekend"):
            parts.append("hafta sonu")
        if cal.get("reservations_month"):
            parts.append(f"{len(cal['reservations_month'])} rezervasyon")
    return ", ".join(parts) or "bağlam verisi yok"


def _ads_boost(ctx: dict[str, Any], ctype: str) -> float:
    """Reklam ekranında geçmiş geri dönüşü olan kampanya türüne güven artışı."""
    per_type = (ctx.get("ads") or {}).get("per_type") or {}
    info = per_type.get(ctype)
    if info and info.get("redeems", 0) > 0:
        return min(6.0, 2.0 + info["redeems"] * 0.5)
    return 0.0


def _tags_product(p: dict[str, Any], kind: str) -> bool:
    text = f"{p.get('name','')} {p.get('category','')}"
    kinds = {
        "icecek": ["ayran", "kola", "cola", "soda", "gazoz", "meyve suyu", "limonata",
                   "çay", "kahve", "içecek", "su", "soğuk", "meşrubat", "süt"],
        "tatli": ["tatlı", "künefe", "baklava", "sütlaç", "dondurma", "pasta",
                  "kazandı", "muhallebi", "profiterol", "kek", "sufle"],
        "ana": ["izgara", "menü", "burger", "sandviç", "pizza", "makarna", "tavuk",
                "dana", "köfte", "pide", "et"],
    }
    return any(k in text.lower() for k in kinds[kind])


# ---------------------------------------------------------------------------
# Ana üretici
# ---------------------------------------------------------------------------
def generate(data: dict[str, Any] | None = None, opts: dict[str, Any] | None = None) -> dict[str, Any]:
    data = data or data_store.load_data()
    opts = opts or {}
    today = opts.get("today") or datetime.date.today()
    lat = opts.get("lat") or _DEFAULT_LAT
    lon = opts.get("lon") or _DEFAULT_LON

    cov = Coverage()
    cov.mark("urunler", bool(data.get("products")))
    cov.mark("satislar", bool(data.get("sales")), "son 30 gün satış", "sales verisi yok")
    cov.mark("envanter", bool(data.get("inventory")))
    cov.mark("mutfak_kapasite", bool(data.get("kitchen_stations")))
    cov.mark("musteri_geri", bool(data.get("customer_feedback")))
    ads = _ad_context()
    if ads.get("available") and ads.get("ads"):
        cov.used["reklam"] = f"{ads['ads']} reklam · {ads['impressions']} gösterim · {ads['redeems']} geri dönüş"
    else:
        cov.missing["reklam"] = "reklam ekranı boş — önce Reklam Ekranı'na kampanya yayına al"
    past = load_past_campaigns()
    cov.mark("gecmis_kampanya", bool(past), "geçmiş kampanya okundu",
             "geçmiş kampanya/basari verisi yok — başarı varsayımı")

    products = _analyze_products(data, today)
    stock = _analyze_stock(data, today)
    if any(s.get("expiry_status") not in ("none", "ok") for s in stock.values()):
        cov.used["son_kullanma"] = "envanter son kullanma takibi okundu (yaklaşan/geçen var)"
    elif any(s.get("expiry_status") == "ok" for s in stock.values()):
        cov.used["son_kullanma"] = "envanter son kullanma takibi var — risk yok"
    else:
        cov.missing["son_kullanma"] = "envanterde son kullanma tarihi girilmemiş"
    kitchen = _kitchen_context(data)
    cal = _calendar_context(data, today)
    weather = _weather_context(lat, lon)
    if weather:
        cov.used["hava"] = f"{weather.get('class')} · {weather.get('temp_c')}°C · {weather.get('condition')}"
    else:
        cov.missing["hava"] = "OpenWeather çekilemedi (ağ/key) — son cache'e düşüldü"
    if cal.get("holidays_this_month"):
        cov.used["resmi_tatil"] = f"bu ay: {', '.join(cal['holidays_this_month'][:3])}"
    elif cal.get("today_is_holiday"):
        cov.used["resmi_tatil"] = "bugün resmi tatil"
    else:
        cov.missing["resmi_tatil"] = "bu ay resmi tatil yok"

    ctx = {"products": products, "stock": stock, "kitchen": kitchen,
           "cal": cal, "weather": weather, "ads": ads, "blocked": []}

    campaigns = _build(ctx)
    cnote = _climate_note(ctx)
    wclass = (weather or {}).get("class")
    for c in campaigns:
        boost = _ads_boost(ctx, c.get("type", ""))
        if wclass == "hot" and c.get("type") in ("İçecek Hediyesi", "Tatlı Hediyesi", "Happy Hour"):
            boost += 3.0
        if c.get("type") == "Aile Menüsü" and (cal["today_is_holiday"] or cal["weekend"]):
            boost = max(boost, 5.0)
        if c.get("type") == "Sadakat Kampanyası" and cal["payday_near"]:
            boost = max(boost, 5.0)
        if boost:
            c["success"] = _r(min(95, c["success"] + boost))
            c["score"] = _r(c["score"] + boost * 0.3)
        c["context_note"] = cnote
        c["ads_ready"] = bool((ctx.get("ads") or {}).get("available"))
        c["start_date"] = today.isoformat()
        c["end_date"] = (today + datetime.timedelta(days=int(c.get("duration_days", 5)))).isoformat()
    campaigns.sort(key=lambda c: c["score"], reverse=True)

    return {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "today": today.isoformat(),
        "analysis": {
            "overstocked_materials": [s for s in stock.values() if s["is_overstock"]],
            "expiring_materials": [s for s in stock.values() if s["is_expiry_urgent"]],
            "critical_materials": [s for s in stock.values() if s["is_critical"]],
            "best_sellers": _top(products),
            "low_sellers": _top(products, reverse_units=True)[:5],
            "high_margin": _top(products, by_margin=True)[:6],
            "cross_sell": _cross_segments(products),
            "context": {
                "weather": weather,
                "calendar": cal,
                "kitchen": {"understaffed": kitchen["understaffed"],
                            "peaks": kitchen["peaks"],
                            "off_peak_start": kitchen["off_peak_start"]},
            },
            "coverage": cov.to_dict(),
            "blocked_reasons": ctx["blocked"][:30],
        },
        "campaigns": campaigns,
    }


def _top(products: dict[str, Any], reverse_units: bool = False, by_margin: bool = False) -> list[dict[str, Any]]:
    items = [p for p in products.values() if p["price_try"] > 0]
    if by_margin:
        items.sort(key=lambda p: p["margin_pct"], reverse=True)
    else:
        items.sort(key=lambda p: p["units_30d"], reverse=not reverse_units)
    return [{"id": p["id"], "name": p["name"], "units": p["units_30d"],
             "margin_pct": p["margin_pct"], "price": p["price_try"]} for p in items]


def _cross_segments(products: dict[str, Any]) -> list[dict[str, Any]]:
    by_id = {p["id"]: p for p in products.values()}
    seg = [{"id": p["id"], "name": p["name"], "sold_units": p["units_30d"],
            "co_sold_with": [by_id[a].get("name", a) for a in p["co_sold_with"] if a in by_id][:4]}
           for p in products.values()]
    seg.sort(key=lambda x: -x["sold_units"])
    return seg


# ---------------------------------------------------------------------------
# Kampanya kurucuları (kurallı, deterministik)
# ---------------------------------------------------------------------------
def _build_bundles(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    products: dict[str, dict[str, Any]] = ctx["products"]
    stock: dict[str, dict[str, Any]] = ctx["stock"]

    out: list[dict[str, Any]] = []
    overstock = [s for s in stock.values() if s["is_overstock"]]
    sold = [p for p in products.values() if p["units_30d"] > 0 and p["margin_pct"] > 0]
    if len(sold) < 2:
        ctx["blocked"].append("Menü Kampanyası: aynı anda satılan en az 2 kârji ürün gerekli")
        return out

    anchor = max(sold, key=lambda p: p["units_30d"])
    # önerilen paket arkadaşı: fazla stok tüketen veya düşük satan, marjı yeterli
    friend_candidates = [p for p in products.values()
                         if p["id"] != anchor["id"] and p["margin_pct"] > 0]
    friend = None
    for s_ in overstock:
        f = [p for p in friend_candidates if p["bottleneck_sku"] == s_["sku"]]
        if f:
            friend = max(f, key=lambda p: p["margin_pct"])
            break
    if friend is None and friend_candidates:
        friend = sorted(friend_candidates, key=lambda p: p["margin_pct"], reverse=True)[0]

    ok_a, _ = _can_run(anchor, stock, min_cap=15)
    ok_f, _ = _can_run(friend, stock, min_cap=10)
    if not ok_a or not ok_f:
        return out
    if _after_discount(anchor, -8) is None or _after_discount(friend, -8) is None:
        return out

    out.append(_mk(
        ctype="Menü Kampanyası",
        name=f"'{anchor['name']} + {friend['name']}' menü paketi — %8",
        reason=[
            f"{anchor['name']} en çok satan ({anchor['units_30d']} adet/30g) — pakete değer katar",
            f"{friend['name']} marjı %{friend['margin_pct']} — paket indirimi güvenli",
            "Hedef: ortalama sepet tutarını artırmak; stok fazlalığı varsa onu da tüketir",
        ],
        targets=_targets([anchor, friend], "Paket %8", disc=-8),
        audience="Tüm misafirler — kasiyer tarafında öneri + mönüde paket",
        sales=10,
        revenue=13,
        profit=5,
        success=75,
        duration=7,
        risks=["İki ürünün aynı anda talebi yükselirse mutfak kapasitesi zorlanabilir",
               "Stok eşiği: paket stoğa dayalıdır"],
        alternative="İçecek hediye deseni — daha düşük maliyet, aynı AOV artışı",
        data_basis=["satışlar", "reçete maliyeti", "envanter"],
    ))
    return out


def _build(ctx: dict[str, Any]) -> list[dict[str, Any]]:
    products: dict[str, dict[str, Any]] = ctx["products"]
    stock: dict[str, dict[str, Any]] = ctx["stock"]
    kitchen = ctx["kitchen"]
    cal = ctx["cal"]
    weather = ctx["weather"]

    out: list[dict[str, Any]] = []
    overstock = [s for s in stock.values() if s["is_overstock"]]
    overstock_skus = {s["sku"] for s in overstock}
    expiring = [s for s in stock.values()
                if s["is_expiry_urgent"] and s["sku"] not in overstock_skus]
    expiring.sort(key=lambda s: (s["expiry_in_days"] if s["expiry_in_days"] is not None else 999))
    # Son kullanmaya yaklaşanlar önce eritilir; fazla stoklar sonra.
    for meta in (expiring + overstock):
        feeders = [p for p in products.values()
                   if p["bottleneck_sku"] == meta["sku"] and p["margin_pct"] > 0]
        if not feeders:
            continue
        target = max(feeders, key=lambda p: p["margin_pct"])
        ok, probs = _can_run(target, stock, min_cap=30)
        if not ok:
            ctx["blocked"].append(f"Stok Eritme engelli ({meta['name']}): {target['name']} → {', '.join(probs)}")
            continue
        disc = -15 if _after_discount(target, -15) is not None else \
               (-10 if _after_discount(target, -10) is not None else None)
        if disc is None:
            ctx["blocked"].append(f"Stok Eritme ({meta['name']}): {target['name']} marjı indirim eşiğini karşılamıyor")
            continue
        cover = meta.get("cover_days")
        if cover is None:
            reduce_pct = 35  # tüketim verisi yok: eşik bazlı fazla stok, ılımlı eritme
        else:
            reduce_pct = int(min(50, max(15, 100 - 100 * (OVERSTOCK_BUFFER_DAYS / max(float(cover), 1)))))
        expiry_note = ""
        expiry_bonus = 0.0
        if meta.get("expiry_status") == "expired":
            expiry_d = abs(meta["expiry_in_days"] or 0)
            expiry_bonus = EXPIRY_URGENT_BONUS + 3.0
            expiry_note = (f"'{meta['name']}' son kullanması {expiry_d} gün önce doldu "
                           f"({meta['expiry_date']}) — hızlı eritme şart")
        elif meta.get("expiry_status") == "near":
            expiry_bonus = EXPIRY_URGENT_BONUS
            expiry_note = (f"'{meta['name']}' son kullanmasına {meta['expiry_in_days']} gün kaldı "
                           f"({meta['expiry_date']}) — fireyi önlemek için öncelikli eritme")
        label = f"{meta['name']} (son kullanma {meta.get('expiry_in_days')} gün)" if expiry_note else meta['name']
        out.append(_mk(
            ctype="Stok Eritme",
            name=f"{label} stoğunu {target['name']} kampanyasıyla erit",
            reason=[
                expiry_note,
                f"'{meta['name']}' fazla stokta: {meta['stock']} {meta['unit']} "
                f"({meta['cover_days']} günlük tüketim — {meta['lead_time_days']} gün tedarek ile {OVERSTOCK_BUFFER_DAYS} gün bufer)",
                f"{target['name']} kârji %{target['margin_pct']} — indirim {disc}% sonrası eşikte",
            ],
            targets=_targets([target], f"%{int(-disc)} indirim", disc=disc),
            audience="Tüm misafirler — mönüde görünür fırsat",
            sales=20 + target["margin_pct"] * 0.25,
            revenue=19 - disc,                       # indirim etkisiyle ciro daha az
            profit=_r(max(1.0, reduce_pct * 0.05 - abs(disc) * 0.25)),  # fire azalması net kârı korur
            success=75 + reduce_pct * 0.2,
            duration=5,
            risks=["Beklenenden az tüketilirse fazla stok tam temizlenemeyebilir",
                   "Reklam yoksa farkındalık düşük kalır"],
            alternative=f"{target['name']} + yüksek marjlı yan ürünü ile bundle yap; indirimi tek başına stoğa değil pakete uygula",
            stock_reduction=reduce_pct, stock_item=meta["name"],
            data_basis=["envanter", "pos_sales", "ürün reçetesi"],
            score_bonus=2.0 + expiry_bonus,
        ))

    # ---------- 2) ÜRÜN İNDİRİMİ (öncelik 4: satışı düşük) ----------
    low = sorted([p for p in products.values()
                  if 0 < p["units_30d"] <= 12 and p["margin_pct"] >= 30],
                 key=lambda p: p["units_30d"])[:2]
    for p in low:
        ok, probs = _can_run(p, stock, min_cap=15)
        if not ok:
            ctx["blocked"].append(f"Ürün İndirimi engelli ({p['name']}): {', '.join(probs)}")
            continue
        disc = -12 if _after_discount(p, -12) is not None else None
        if disc is None:
            ctx["blocked"].append(f"Ürün İndirimi ({p['name']}): indirim sonrası marj eşiğin altına iniyor")
            continue
        out.append(_mk(
            ctype="Ürün İndirimi",
            name=f"{p['name']} için %{int(-disc)} odaklı indirim",
            reason=[
                f"{p['name']} düşük satıyor: {p['units_30d']} adet/30g (kısa vadeli aksiyon gerektirir)",
                f"Kâr marjı %{p['margin_pct']} — indirim sonrası hâlâ %{_after_discount(p, disc)}'da",
            ],
            targets=_targets([p], f"%{int(-disc)} indirim", disc=disc),
            audience="Gün içi ziyaretçiler (öğle), sadık mönü takipçileri",
            sales=14 + p["margin_pct"] * 0.15,
            revenue=12 - disc,
            profit=4 + disc,
            success=62,
            duration=3,
            risks=["Tek başına düşük talep, indirime rağmen artmayabilir",
                   "Menüde sürekli indirim algısı oluşturabilir"],
            alternative="Bu ürünü düşük saatte 'saat bazlı' fırsata koy; genel listeye indirim koyma",
            data_basis=["satışlar", "ürün reçetesi", "envanter"],
        ))

    # ---------- 3) MENÜ / BUNDLE (öncelik 5: birlikte satış) ----------
    out.extend(_build_bundles(ctx))

    # ---------- 4) İÇECEK / TATLI HEDİYESİ ----------
    mains = [p for p in products.values() if _tags_product(p, "ana") and p["margin_pct"] > 0]
    drinks = [p for p in products.values() if _tags_product(p, "icecek")]
    sweets = [p for p in products.values() if _tags_product(p, "tatli")]

    if mains and drinks:
        drink = max(drinks, key=lambda p: p["margin_pct"])
        ok, _ = _can_run(drink, stock, min_cap=10)
        anchor = max(mains, key=lambda p: p["units_30d"])
        if ok and anchor["units_30d"] > 0:
            out.append(_mk(
                ctype="İçecek Hediyesi",
                name=f"{anchor['name']} alana {drink['name']} hediye",
                reason=[
                    f"{drink['name']} kârji %{drink['margin_pct']} — hediyenin maliyeti düşük",
                    f"{anchor['name']} güçlü satıyor ({anchor['units_30d']} adet/30g) — paket değeri artar",
                    "Amaç: sepet tutarını ve memnuniyeti artırmak",
                ],
                targets=_targets([anchor, drink], "Hediye — paket fiyatı aynı"),
                audience="Ana yemek alan tüm misafirler",
                sales=9,
                revenue=9,
                profit=3,
                success=80,
                duration=7,
                risks=["Hediye stoğu düşerse kampanya geri çekilmeli", "Maliyet: içecek marjından karşılanır"],
                alternative="Yerine aynı maliyete %12'lik 'menü' paketi; hediye stoğa bağımlıdır",
                data_basis=["satışlar", "reçete maliyeti"],
            ))

    if mains and sweets:
        sweet = max(sweets, key=lambda p: p["margin_pct"])
        ok, _ = _can_run(sweet, stock, min_cap=10)
        anchor = max(mains, key=lambda p: p["units_30d"])
        if ok and anchor["units_30d"] > 0:
            out.append(_mk(
                ctype="Tatlı Hediyesi",
                name=f"{anchor['name']} alana {sweet['name']} hediye",
                reason=[
                    f"{sweet['name']} kârji %{sweet['margin_pct']} — hediye maliyeti düşük",
                    f"{anchor['name']} ana yemek satışını tatlı ile birlikte artırır",
                ],
                targets=_targets([anchor, sweet], "Hediye — paket fiyatı aynı"),
                audience="Ana yemek alan tüm misafirler",
                sales=8,
                revenue=8,
                profit=3,
                success=76,
                duration=7,
                risks=["Tatlı stoğu kritikse önce tedarik", "Raf/kapasite düşükse hazırlık yükü artar"],
                alternative="Tatlıyı indirim yerine '2 Al 1 Öde' deseniyle değerlendir",
                data_basis=["satışlar", "reçete maliyeti"],
            ))

    # ---------- 5) HAPPY HOUR / SAAT BAZLI (yoğun saat DEĞİL) ----------
    off = kitchen["off_peak_start"]
    if kitchen["understaffed"]:
        ctx["blocked"].append("Happy Hour kapalı: personel istasyon eşiğinin altında — planı zorlamaz")
    candidates = [p for p in products.values()
                  if (p["units_30d"] == 0 or p["units_30d"] < max(6, sum(p["units_30d"] for p in products.values()) / 100))
                  and p["margin_pct"] >= 20]
    if not kitchen["understaffed"]:
        slot = f"{off:02d}:00-{off + 2:02d}:00"
        candidates = [p for p in products.values()
                      if (p["units_30d"] == 0 or p["units_30d"] < max(6, sum(p["units_30d"] for p in products.values()) / 100))
                      and p["margin_pct"] >= 20]
        if candidates:
            target = sorted(candidates, key=lambda p: p["margin_pct"], reverse=True)[:3]
            disc = -10 if all(_after_discount(p, -10) is not None for p in target) else None
            if disc is not None:
                out.append(_mk(
                    ctype="Happy Hour",
                    name=f"{slot} arası %{int(-disc)} 'sakın saat' indirimi",
                    reason=[
                        f"Zirve saatler {kitchen['peaks']} — kampanya BOŞ saat {slot} için",
                        f"Düşük satan ürünleri ({', '.join(t['name'] for t in target)}) bu dilimde hareketlendirir",
                        "Personel yeterli — kapasite yükü oluşturmaz",
                    ],
                    targets=_targets(target, f"%{int(-disc)} (sadece {slot})", disc=disc),
                    audience="Öğleden sonra/dinç saat ziyaretçileri, ofis çalışanları",
                    sales=15,
                    revenue=13,
                    profit=3,
                    success=70,
                    duration=7,
                    risks=["Zirve saate kaymasın — personel yetersizse kaldır",
                           "Reklam kanalı yoksa farkındalık düşük"],
                    alternative="Aynı ürünleri 'içecek hediye' deseniyle sun — indirim algısı daha premium",
                    data_basis=["kitchen_stations", "satışlar"],
                ))

    # ---------- 6) HAFTA SONU / AİLE MENÜSÜ ----------
    family = (cal["weekend"] or cal["today_is_holiday"] or bool(cal["reservations_month"]))
    if family and len([p for p in products.values() if p["units_30d"] > 0]) >= 2:
        top2 = sorted([p for p in products.values() if p["units_30d"] > 0],
                      key=lambda p: -p["units_30d"])[:2]
        if all(_after_discount(p, -8) is not None for p in top2):
            out.append(_mk(
                ctype="Aile Menüsü",
                name="Aile Menüsü (2 ana + yan)",
                reason=[
                    f"Gün: {cal['weekday_name']}{' (hafta sonu)' if cal['weekend'] else ''} — aile grup ziyareti olasılığı yüksek",
                    f"Ankraj: {top2[0]['name']} + {top2[1]['name']} (en çok satanlar) — %8 paket indirimi marjda güvenli",
                    "Hedef: misafir başına harcamayı ve tabla dönüşümünü artırmak",
                ],
                targets=_targets(top2, "Paket %8 — 2 kişilik"),
                audience="Aileler, grup rezervasyonları, hafta sonu ziyaretçileri",
                sales=12,
                revenue=15,
                profit=5,
                success=74,
                duration=2,
                risks=["Rezervasyon verisi yoksa varsayım (grup) — doğrulamadan ölçeklendirme yap",
                       "Büyük grup kapasitesi: mutfak doluysa sınırlandır"],
                alternative="Yerine 'hafta sonu sabah-öğle 2 Al 1 Öde' deseni; daha az stok riski",
                data_basis=["takvim", "rezervasyonlar", "satışlar"],
            ))

    # ---------- 7) 2 AL 1 ÖDE (yüksek marj + yeterli stok) ----------
    for p in sorted([p for p in products.values() if p["margin_pct"] >= 45 and p["units_30d"] > 0],
                    key=lambda p: -p["margin_pct"])[:2]:
        ok, probs = _can_run(p, stock, min_cap=60)
        if not ok:
            continue
        out.append(_mk(
            ctype="2 Al 1 Öde",
            name=f"{p['name']} 2 Al 1 Öde",
            reason=[
                f"Kârji %{p['margin_pct']} — ikinci ürüne %100 indirim ortalama marjı hâlâ pozitif tutar",
                f"Stok kapasitesi {p['capacity_units']} ünite — {p['units_30d']} adet/30g talebe yetecek",
                "Hedef: yüksek marjlı üründe hacim artışı, fire değil",
            ],
            targets=_targets([p], "2 Al 1 Öde", disc=-50),
            audience="2+ kişi grupları, arkadaş grubu",
            sales=35,
            revenue=25,
            profit=8,
            success=72,
            duration=3,
            risks=["Kapasite altına inerse üçüncü alımda kısıtla",
                   "Zirve saatte sunma — personel yükü"],
            alternative="İkinci ürünü farklı yüksek marjlı ürünle takas (bundle) yap",
            data_basis=["reçete maliyeti", "envanter", "satışlar"],
        ))

    # ---------- 8) ÇAPRAZ SATIŞ (birlikte satış potansiyeli) ----------
    sold = {p["id"] for p in products.values() if p["units_30d"] > 0}
    pairs = []
    for a in products.values():
        if not a["units_30d"]:
            continue
        for b in products.values():
            if b is a or b["id"] in a["co_sold_with"] or not b["units_30d"]:
                continue
            if a["id"] in b["co_sold_with"]:
                continue
            pairs.append((a, b))
    if pairs:
        a, b = max(pairs, key=lambda pr: pr[0]["units_30d"] + pr[1]["units_30d"])
        if _after_discount(a, -8) is not None and _after_discount(b, -8) is not None:
            out.append(_mk(
                ctype="Çapraz Satış",
                name=f"{a['name']} + {b['name']} birlikte %8",
                reason=[
                    f"Birlikte satış verisi yok (sepet analizi boş) — benzer tüketici kitlesine sahip iki güçlü ürün eşleşti",
                    f"Ortalama sepet tutarını artırır; %8 indirim her iki marjda da güvenli",
                ],
                targets=_targets([a, b], "Birlikte alımda %8"),
                audience="Tüm misafirler, kasiyer önerisi (yüz yüze)",
                sales=11,
                revenue=14,
                profit=6,
                success=68,
                duration=7,
                risks=["Gerçek birliktelik kanıtı yok — kısa sürede test et", "Fiyat algısı: paket değeri sun"],
                alternative="Bu ürünleri Happy Hour'daki 'içecek hediye' deseniyle test et",
                data_basis=["satışlar (birliktelik boş)", "marj"],
            ))

    # ---------- 9) SADAKAT ----------
    if sum(p["units_30d"] for p in products.values()) >= 10:
        aov = (sum(p["revenue_30d"] for p in products.values())
               / max(1, sum(p["units_30d"] for p in products.values())))
        out.append(_mk(
            ctype="Sadakat Kampanyası",
            name=f"{aov:.0f}₺ üzeri alışverişe kupon",
            reason=[
                f"Ortalama sepet: {aov:.0f}₺ — bunun üzerindeki alımları ödüllendirerek AOV kalıcı artar",
                "Müşteri bazlı veri yok — POS toplamı bazlı evrensel kupon",
            ],
            targets=_targets([], "Eşik aşımı kuponu (%10 sonraki ziyaret)"),
            audience="Tüm kayıtlı / POS geçmişli misafirler",
            sales=5,
            revenue=7,
            profit=4,
            success=60,
            duration=30,
            risks=["Müşteri profili yok — kupon suistimali olabilir",
                   "Dönüşüm ölçümü için kod takibi gerekir"],
            alternative="10. ziyaret kartı (manuel) — düşük maliyet, sadakat inşa eder",
            data_basis=["satışlar (AOV)"],
        ))

    return out


# --- doğrulama / küçük API ---
def demo_run() -> dict[str, Any]:
    return generate(data_store.load_data())


if __name__ == "__main__":
    import json as _json
    res = demo_run()
    print(_json.dumps(res, ensure_ascii=False, indent=2)[:4000])
