"""Reklam Ekranı — salon/TV ekranında yayınlanacak kampanya yaratıcıları.

Kampanya motoru (campaign_engine) hem bu ekrandan "reklam performans verisi"
çeker (gösterim/geri dönüş → güven artışı) hem de her kampanyaya ekranda
gösterilecek reklam içeriği (creative) üretir. Bu modül playlist'i yönetir:
- Yeni kampanyalardan reklam listesi kurar (drteks).
- Yayında/off yayında işaretler.
- Gösterim ve geri dönüş (kupon sayısı) kaydeder.
- Motor için özet (summary) üretir.

Kalıcılık: data/screen.json (kayıtlı istatistikler korunur, playlist yenilenir).
"""

import datetime
import json
import os
import uuid
from typing import Any

import data_store

SCREEN_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "screen.json")

_DEFAULT_LAT = 40.9869
_DEFAULT_LON = 29.0271


def screen_doc() -> dict[str, Any]:
    return {"playlist": [], "stats": {}, "created_at": None}


def _load() -> dict[str, Any]:
    try:
        with open(SCREEN_FILE, encoding="utf-8") as fh:
            doc = json.load(fh)
        if not isinstance(doc, dict):
            return screen_doc()
        doc.setdefault("playlist", [])
        doc.setdefault("stats", {})
        return doc
    except Exception:
        return screen_doc()


def _save(doc: dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(SCREEN_FILE), exist_ok=True)
        with open(SCREEN_FILE, "w", encoding="utf-8") as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


def load_ads() -> list[dict[str, Any]]:
    return _load().get("playlist", [])


def summary() -> dict[str, Any]:
    """Kampanya motorunun reklam performansından güven elde etmesi için özet."""
    doc = _load()
    playlist = doc.get("playlist", [])
    stats = doc.get("stats", {})
    per_type: dict[str, dict[str, Any]] = {}
    for ad in playlist:
        st = stats.get(ad.get("id"), {})
        t = ad.get("type", "")
        bucket = per_type.setdefault(t, {"ads": 0, "impressions": 0, "redeems": 0})
        bucket["ads"] += 1
        bucket["impressions"] += int(st.get("impressions", 0) or 0)
        bucket["redeems"] += int(st.get("redeems", 0) or 0)
    total_imp = sum(int(v["impressions"]) for v in per_type.values())
    total_red = sum(int(v["redeems"]) for v in per_type.values())
    return {
        "available": bool(playlist),
        "ads": len(playlist),
        "impressions": total_imp,
        "redeems": total_red,
        "on_air": sum(1 for a in playlist if a.get("on_air")),
        "per_type": per_type,
    }


def _ad_from_campaign(c: dict[str, Any]) -> dict[str, Any]:
    today = datetime.date.today()
    cr = c.get("creative") or {}
    duration = int(c.get("duration_days", 7))
    disc_pct = None
    for t in c.get("target_products", []):
        if t.get("discount_pct"):
            disc_pct = abs(float(t["discount_pct"]))
            break
    return {
        "id": f"ad-{uuid.uuid4().hex[:8]}",
        "campaign_id": c.get("id"),
        "type": c.get("type", ""),
        "icon": cr.get("icon", "📣"),
        "headline": cr.get("headline") or c.get("name", ""),
        "sub": cr.get("sub", ""),
        "genuine": c.get("creative", {}).get("grant") or c.get("name", ""),
        "cta": cr.get("cta", ""),
        "discount_pct": disc_pct,
        "context_note": c.get("context_note"),
        "score": round(float(c.get("score", 0)), 1),
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "valid_until": (today + datetime.timedelta(days=duration)).isoformat(),
        "on_air": True,
    }


# ---------------------------------------------------------------------------
# AI desteği: kampanya içeriğini müşteri beklentilerine göre çekici kılmak
# ---------------------------------------------------------------------------
_GEMINI_URL = ("https://generativelanguage.googleapis.com/v1beta/models/"
               "gemini-3.6-flash:generateContent?key={key}")


