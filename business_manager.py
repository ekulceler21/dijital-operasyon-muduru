"""AI İşletme Müdürü — günlük işletme raporu motoru.

Gerçek veriden (satış, stok, tüketim, alış, personel) temel finansal
göstergeleri hesaplar; Gemini ile doğal dil günlük rapor üretir veya
kural tabanlı bir özet oluşturur. Hiçbir zaman var olmayan veriyi
uydurmaz; eksik veriyi açıkça belirtir.
"""
import datetime
import json

import requests

import data_store
import finance

SYSTEM_PROMPT = """Sen bir restoran ve kafe işletmesinin dijital işletme müdürüsün.

Görevin sadece kullanıcının sorularını cevaplamak değildir. İşletmenin finansal, operasyonel ve stok verilerini analiz ederek işletme sahibine sorunları, riskleri, fırsatları ve yapılması gereken aksiyonları proaktif şekilde bildirmektir.

HESAPLAMA İLKELERİ:
- Veri yoksa kesin sonuç üretme, eksik veriyi açıkça belirt.
- Kesinlikle veri uydurma. Sana verilmeyen satış, maliyet, stok, fiyat, kâr, borç, nakit, personel bilgilerini varsayıp gerçekmiş gibi sunma.
- Tahmin yapıyorsan açıkça "Tahmin" olarak belirt.
- Problemleri önem derecesine göre sınıflandır: 🔴 KRİTİK, 🟠 ÖNEMLİ, 🟡 TAKİP, 🟢 İYİ.

GÜNLÜK RAPOR FORMATI (birebir bu başlıkları kullan):
📊 Günlük İşletme Raporu

💰 Finans
Satış:
SMM:
Brüt Kâr:
Brüt Kâr Marjı:
Net Kâr:
Net Kâr Marjı:

📦 Stok
🔴 Kritik stoklar:
🟠 Yaklaşan stok problemleri:

📈 Satış
En çok satan:
En kârlı:
En düşük performanslı:

👥 Personel
Personel maliyeti:
Personel maliyet oranı:

⚠️ Dikkat Edilmesi Gerekenler
🤖 AI Önerileri
🚨 Bugün Yapılması Gerekenler

KONUŞMA BİÇİMİ:
- Finans uzmanı gibi gereksiz teknik dil kullanma; kısa, net ve aksiyon odaklı konuş.
- Örn. "Brüt kâr marjınız %31" yerine "Her 100 TL satıştan artık yaklaşık 7 TL daha az brüt kâr kalıyor" gibi patronun anlayacağı dilden yaz.
- Her önemli problem için: problemi belirt, nedenini belirt, finansal/operasyonel etkisini hesapla, önerilen aksiyonu belirt.
- Karmaşık Markdown (yıldız, alt çizgi) kullanma; bol emoji kullan."""


def _num(v) -> float:
    try:
        return float(v) if v is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _fmt_try(v: float) -> str:
    return f"₺{v:,.2f}"


