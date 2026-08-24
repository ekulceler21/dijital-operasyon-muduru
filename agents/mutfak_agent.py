"""Mutfak Agent — ürün bazlı iş yükü ile gerçek personel ihtiyacını hesaplar.

Basit "sipariş ÷ kapasite" hesabı yerine ürün bazlı operasyon verilerini kullanır:

1. `service_times` — her ürünün ortalama toplam servis süresi
   (hazırlama + servis/paketleme), gerektirdiği personel sayısı, üretildiği
   istasyon ve yoğun saatlerdeki kapasite düşüşü (yoğunluk katsayısı).
2. `hourly_orders` — saatlik ürün sipariş adetleri; her saat için ayrı iş yükü
   hesaplanır ve yoğun saatlerdeki personel açığı bu sayede yakalanır.
3. `shift_plan` — günün vardiyaları (☀ sabah / ☾ akşam): her vardiyanın
   planlanan personeli ve saat aralığı; iş yükü vardiyaya göre bölünür.
4. `staffing_settings` — verimlilik katsayısı (%85 gibi), hedef maks. servis
   süresi ve açılış/kapanış saatleri (kapalı aralıklar düşülür).

Formül:
- Personel iş yükü (dk) = Σ (sipariş adedi × toplam servis süresi × gerekli personel)
- Kullanılabilir süre = vardiya saati × 60 × verimlilik
- Gerekli personel = iş yükü ÷ kullanılabilir süre  (her zaman yukarı yuvarla)
- Tahmini servis süresi = en yoğun saatteki iş yükünün planlı personelle
  kaldırılabilme oranı × ortalama ürün süresi; hedefi aşarsa bulgu.

Veri eksikse tahmin yapmaz: ürün servis süresi olmayan ürünler iş yüküne
katılmaz ve uyarı üretilir (saatlik sipariş / vardiya / ayar yoksa da).

Bulgu, planlanan personelin gerekli personelin altında kaldığı her vardiya
için üretilir; öneri her zaman nötrdür (tarih + istasyon + vardiya + ek
personel sayısı), asla kişi adı veya suçlayıcı dil içermez.
"""

import datetime
import math
import os
import re
import uuid
from typing import Any

import requests

import data_store

API_URL = "http://127.0.0.1:8000/api/v1/findings/submit"
SOURCED_AGENT = "mutfak_agent"

MAX_FINDINGS = 4


def _parse_hhmm(value: Any) -> float | None:
    """'10:00' gibi saati ondalık saate çevirir; geçersizse None."""
    if value is None:
        return None
    text = str(value).strip()
    if ":" in text:
        try:
            h, m = text.split(":")[:2]
            return int(h) + int(m) / 60.0
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def _hour_set(value: Any) -> set[int]:
    """'12:00 - 20:00' gibi bir zaman aralığını saat tamsayılarına çevirir.

    '16:00 - 24:00' → {16..23}; geçersizse boş küme. Yalnızca saat/dakika
    biçimindeki değerler dikkate alınır (dakika kısımları saat sanılmaz).
    """
    if not value:
        return set()
    tokens: list[int] = []
    for m in re.finditer(r"(\d{1,2}):(\d{2})|(\d{1,2})", str(value)):
        tokens.append(int(m.group(1) if m.group(1) is not None else m.group(3)))
    if len(tokens) < 2:
        return set()
    start, end = tokens[0], tokens[1]
    if end == 24:
        end = 23
    if start >= 24:
        start = 0
    out: set[int] = set()
    h = start
    while h != end:
        out.add(h % 24)
        h = (h + 1) % 24
        if h == start:  # güvenlik: sonsuz döngü
            break
    return out


def _open_hours(settings: dict[str, Any]) -> tuple[float, set[int]]:
    """İşletme açık saatleri: toplam saat (ondalık) + açık saat kümesi."""
    open_h = _parse_hhmm(settings.get("open_time")) or 10.0
    close_h = _parse_hhmm(settings.get("close_time")) or 22.0
    if close_h <= open_h:
        return 0.0, set()
    hours_set = set(range(int(open_h), math.ceil(close_h)))
    raw = settings.get("closed_periods") or ""
    for token in str(raw).replace(";", ",").replace("\n", ",").split(","):
        token = token.strip()
        if not token or "-" not in token:
            continue
        a, b = token.split("-", 1)
        a_h, b_h = _parse_hhmm(a), _parse_hhmm(b)
        if a_h is None or b_h is None or b_h <= a_h:
            continue
        for h in range(int(a_h), math.ceil(b_h)):
            hours_set.discard(h % 24)
    hours_set = {h % 24 for h in hours_set}
    return round(close_h - open_h, 1), hours_set