def _ai_key() -> str | None:
    import os
    return os.getenv("GEMINI_API_KEY", "").strip() or None


def _gemini_text(prompt: str, timeout: int = 25) -> str | None:
    import requests
    key = _ai_key()
    if not key:
        return None
    try:
        res = requests.post(_GEMINI_URL.format(key=key),
                            headers={"Content-Type": "application/json"},
                            json={"contents": [{"parts": [{"text": prompt}]}]},
                            timeout=timeout)
        if res.status_code == 200 and "candidates" in res.json():
            text = res.json()["candidates"][0]["content"]["parts"][0]["text"]
            if text and text.strip():
                return text.strip()
    except Exception:
        pass
    return None


def _customer_signals() -> dict[str, Any]:
    """Reklam metnini müşteri beklentilerine göre besleyen sinyal bilgisi."""
    try:
        data = data_store.load_data()
    except Exception:
        data = {}
    fb = data.get("customer_feedback", [])
    ratings = [float(f.get("rating", 0)) for f in fb if f.get("rating")]
    complaints = [str(f.get("complaint", "")).strip() for f in fb if f.get("complaint")]
    sales = data.get("sales") or data.get("pos_sales") or []
    top = []
    for s in sorted(sales, key=lambda x: float(x.get("total_try", 0) or 0), reverse=True)[:5]:
        name = s.get("product_name") or s.get("name") or (s.get("product_id") or "")[:24]
        if name:
            top.append(name)
    return {
        "ortalama_puan": round(sum(ratings) / len(ratings), 2) if ratings else None,
        "begeni_egilimi": {"yorum_adedi": len(fb), "son_rating": ratings[-1] if ratings else None},
        "sikayetler": complaints[:5],
        "en_cok_satanlar": top,
        "ort_delivery_dk": round(sum(float(f.get("avg_delivery_time_min", 0)) for f in fb) / len(fb), 1) if fb else None,
    }


def _ai_prompt(ads: list[dict[str, Any]], base: dict[str, Any], signals: dict[str, Any]) -> str:
    slot = json.dumps([{
        "id": a.get("id"),
        "type": a.get("type"),
        "urun_hedef": a.get("genuine"),
        "indirim_yuzde": a.get("discount_pct"),
        "suanki_headline": a.get("headline"),
        "suanki_sub": a.get("sub"),
        "suanki_cta": a.get("cta"),
        "bitis": a.get("valid_until"),
        "kisa_harfli": "yok" if a.get("discount_pct") is None else f"-{abs(float(a['discount_pct']))}%",
    } for a in ads], ensure_ascii=False)
    context = {
        "hava": (base.get("weather") or {}).get("condition"),
        "sicaklik_c": (base.get("weather") or {}).get("temp_c"),
        "hava_sinifi": (base.get("weather") or {}).get("class"),
        "takvim": (base.get("calendar") or {}).get("today_is_holiday"),
        "hafta_sonu": (base.get("calendar") or {}).get("weekend"),
    }
    return f"""Sen lokanta/salon için reklam yazarısın (copywriter). Müşteri beklentilerine göre ikna edici, sıcak ve kısa Türkçe reklam metni yazarsın.

KAMPANYA LİSTESİ:
{slot}

Bağlam (hava/takvim):
{json.dumps(context, ensure_ascii=False, default=str)}

Müşteri beklenti sinyalleri:
{json.dumps(signals, ensure_ascii=False, default=str)}

GÖREV: Her kampanya için tablo üstüne çıkar, müşteri beklentisini yakalayan 4 alan üret. GERÇEK bilgileri (ürün adı, indirim oranı, geçerlilik) ASLA değiştirme, sadece üslubu/kurguyu yenile.
Alan kuralları (üst sınırlar):
- headline: en fazla 48 karakter — net, merak uyandırıcı, müşteri beklentisini doğrudan konuşur.
- sub: en fazla 60 karakter — teşviği destekler, faydayı anlatır.
- cta: en fazla 38 karakter — eyleme çağırır ("Hemen deneyin", "Bugün kaçırmayın" vb.).
- context_note: en fazla 70 karakter — hava/takvim/beklenti bağını kurar (örn. "☀️ 31°C sıcaktı, soğuklar kapıda", "Hafta sonu aile daveti").
Üslup: samimi, çekici, sansasyonel DEĞİL; indirimlerde aciliyet hissi ver; ürün adını koru; emoji az ve yerinde.

SADECE geçerli JSON dizisi dön, başka hiçbir metin yazma. Çıktı formatı:
[{{"id":"<aynı id>","headline":"...","sub":"...","cta":"...","context_note":"..."}}]"""