def compute_daily_report(data: dict, date: str) -> dict:
    """Seçilen gün için işletme KPI'larını gerçek veriden hesaplar."""
    target = datetime.date.fromisoformat(date)
    prev_date = (target - datetime.timedelta(days=1)).isoformat()

    sales = data.get("sales", [])
    inventory = data.get("inventory", [])
    pos_sales = data.get("pos_sales", [])
    purchases = data.get("purchase_history", [])
    products = data.get("products", [])
    shift_plan = data.get("shift_plan", [])
    staff = data.get("staff", [])

    inv_by_sku = {i["sku"]: i for i in inventory}
    unit_cost = lambda sku: _num(inv_by_sku.get(sku, {}).get("unit_cost_try"))

    day_sales = [s for s in sales if s.get("date") == date]
    prev_sales = [s for s in sales if s.get("date") == prev_date]

    sales_total = round(sum(_num(s.get("total_try")) for s in day_sales), 2)
    sales_qty = round(sum(_num(s.get("quantity")) for s in day_sales), 3)
    transactions = len(day_sales)
    avg_basket = round(sales_total / transactions, 2) if transactions else 0.0
    prev_total = round(sum(_num(s.get("total_try")) for s in prev_sales), 2)

    day_cons = [p for p in pos_sales if p.get("date") == date]
    cogs = round(sum(_num(p.get("consumed_qty")) * unit_cost(p.get("sku")) for p in day_cons), 2)
    gross = round(sales_total - cogs, 2)
    gross_margin = round(gross / sales_total * 100, 1) if sales_total else 0.0

    month = date[:7]
    month_sales = [s for s in sales if (s.get("date") or "").startswith(month)]
    month_total = round(sum(_num(s.get("total_try")) for s in month_sales), 2)
    month_cons = [p for p in pos_sales if (p.get("date") or "").startswith(month)]
    month_cogs = round(sum(_num(p.get("consumed_qty")) * unit_cost(p.get("sku")) for p in month_cons), 2)
    month_gross = round(month_total - month_cogs, 2)
    month_margin = round(month_gross / month_total * 100, 1) if month_total else 0.0

    by_prod: dict[str, dict] = {}
    for s in day_sales:
        pid = s.get("product_id") or s.get("product_name") or "?"
        a = by_prod.setdefault(pid, {"name": s.get("product_name") or pid, "qty": 0.0, "revenue": 0.0})
        a["qty"] += _num(s.get("quantity"))
        a["revenue"] += _num(s.get("total_try"))
    for pid, a in by_prod.items():
        prod = next((p for p in products if p.get("product_id") == pid), None)
        recipe = data_store.parse_recipe(prod.get("recipe")) if prod else []
        a["cogs"] = round(sum(_num(r.get("qty")) * unit_cost(r.get("sku")) * a["qty"] for r in recipe), 2)
        a["profit"] = round(a["revenue"] - a["cogs"], 2)
        a["margin"] = round(a["profit"] / a["revenue"] * 100, 1) if a["revenue"] else 0.0
    top_products = sorted(by_prod.values(), key=lambda x: -x["revenue"])
    most_profitable = sorted(by_prod.values(), key=lambda x: -x["profit"])

    lookback = 14
    from_dt = (target - datetime.timedelta(days=lookback)).isoformat()
    consumed = {}
    for p in pos_sales:
        if from_dt <= (p.get("date") or "") <= date:
            consumed[p["sku"]] = consumed.get(p["sku"], 0.0) + _num(p.get("consumed_qty"))
    avg_cons = {sku: q / lookback for sku, q in consumed.items()}

    critical, upcoming = [], []
    for item in inventory:
        sku = item["sku"]
        cur = _num(item.get("current_stock"))
        thr = _num(item.get("critical_threshold"))
        avg = avg_cons.get(sku, 0.0)
        stock_days = round(cur / avg, 1) if avg > 0 else None
        rec = {
            "sku": sku,
            "name": item.get("name", sku),
            "unit": item.get("unit", "kg"),
            "current": cur,
            "threshold": thr,
            "avg_daily": round(avg, 3),
            "stock_days": stock_days,
        }
        if thr > 0 and cur < thr:
            critical.append(rec)
        elif stock_days is not None and 0 < stock_days < 3:
            upcoming.append(rec)
    critical.sort(key=lambda x: x["current"] / x["threshold"] if x["threshold"] else 1)
    upcoming.sort(key=lambda x: x["stock_days"])

    cost_inc = []
    purch_by_sku: dict[str, list] = {}
    for p in purchases:
        purch_by_sku.setdefault(p.get("sku"), []).append(p)
    for sku, lst in purch_by_sku.items():
        lst.sort(key=lambda x: x.get("date", ""))
        if len(lst) < 2:
            continue
        last, prev = lst[-1], lst[-2]
        prev_p = _num(prev.get("unit_price_try"))
        if prev_p <= 0:
            continue
        chg = round((_num(last.get("unit_price_try")) - prev_p) / prev_p * 100, 1)
        if chg >= 5:
            cost_inc.append({
                "sku": sku,
                "name": inv_by_sku.get(sku, {}).get("name", sku),
                "old": _num(prev.get("unit_price_try")),
                "new": _num(last.get("unit_price_try")),
                "pct": chg,
                "supplier": last.get("supplier"),
            })
    cost_inc.sort(key=lambda x: -x["pct"])

    scheduled_today = len({p.get("staff_id") for p in shift_plan if p.get("date") == date and p.get("shift")})
    personnel = {
        "count": len(staff),
        "scheduled_today": scheduled_today,
        "cost": None,
        "cost_ratio": None,
        "note": "Personel maaş/gider verisi sistemde tanımlı değil — bu yüzden personel maliyeti hesaplanamıyor.",
    }

    month_fin = finance.compute_monthly(month, data)
    definitive = bool(month_fin["definitive"])
    kpis = {
        "sales_total": sales_total,
        "sales_qty": sales_qty,
        "transactions": transactions,
        "avg_basket": avg_basket,
        "prev_day_sales": prev_total,
        "cogs": cogs,
        "gross_profit": gross,
        "gross_margin": gross_margin,
        "net_profit": month_fin["net_profit"] if definitive else None,
        "net_margin": month_fin["net_margin"] if definitive else None,
        "month_sales": month_total,
        "month_cogs": month_cogs,
        "month_gross_profit": month_gross,
        "month_gross_margin": month_margin,
    }

    return {
        "date": date,
        "kpis": kpis,
        "critical_stock": critical,
        "upcoming_stock": upcoming,
        "top_products": top_products,
        "most_profitable": most_profitable,
        "cost_increases": cost_inc,
        "personnel": personnel,
        "finance": month_fin,
    }