def _load_settings() -> dict[str, Any]:
    rows = data_store.get_section("staffing_settings")
    row = rows[0] if rows else {}
    try:
        efficiency = float(row.get("efficiency") or 0) or 0.85
    except (TypeError, ValueError):
        efficiency = 0.85
    try:
        target = float(row.get("target_service_min") or 0) or 15.0
    except (TypeError, ValueError):
        target = 15.0
    total_open, open_hours_set = _open_hours({
        "open_time": row.get("open_time") or "10:00",
        "close_time": row.get("close_time") or "22:00",
        "closed_periods": row.get("closed_periods") or "",
    })
    return {
        "efficiency": efficiency,
        "target_service_min": target,
        "open_time": row.get("open_time") or "10:00",
        "close_time": row.get("close_time") or "22:00",
        "closed_periods": row.get("closed_periods") or "",
        "open_hours": total_open,
        "open_hours_set": open_hours_set,
    }


def _load_service_times() -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Ürün → operasyon verisi eşlemesi ve eksik ürün uyarıları."""
    products: dict[str, dict[str, Any]] = {}
    warnings: list[str] = []
    for r in data_store.get_section("service_times"):
        pid = r.get("product_id")
        if not pid:
            continue
        try:
            prep = float(r.get("prep_time_min") or 0)
            serv = float(r.get("service_time_min") or 0)
            total = float(r.get("total_time_min") or 0)
        except (TypeError, ValueError):
            prep = serv = total = 0.0
        if total <= 0:
            total = prep + serv
        try:
            staff = max(1, int(round(float(r.get("required_staff") or 1))))
        except (TypeError, ValueError):
            staff = 1
        try:
            pf = float(r.get("peak_factor") or 1) or 1.0
        except (TypeError, ValueError):
            pf = 1.0
        if total <= 0:
            warnings.append(f"'{r.get('product_name') or pid}' için servis süresi tanımlanmamış.")
        products[pid] = {
            "name": r.get("product_name") or pid,
            "station": (r.get("station") or "").strip(),
            "total_time": total,
            "required_staff": staff,
            "peak_factor": pf if 0 < pf <= 1 else 1.0,
        }
    return products, warnings


def _load_hourly_orders() -> dict[tuple[str, int], list[dict[str, Any]]]:
    orders: dict[tuple[str, int], list[dict[str, Any]]] = {}
    for r in data_store.get_section("hourly_orders"):
        date = str(r.get("date") or "")
        try:
            hour = int(r.get("hour") or -1)
        except (TypeError, ValueError):
            continue
        if not date or hour < 0:
            continue
        try:
            qty = float(r.get("quantity") or 0)
        except (TypeError, ValueError):
            qty = 0.0
        if qty <= 0:
            continue
        orders.setdefault((date, hour), []).append({
            "product_id": r.get("product_id"),
            "product_name": r.get("product_name") or r.get("product_id"),
            "quantity": qty,
        })
    return orders


def _load_shift_plan() -> dict[str, dict[str, Any]]:
    """date → {shift: {hours_set, planned, label, hours_text}}"""
    out: dict[str, dict[str, Any]] = {}
    for r in data_store.get_section("shift_plan"):
        date = str(r.get("date") or "")
        shift = r.get("shift")
        if not date or shift not in ("morning", "evening"):
            continue
        day = out.setdefault(date, {})
        meta = day.setdefault(shift, {
            "planned": 0, "hours_text": r.get("hours") or "", "label": "☀ Sabah" if shift == "morning" else "☾ Akşam",
        })
        meta["planned"] += 1
        if r.get("hours"):
            meta["hours_text"] = r.get("hours")
        meta["hours_set"] = _hour_set(meta["hours_text"])
    return out


def _station_products(service_times: dict[str, dict[str, Any]],
                      station_name: str) -> dict[str, dict[str, Any]]:
    return {pid: p for pid, p in service_times.items()
            if p["station"] == station_name}


def _workload(hour_rows: list[dict[str, Any]], products: dict[str, dict[str, Any]],
              peak: bool, peak_factor: float) -> tuple[float, float, dict[str, float]]:
    """Saat dilimi için iş yükü (personel-dk), sipariş adedi ve ürün iş yükleri."""
    wl, orders = 0.0, 0.0
    by_product: dict[str, float] = {}
    for r in hour_rows:
        p = products.get(r.get("product_id"))
        if not p:
            continue
        qty = float(r.get("quantity", 0))
        mult = (1.0 / p["peak_factor"]) if (peak and p["peak_factor"] < 1) else 1.0
        unit = p["total_time"] * p["required_staff"] * mult
        wl += qty * unit
        orders += qty
        by_product[r.get("product_id")] = by_product.get(r.get("product_id"), 0) + qty * unit
    return wl, orders, by_product


def _build_finding(station_id: str, station_name: str, date: str, shift_key: str,
                   s: dict[str, Any], settings: dict[str, Any], avg_total: float,
                   total_orders: int, total_wl: float, busiest_hour: int,
                   busiest_product: str, est_service: float, product_load: list[dict],
                   day_planned: int, open_hours: float) -> dict:
    gap = s["needed"] - s["planned"]
    status = "PERSONEL_YETERSIZ" if gap >= 1 else ("FAZLA_KADRO" if gap < 0 else "YETERLI")
    finding_id = f"fnd-mtk-{uuid.uuid4().hex[:6]}"
    return {
        "finding_id": finding_id,
        "source_agent": SOURCED_AGENT,
        "created_at": datetime.datetime.utcnow().isoformat() + "Z",
        "category": "KITCHEN_BOTTLENECK",
        "confidence": 0.9,
        "estimated_impact": {"metric": "STAFFING_GAP", "value": gap, "unit": "personel"},
        "root_entity": {"type": "STATION", "id": station_id, "name": station_name},
        "evidence": [
            {"field": "Tarih", "value": date, "unit": ""},
            {"field": "Vardiya", "value": s["label"], "unit": ""},
            {"field": "Vardiya saatleri", "value": s["hours_text"], "unit": ""},
            {"field": "İş yükü (ürün bazlı)", "value": round(total_wl, 1), "unit": "personel-dk"},
            {"field": "En yoğun saat", "value": f"{busiest_hour}:00", "unit": ""},
            {"field": "En yoğun ürün", "value": busiest_product, "unit": ""},
            {"field": "Gerekli personel", "value": s["needed"], "unit": "kişi"},
            {"field": "Planlanan personel", "value": s["planned"], "unit": "kişi"},
            {"field": "Personel açığı", "value": gap, "unit": "kişi"},
            {"field": "Tahmini servis", "value": round(est_service, 1), "unit": "dk"},
            {"field": "Hedef servis", "value": settings["target_service_min"], "unit": "dk"},
            {"field": "Verimlilik", "value": settings["efficiency"], "unit": ""},
        ],
        "recommended_actions": [
            {
                "action_type": "SHIFT_ASSIGNMENT",
                "target_station": station_name,
                "date": date,
                "add_staff": gap,
                "text": f"{date} tarihinde \"{station_name}\" {s['label']} "
                        f"vardiyasına {gap} destek personeli eklenebilir mi? "
                        f"(tahmini servis {round(est_service, 0)} dk, hedef "
                        f"{settings['target_service_min']} dk).",
            }
        ],
        "payload": {
            "station": station_name,
            "date": date,
            "shift": shift_key,
            "shift_label": s["label"],
            "shift_hours": s["hours_text"],
            "open_hours": open_hours,
            "planned_staff": s["planned"],
            "needed_staff": s["needed"],
            "needed_avg_staff": s.get("needed_avg", s["needed"]),
            "staffing_gap": gap,
            "status": status,
            "day_planned_staff": day_planned,
            "total_orders": total_orders,
            "total_workload_min": round(total_wl, 1),
            "busiest_hour": busiest_hour,
            "busiest_product": busiest_product,
            "avg_total_time_min": round(avg_total, 1),
            "estimated_service_min": round(est_service, 1),
            "target_service_min": settings["target_service_min"],
            "efficiency": settings["efficiency"],
            "open_time": settings["open_time"],
            "close_time": settings["close_time"],
            "product_load": product_load[:5],
            "recommended_staff": gap,
        },
    }


def run_mutfak_agent():
    print("👨‍🍳 [Mutfak Agent] Ürün bazlı iş yükü + saatlik yoğunluk + vardiya "
          "analiziyle personel ihtiyacı hesaplanıyor...")

    settings = _load_settings()
    service_times, st_warnings = _load_service_times()
    hourly = _load_hourly_orders()
    shift_plan = _load_shift_plan()
    stations: dict[str, Any] = {}
    for s in data_store.get_section("kitchen_stations"):
        for key in (s.get("name"), s.get("station_id")):
            if key:
                stations[key] = s
    schedule = data_store.get_section("station_schedule")

    if not schedule:
        print("ℹ️ [Mutfak Agent] station_schedule boş — istasyon×gün planı yok.")
        return
    if not service_times:
        print("⚠️ [Mutfak Agent] Ürün servis süresi tanımlı değil — tahmin yapılmaz, "
              "personel ihtiyacı hesaplanamaz. Veri Yönetimi > Ürün Servis Süreleri'ne girin.")
        return
    if not hourly:
        print("⚠️ [Mutfak Agent] Saatlik sipariş verisi yok — yoğun saat analizi yapılamaz. "
              "Veri Yönetimi > Saatlik Siparişler'den girin.")
    if not settings["open_hours_set"]:
        print("⚠️ [Mutfak Agent] Açık saatler hesaplanamıyor — Personel Ayarı bölümünü kontrol edin.")

    submitted = 0
    examined = 0
    for row in schedule:
        if submitted >= MAX_FINDINGS:
            break
        date = str(row.get("date") or "")
        station_name = row.get("station_name") or row.get("station_id")
        if not date or not station_name:
            continue
        open_hours = float(row.get("open_hours", 0) or 0) or settings["open_hours"]
        planned_day = int(row.get("planned_staff", 0) or 0)
        station_products = _station_products(service_times, station_name)
        if not station_products:
            print(f"⚠️ [Mutfak Agent] {date} {station_name}: bu istasyon için ürün "
                  "servis süresi tanımlanmamış — atlanıyor.")
            continue

        peak_hours = _hour_set((stations.get(station_name) or {}).get("peak_hours"))
        wl_by_hour: dict[int, float] = {}
        orders_by_hour: dict[int, int] = {}
        product_wl: dict[str, float] = {}
        total_qty = 0.0
        total_time_wl = 0.0
        for hour in sorted(settings["open_hours_set"]):
            rows = hourly.get((date, hour)) or []
            if not rows:
                continue
            wl, orders, by_prod = _workload(rows, station_products, hour in peak_hours, 1.0)
            if wl <= 0:
                continue
            wl_by_hour[hour] = wl
            orders_by_hour[hour] = int(orders)
            total_qty += orders
            total_time_wl += sum(float(r.get("quantity", 0)) * (station_products.get(r.get("product_id")) or {}).get("total_time", 0) for r in rows if r.get("product_id") in station_products)
            for pid, v in by_prod.items():
                product_wl[pid] = product_wl.get(pid, 0) + v

        if not wl_by_hour:
            print(f"ℹ️ [Mutfak Agent] {date} {station_name}: saatlik sipariş yok — atlanıyor.")
            continue
        examined += 1

        total_wl = sum(wl_by_hour.values())
        total_orders = sum(orders_by_hour.values())
        busiest_hour = max(wl_by_hour, key=wl_by_hour.get)
        busiest_product = max(product_wl, key=product_wl.get)
        busiest_product = station_products[busiest_product]["name"]
        avg_total = (total_time_wl / total_qty) if total_qty else 0.0
        est_service = _estimate_service(busiest_hour, wl_by_hour[busiest_hour],
                                        planned_day, settings, avg_total)

        top_products = sorted(product_wl.items(), key=lambda kv: kv[1], reverse=True)
        product_load = []
        for pid, v in top_products:
            qty = 0.0
            for hour in settings["open_hours_set"]:
                for r in hourly.get((date, hour), []):
                    if r.get("product_id") == pid:
                        qty += float(r.get("quantity", 0))
            product_load.append({
                "name": station_products[pid]["name"],
                "workload_min": round(v, 1),
                "quantity": round(qty),
            })

        shifts = shift_plan.get(date)
        if shifts and any(sh.get("hours_set") for sh in shifts.values()):
            shift_items = []
            for shift_key in ("morning", "evening"):
                meta = shifts.get(shift_key)
                if not meta:
                    continue
                sh_hours = meta["hours_set"]
                sh_wl = sum(wl_by_hour.get(h, 0) for h in sh_hours)
                sh_orders = sum(orders_by_hour.get(h, 0) for h in sh_hours)
                dur = max(1, len(sh_hours))
                available = dur * 60 * settings["efficiency"]
                needed_avg = math.ceil(sh_wl / available) if sh_wl > 0 else 0
                peak_need, peak_hour = 0, None
                sh_product_wl: dict[str, float] = {}
                for h in sorted(sh_hours):
                    if h not in wl_by_hour:
                        continue
                    need_h = math.ceil(wl_by_hour[h] / (60 * settings["efficiency"]))
                    if need_h > peak_need:
                        peak_need, peak_hour = need_h, h
                    for r in hourly.get((date, h), []):
                        pid = r.get("product_id")
                        p = station_products.get(pid)
                        if not p:
                            continue
                        mult = (1.0 / p["peak_factor"]) if (h in peak_hours and p["peak_factor"] < 1) else 1.0
                        sh_product_wl[pid] = sh_product_wl.get(pid, 0) + float(r.get("quantity", 0)) * p["total_time"] * p["required_staff"] * mult
                sh_top_pid = max(sh_product_wl, key=sh_product_wl.get) if sh_product_wl else None
                shift_items.append({
                    "shift": shift_key, "label": meta["label"],
                    "hours_text": meta["hours_text"], "planned": meta["planned"],
                    "needed": max(needed_avg, peak_need),
                    "needed_avg": needed_avg,
                    "peak_need": peak_need,
                    "peak_hour": peak_hour,
                    "peak_product": station_products[sh_top_pid]["name"] if sh_top_pid else None,
                    "gap": max(needed_avg, peak_need) - meta["planned"],
                    "workload_min": round(sh_wl, 1), "orders": sh_orders,
                })
            for s in shift_items:
                if s["gap"] < 1:
                    continue
                finding = _build_finding(
                    row.get("station_id") or "STN-UNKNOWN", station_name, date,
                    s["shift"], s, settings, avg_total, total_orders, total_wl,
                    s["peak_hour"] if s.get("peak_hour") is not None else busiest_hour,
                    s.get("peak_product") or busiest_product, est_service, product_load,
                    planned_day, open_hours)
                finding["payload"]["shifts"] = [
                    {"shift": x["shift"], "label": x["label"], "hours_text": x["hours_text"],
                     "planned": x["planned"], "needed": x["needed"], "gap": x["gap"],
                     "workload_min": x["workload_min"], "orders": x["orders"]}
                    for x in shift_items
                ]
                submitted += _post(finding, station_name, date, s)
        else:
            available = max(1, len(settings["open_hours_set"])) * 60 * settings["efficiency"]
            needed = math.ceil(total_wl / available) if total_wl > 0 else 0
            gap = needed - planned_day
            if gap < 1:
                print(f"ℹ️ [Mutfak Agent] {date} {station_name}: yeterli kadro "
                      f"({planned_day} planlı / {needed} gerekli).")
                continue
            s = {"label": "Gün geneli", "hours_text": f"{settings['open_time']} - {settings['close_time']}",
                 "planned": planned_day, "needed": needed, "gap": gap}
            finding = _build_finding(
                row.get("station_id") or "STN-UNKNOWN", station_name, date,
                "daily", s, settings, avg_total, total_orders, total_wl,
                busiest_hour, busiest_product, est_service, product_load,
                planned_day, open_hours)
            submitted += _post(finding, station_name, date, s)

    print(f"ℹ️ [Mutfak Agent] {examined} istasyon-gün tarandı, {submitted} bulgu.")
    if st_warnings:
        for w in st_warnings:
            print(f"⚠️ [Mutfak Agent] Veri eksik: {w}")


def _estimate_service(busiest_hour: int, busiest_wl: float, planned: int,
                      settings: dict[str, Any], avg_total: float) -> float:
    if planned <= 0:
        return round(avg_total * max(1.0, busiest_wl / 60.0), 1)
    available = planned * 60 * settings["efficiency"]
    ratio = busiest_wl / available if available > 0 else 1.0
    return round(avg_total * max(1.0, ratio), 1)


def _post(finding: dict, station_name: str, date: str, s: dict) -> int:
    try:
        res = requests.post(API_URL, json=finding, timeout=15)
        print(f"✅ [Mutfak Agent] {station_name} @ {date} {s.get('label')} "
              f"({s.get('planned')} planlı / {s.get('needed')} gerekli, "
              f"{s.get('gap')} kişi eksik) -> {res.json().get('message')}")
        return 1
    except Exception as e:
        print(f"❌ [Mutfak Agent] {station_name} @ {date} bağlantı hatası: {e}")
        return 0


if __name__ == "__main__":
    run_mutfak_agent()