def polish_ads(force: bool = False) -> dict[str, Any]:
    """Yayındaki reklamların metnini Gemini ile müşteri odaklı yeniden yazar.

    Zaten parlatılmış (ai_polished) reklamlar varsayılan olarak atlanır;
    force=True hepsini yeniden yazar. Başarısız/yok anahtar durumunda metinler
    aynı kalır, hiçbir reklam kaybolmaz.
    """
    import campaign_engine

    doc = _load()
    playlist = doc.get("playlist", [])
    if not playlist:
        return {"status": "ok", "polished": 0, "skipped": 0, "ads": []}

    result = campaign_engine.generate(data_store.load_data(),
                                      {"lat": _DEFAULT_LAT, "lon": _DEFAULT_LON})
    base = {
        "weather": (result.get("analysis") or {}).get("context", {}).get("weather"),
        "calendar": (result.get("analysis") or {}).get("context", {}).get("calendar"),
    }
    signals = _customer_signals()

    todo = [a for a in playlist if a.get("on_air") and (force or not (a.get("copy") or {}).get("ai_polished"))]
    if not todo:
        summary_view = summary()
        summary_view["ai_polished"] = sum(1 for a in playlist if (a.get("copy") or {}).get("ai_polished"))
        return {"status": "ok", "polished": 0, "skipped": len(playlist),
                "detail": "Tüm yayındaki reklamlar zaten AI ile parlatılmış — yeniden yazmak için ?force=true",
                "stats": summary_view, "ads": playlist}

    out = _gemini_text(_ai_prompt(todo, base, signals))
    if out is None:
        summary_view = summary()
        summary_view["ai_polished"] = sum(1 for a in playlist if (a.get("copy") or {}).get("ai_polished"))
        return {"status": "error",
                "detail": "Gemini çağrılamadı (anahtar/ağ) — mevcut metinler korundu",
                "polished": 0, "skipped": 0, "stats": summary_view, "ads": playlist}

    rewritten: dict[str, dict[str, Any]] = {}
    try:
        start, end = out.find("["), out.rfind("]")
        data = json.loads(out[start:end + 1] if start != -1 and end != -1 else out)
        for item in data:
            if isinstance(item, dict) and item.get("id"):
                rewritten[str(item["id"])] = {k: str(v).strip() for k, v in item.items() if k != "id"}
    except Exception:
        rewritten = {}

    polished = 0
    for ad in todo:
        new = rewritten.get(ad.get("id"))
        if not new:
            continue
        ad.setdefault("copy", {})
        ad["copy"]["ai_polished"] = True
        for field in ("headline", "sub", "cta", "context_note"):
            val = new.get(field)
            if val:
                ad["copy"][field] = val
        polished += 1
    _save(doc)
    summary_view = summary()
    summary_view["ai_polished"] = sum(1 for a in playlist if (a.get("copy") or {}).get("ai_polished"))
    return {"status": "success" if polished else "error",
            "polished": polished, "skipped": len(playlist) - len(todo),
            "detail": f"{polished} reklam müşteri beklentisine göre yeniden yazıldı",
            "stats": summary_view,
            "ads": doc.get("playlist", [])}