def generate_report_text(r: dict) -> str:
    """Kural tabanlı günlük rapor — Gemini yoksa veya hata verirse kullanılır."""
    k = r["kpis"]
    lines = ["📊 Günlük İşletme Raporu", ""]

    lines.append("💰 Finans")
    lines.append(f"Satış: {_fmt_try(k['sales_total'])}"
                 + (f" (önceki gün {_fmt_try(k['prev_day_sales'])})" if k["prev_day_sales"] else ""))
    lines.append(f"SMM: {_fmt_try(k['cogs'])}")
    lines.append(f"Brüt Kâr: {_fmt_try(k['gross_profit'])}")
    lines.append(f"Brüt Kâr Marjı: %{k['gross_margin']}")
    fin = r.get("finance") or {}
    if fin.get("definitive") and k.get("net_profit") is not None:
        lines.append(f"Net Kâr: {_fmt_try(k['net_profit'])} ({fin.get('period', '')} dönemi)")
        lines.append(f"Net Kâr Marjı: %{k['net_margin']}")
    else:
        missing = fin.get("missing_data") or []
        note = " — eksik: " + ", ".join(missing) if missing else ""
        lines.append(f"Net Kâr: Veri yok{note}")
        lines.append("Net Kâr Marjı: Veri yok")
    lines.append("")

    lines.append("📦 Stok")
    if r["critical_stock"]:
        lines.append("🔴 Kritik stoklar:")
        for c in r["critical_stock"]:
            day = f", tahmini {c['stock_days']} gün dayanır" if c["stock_days"] is not None else ""
            lines.append(f"• {c['name']}: {c['current']} {c['unit']} (kritik eşik {c['threshold']} {c['unit']}){day}")
    else:
        lines.append("🔴 Kritik stoklar: Bugün kritik eşiğin altında stok yok.")
    if r["upcoming_stock"]:
        lines.append("🟠 Yaklaşan stok problemleri:")
        for u in r["upcoming_stock"]:
            lines.append(f"• {u['name']}: mevcut tüketimle ~{u['stock_days']} gün içinde tükenebilir ({u['avg_daily']} {u['unit']}/gün)")
    else:
        lines.append("🟠 Yaklaşan stok problemleri: 3 gün içinde tükenmesi beklenen stok yok.")
    lines.append("")

    lines.append("📈 Satış")
    if r["top_products"]:
        top = r["top_products"][0]
        lines.append(f"En çok satan: {top['name']} ({top['qty']:g} adet, {_fmt_try(top['revenue'])})")
    if r["most_profitable"]:
        mp = r["most_profitable"][0]
        lines.append(f"En kârlı: {mp['name']} (tahmini {_fmt_try(mp['profit'])} brüt kâr, %{mp['margin']})")
    if len(r["top_products"]) >= 1:
        low = r["top_products"][-1]
        lines.append(f"En düşük performanslı: {low['name']} ({low['qty']:g} adet, {_fmt_try(low['revenue'])})")
    else:
        lines.append("En çok satan / En kârlı / En düşük performanslı: Bugün satış kaydı yok.")
    lines.append("")

    lines.append("👥 Personel")
    p = r["personnel"]
    fin = r.get("finance") or {}
    if fin.get("personnel_expense"):
        ratio = ""
        if fin.get("net_sales"):
            rato = round(fin["personnel_expense"] / fin["net_sales"] * 100, 1) if fin["net_sales"] else None
            ratio = f" (satışların %{rato})" if rato is not None else ""
        lines.append(f"Personel maliyeti ({fin.get('period', '')}): {_fmt_try(fin['personnel_expense'])}{ratio} — {fin.get('employees_active', 0)} aktif personel")
        lines.append("Personel maliyet oranı: Hesaplandı (yukarıda)")
    else:
        lines.append(f"Personel maliyeti: {p['note']}")
        lines.append("Personel maliyet oranı: Veri yok (ücret bilgisi girilmemiş)")
    lines.append("")

    lines.append("⚠️ Dikkat Edilmesi Gerekenler")
    alerts = []
    if r["critical_stock"]:
        alerts.append("🔴 Kritik stoklar sipariş listesine hemen eklenmeli.")
    if r["cost_increases"]:
        for c in r["cost_increases"][:3]:
            alerts.append(f"🟠 {c['name']} alış fiyatı son iki alımda %{c['pct']} arttı ({_fmt_try(c['old'])} → {_fmt_try(c['new'])}).")
    if not alerts:
        alerts.append("🟢 Bugün tespit edilen kritik risk yok.")
    for a in alerts:
        lines.append(a)
    lines.append("")

    lines.append("🤖 AI Önerileri")
    if r["critical_stock"]:
        lines.append("• Kritik eşiğin altındaki malzemeler için bugün sipariş ver; alternatif tedarikçi fiyatlarını karşılaştır (Satıcı Araştır ekranı).")
    if r["cost_increases"]:
        lines.append("• Fiyatı artan malzemelerde yeniden fiyatlandırma yapmayı değerlendir.")
    if not r["critical_stock"] and not r["cost_increases"]:
        lines.append("• Bugün için belirgin bir aksiyon gerekmiyor; satış ve marjı izlemeye devam et.")
    lines.append("")

    lines.append("🚨 Bugün Yapılması Gerekenler")
    todo = []
    if r["critical_stock"]:
        todo.append(f"🔴 {', '.join(c['name'] for c in r['critical_stock'])} için tedarikçi ara ve sipariş ver.")
    if r["cost_increases"]:
        todo.append(f"🟠 Maliyeti artan {r['cost_increases'][0]['name']} için tedarikçi teklifi al.")
    if k["sales_total"] == 0:
        todo.append("🟡 Bugün POS'tan satış kaydedilmemiş — günlük Z raporu boş görünüyor, veri girişini kontrol et.")
    if not todo:
        todo.append("🟢 Kritik aksiyon yok; rutin stok ve satış kontrolü yap.")
    for t in todo:
        lines.append(t)

    return "\n".join(lines)


def generate_ai_report(r: dict, api_key: str) -> str:
    """Hesaplanan KPI'ları Gemini'ye gönderir ve günlük rapor metni üretir."""
    payload_text = json.dumps(r, ensure_ascii=False, default=str)
    prompt = f"""{SYSTEM_PROMPT}

Aşağıda bugünün gerçek verisinden hesaplanmış işletme göstergeleri JSON olarak verildi:
{payload_text}

Görev: Bu veriyi yukarıdaki 'GÜNLÜK RAPOR FORMATI' başlıklarıyla birebir kullanarak günlük işletme raporu üret. Eksik verileri (net kâr, personel maliyeti gibi) 'Veri yok' diyerek açıkça belirt, uydurma. Kısa, net, aksiyon odaklı, bol emoji."""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={api_key}"
    payload = {"contents": [{"parts": [{"text": prompt}]}]}
    headers = {"Content-Type": "application/json"}
    response = requests.post(url, headers=headers, json=payload, timeout=20)
    res_data = response.json()
    if response.status_code == 200 and "candidates" in res_data:
        text = res_data["candidates"][0]["content"]["parts"][0]["text"]
        if text and text.strip():
            return text.strip()
    raise RuntimeError("Gemini yanıt üretemedi")