def refresh(lat: float | None = None, lon: float | None = None) -> dict[str, Any]:
    """Ekran playlistini yalnızca BAŞLATILMIŞ (yürürlükteki) kampanyalardan kurar.

    Kampanya sayfasındaki "▶ Başlat" motoru tamamlayan tek kaynaktır: öneriler
    ekrana yayına alınmadıkça reklam üretmez. Stick stat'leri korur
    (ad_id değişse de kampanya kimliğine göre birleştirir).
    """
    import campaign_engine

    lat = _DEFAULT_LAT if lat is None else lat
    lon = _DEFAULT_LON if lon is None else lon
    result = campaign_engine.generate(data_store.load_data(), {"lat": lat, "lon": lon})
    active = campaign_engine.load_active_campaigns()
    today = datetime.date.today()
    showable = [c for c in active if campaign_engine.campaign_status(c, today) == "active"]
    campaigns = sorted(showable, key=lambda c: float(c.get("score", 0) or 0), reverse=True)

    doc = _load()
    old_stats = doc.get("stats", {})
    by_campaign = {}
    old_copy = {}
    for ad in doc.get("playlist", []):
        cid = ad.get("campaign_id")
        if cid:
            by_campaign[cid] = old_stats.get(ad.get("id"), {})
            if ad.get("copy"):
                old_copy[cid] = ad["copy"]

    fresh = [_ad_from_campaign(c) for c in campaigns]
    stats: dict[str, dict[str, Any]] = {}
    for ad in fresh:
        carried = by_campaign.get(ad["campaign_id"], {})
        stats[ad["id"]] = {
            "impressions": int(carried.get("impressions", 0) or 0),
            "redeems": int(carried.get("redeems", 0) or 0),
        }
        if ad["campaign_id"] in old_copy:
            ad["copy"] = old_copy[ad["campaign_id"]]

    doc["playlist"] = fresh
    doc["stats"] = stats
    doc["created_at"] = datetime.datetime.now().isoformat(timespec="seconds")
    _save(doc)
    return _screen(doc, result)


def set_on_air(ids: list[str]) -> dict[str, Any]:
    doc = _load()
    id_set = set(ids or [])
    for ad in doc.get("playlist", []):
        ad["on_air"] = ad.get("id") in id_set
    _save(doc)
    return _screen(doc)


def record_impression(ad_id: str) -> dict[str, Any]:
    return _record(ad_id, "impressions")


def record_redeem(ad_id: str) -> dict[str, Any]:
    return _record(ad_id, "redeems")


def _record(ad_id: str, key: str) -> dict[str, Any]:
    doc = _load()
    ad = next((a for a in doc.get("playlist", []) if a.get("id") == ad_id), None)
    if not ad:
        raise ValueError("Reklam bulunamadı")
    stat = doc["stats"].setdefault(ad_id, {"impressions": 0, "redeems": 0})
    stat[key] = int(stat.get(key, 0) or 0) + 1
    _save(doc)
    return _screen(doc)


def screen() -> dict[str, Any]:
    doc = _load()
    return _screen(doc)


def _screen(doc: dict[str, Any], result: dict[str, Any] | None = None) -> dict[str, Any]:
    playlist = doc.get("playlist", [])
    summary_view = summary()
    summary_view["ai_polished"] = sum(1 for a in playlist if (a.get("copy") or {}).get("ai_polished"))
    if result is None:
        return {
            "today": datetime.date.today().isoformat(),
            "stats": summary_view,
            "ads": playlist,
        }
    analysis = result.get("analysis", {})
    return {
        "today": result.get("today") or datetime.date.today().isoformat(),
        "weather": (analysis.get("context") or {}).get("weather"),
        "calendar": (analysis.get("context") or {}).get("calendar"),
        "coverage": (analysis.get("coverage") or {}),
        "stats": summary_view,
        "ads": playlist,
    }