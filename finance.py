"""Manuel muhasebe ve gider veri girişi — finansal hesaplama motoru.

İşletme sahibi personel, sabit/değişken/diğer gider, gelir ve borç verilerini
girer; sistem deterministik olarak aylık finansal tabloyu (net satış, SMM,
brüt kâr, faaliyet giderleri, faaliyet kârı, net kâr) hesaplar. Hesaplama
backend'de yapılır, LLM yalnızca hesaplanan sonuçları yorumlar. Eksik veri
asla sıfır kabul edilmez; 'kesin net kâr' yalnızca tüm kalemler girildiğinde
gösterilir.
"""

import datetime
import json
import uuid
from typing import Any

import requests

import data_store

BUSINESS_ID = "biz-default"

FINANCE_SECTIONS = (
    "employees",
    "fixed_expenses",
    "variable_expenses",
    "expenses",
    "revenues",
    "debts",
)

PERIOD_MONTHS = {
    "aylık": 1,
    "3 aylık": 3,
    "6 aylık": 6,
    "yıllık": 12,
    "tek seferlik": None,
}

EMPLOYEE_POSITIONS = [
    "Aşçıbaşı",
    "Izgara Ustası",
    "Aşçı",
    "Yardımcı Aşçı",
    "Garson",
    "Servis Elemanı",
    "Bulaşık / Hazırlık",
    "Kasiyer",
    "Diğer",
]

WORK_TYPES = ["Tam Zamanlı", "Yarı Zamanlı", "Part Time", "Sezonluk"]

FIXED_EXPENSE_CATEGORIES = [
    "Kira",
    "İnternet",
    "Muhasebe",
    "Sigorta",
    "Yazılım",
    "Güvenlik",
    "Temizlik",
    "Diğer",
]

VARIABLE_EXPENSE_CATEGORIES = [
    "Elektrik",
    "Su",
    "Doğalgaz",
    "Reklam",
    "Pazarlama",
    "Ambalaj",
    "Nakliye",
    "Komisyon",
    "Bakım",
    "Tamir",
    "Diğer",
]

OTHER_EXPENSE_CATEGORIES = [
    "Bakım",
    "Tamir",
    "Komisyon",
    "Kargo",
    "Temizlik",
    "Sigorta",
    "Yazılım",
    "Reklam",
    "Danışmanlık",
    "Diğer",
]

REVENUE_TYPES = [
    "Diğer Gelir",
    "Online Satış",
    "Kira Geliri",
    "Otel / Rezervasyon",
    "İade / Komisyon Düzeltmesi",
    "Diğer",
]

DEBT_TYPES = [
    "Tedarikçi borcu",
    "Kredi",
    "Vergi",
    "Maaş borcu",
    "Kira borcu",
    "Diğer",
]

DEBT_STATUSES = ["Ödenmedi", "Ödendi", "Kısmen Ödendi", "Ertelendi"]


def _now() -> str:
    return datetime.datetime.now().isoformat(timespec="seconds")


def _new_id() -> str:
    return uuid.uuid4().hex[:12]


def _num(v) -> float:
    try:
        return float(v) if v is not None else 0.0
    except (TypeError, ValueError):
        return 0.0


def _num_opt(v):
    try:
        f = float(v)
        return f if f == f else None
    except (TypeError, ValueError):
        return None


def _validate_date(value: str) -> str:
    try:
        datetime.date.fromisoformat(str(value)[:10])
        return str(value)[:10]
    except (ValueError, TypeError):
        raise ValueError(f"Geçersiz tarih: {value}")


def _first_day(month: str) -> datetime.date:
    return datetime.date.fromisoformat(month + "-01")


def _last_day(month: str) -> datetime.date:
    d = _first_day(month)
    nxt = d.replace(day=28) + datetime.timedelta(days=4)
    return nxt - datetime.timedelta(days=nxt.day)


def _month_shift(month: str, delta: int) -> str:
    d = _first_day(month)
    y = d.year + (d.month - 1 + delta) // 12
    m = (d.month - 1 + delta) % 12 + 1
    return f"{y:04d}-{m:02d}"


def get_rows(section: str) -> list[dict[str, Any]]:
    if section not in FINANCE_SECTIONS:
        raise KeyError(f"Bilinmeyen finans bölümü: {section}")
    return [r for r in data_store.load_data().get(section, []) if r.get("business_id", BUSINESS_ID) == BUSINESS_ID]


def _set_meta(row: dict[str, Any], created: bool = True) -> dict[str, Any]:
    row["business_id"] = BUSINESS_ID
    row["id"] = row.get("id") or _new_id()
    now = _now()
    if created:
        row["created_at"] = now
    row["updated_at"] = now
    return row


def _normalize(section: str, row: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    base = {"id", "business_id", "created_at", "updated_at"}
    for key, val in row.items():
        if key in base:
            continue
        if isinstance(val, str):
            val = val.strip()
        if key.endswith("_try") or key == "amount_try":
            out[key] = _num_opt(val)
        elif key in ("date", "hire_date", "start_date", "end_date", "due_date"):
            out[key] = _validate_date(val) if val else ""
        else:
            out[key] = val
    return out


def _warn_anomalous(amount: float | None, label: str) -> list[str]:
    if amount is None:
        return []
    if amount > 100_000_000:
        return [f"⚠️ '{label}' tutarı çok büyük görünüyor ({amount:,.0f} ₺) — doğru olduğundan emin olun."]
    return []


def _amount_errors(section: str, row: dict[str, Any], is_edit: bool) -> list[str]:
    errors: list[str] = []
    amount_key = "amount_try"
    if section == "employees":
        amount_key = "employer_cost_try"
    amount = row.get(amount_key)
    if amount is None or _num(amount) <= 0:
        errors.append("Tutar sıfırdan büyük pozitif bir sayı olmalı")
    return errors


def validate_and_normalize(section: str, row: dict[str, Any], existing_index: int | None = None):
    """Finans kaydını doğrular, normalize eder; (kayıt, hatalar, uyarılar) döner.

    Negatif/boş değerler, geçersiz tarihler ve aynı kaydın mükerrer girişi reddedilir;
    anormal büyük tutarlar uyarı olarak döner.
    """
    errors: list[str] = []
    warnings: list[str] = []

    normalized = _normalize(section, row)

    required = {
        "employees": ["name", "hire_date"],
        "fixed_expenses": ["name", "amount_try"],
        "variable_expenses": ["name", "amount_try", "date"],
        "expenses": ["name", "amount_try", "date"],
        "revenues": ["amount_try", "date"],
        "debts": ["creditor", "amount_try", "due_date"],
    }
    for field in required.get(section, []):
        val = normalized.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            errors.append(f"{field} zorunludur")

    if section != "employees" or True:
        amount_key = "employer_cost_try" if section == "employees" else "amount_try"
        amount = normalized.get(amount_key)
        if amount is None or _num(amount) <= 0:
            errors.append("Tutar sıfırdan büyük pozitif bir sayı olmalı")
        warnings.extend(_warn_anomalous(amount, normalized.get("name") or section))

    if section == "employees":
        sal = normalized.get("net_salary_try")
        if sal is not None and _num(sal) < 0:
            errors.append("Net maaş negatif olamaz")

    if section in ("fixed_expenses", "variable_expenses", "expenses"):
        if normalized.get("name") is None or (isinstance(normalized.get("name"), str) and not normalized["name"].strip()):
            errors.append("Gider adı zorunludur")

    if section == "debts":
        if normalized.get("status") not in DEBT_STATUSES:
            normalized["status"] = "Ödenmedi"

    if errors:
        return None, errors, warnings

    records = get_rows(section)
    for i, rec in enumerate(records):
        if existing_index is not None and i == existing_index:
            continue
        if _is_duplicate(section, rec, normalized):
            errors.append("Aynı kayıt zaten mevcut (mükerrer giriş engellendi)")
            break

    if section == "revenues":
        dup_sale = _revenue_vs_pos_sales(normalized)
        if dup_sale:
            warnings.append(dup_sale)

    return normalized, errors, warnings


def _is_duplicate(section: str, existing: dict[str, Any], incoming: dict[str, Any]) -> bool:
    if section == "employees":
        return str(existing.get("name", "")).strip().lower() == str(incoming.get("name", "")).strip().lower()
    keys = ("name", "category", "amount_try", "date", "due_date", "creditor")
    return all(str(existing.get(k, "")).strip() == str(incoming.get(k, "")).strip() for k in keys)


def _revenue_vs_pos_sales(row: dict[str, Any]) -> str | None:
    date = row.get("date", "")
    data = data_store.load_data()
    day_sales = [s for s in data.get("sales", []) if s.get("date") == date]
    if day_sales:
        total = round(sum(_num(s.get("total_try")) for s in day_sales), 2)
        return (
            f"⚠️ {date} tarihinde POS'tan zaten {total:,.2f} ₺ satış kayıtlı. "
            "Manuel gelir eklerseniz aynı hasılat iki kez sayılabilir; emin değilseniz eklemeyin."
        )
    return None


def add_record(section: str, row: dict[str, Any]):
    normalized, errors, warnings = validate_and_normalize(section, row)
    if errors:
        raise ValueError("; ".join(errors))
    record = _set_meta(normalized, created=True)
    data = data_store.load_data()
    data.setdefault(section, []).append(record)
    data_store.save_data(data)
    return record, warnings


def update_record(section: str, index: int, row: dict[str, Any]):
    data = data_store.load_data()
    records = data.get(section, [])
    if index < 0 or index >= len(records) or records[index].get("business_id", BUSINESS_ID) != BUSINESS_ID:
        raise IndexError("Kayıt bulunamadı")
    normalized, errors, warnings = validate_and_normalize(section, row, existing_index=index)
    if errors:
        raise ValueError("; ".join(errors))
    prev = records[index]
    normalized["id"] = prev.get("id")
    normalized["created_at"] = prev.get("created_at")
    normalized["updated_at"] = _now()
    normalized["business_id"] = BUSINESS_ID
    records[index] = normalized
    data_store.save_data(data)
    return normalized, warnings


def delete_record(section: str, index: int) -> None:
    data = data_store.load_data()
    records = data.get(section, [])
    if index < 0 or index >= len(records) or records[index].get("business_id", BUSINESS_ID) != BUSINESS_ID:
        raise IndexError("Kayıt bulunamadı")
    del records[index]
    data_store.save_data(data)


def expense_categories() -> dict[str, list[str]]:
    """Sabit/değişken/diğer gider ve gelir/borç için kategori listeleri.
    Kullanıcının açtığı özel kategoriler dahil edilir."""
    data = data_store.load_data()
    used_other = sorted({e.get("category") for e in data.get("expenses", []) if e.get("category")})
    used_var = sorted({e.get("category") for e in data.get("variable_expenses", []) if e.get("category")})
    used_fixed = sorted({e.get("category") for e in data.get("fixed_expenses", []) if e.get("category")})
    return {
        "fixed": _uniq(FIXED_EXPENSE_CATEGORIES + used_fixed),
        "variable": _uniq(VARIABLE_EXPENSE_CATEGORIES + used_var),
        "other": _uniq(OTHER_EXPENSE_CATEGORIES + used_other),
        "positions": EMPLOYEE_POSITIONS,
        "work_types": WORK_TYPES,
        "revenue_types": REVENUE_TYPES,
        "debt_types": DEBT_TYPES,
        "debt_statuses": DEBT_STATUSES,
        "periods": list(PERIOD_MONTHS.keys()),
    }


def _uniq(seq: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for s in seq:
        if s and s not in seen:
            seen.add(s)
            out.append(s)
    return out


def _personnel_expense(month: str, employees: list[dict[str, Any]]) -> tuple[float, list[dict[str, Any]]]:
    end = _last_day(month)
    active = []
    for e in employees:
        if str(e.get("active", "evet")).lower() not in ("hayır", "no", "pasif"):
            if not e.get("hire_date") or _first_day_month(e.get("hire_date")) <= end:
                active.append(e)
    total = round(sum(_num(e.get("employer_cost_try")) for e in active), 2)
    return total, active


def _first_day_month(date_str: str) -> datetime.date:
    try:
        d = datetime.date.fromisoformat(str(date_str)[:10])
        return d.replace(day=1)
    except (ValueError, TypeError):
        return datetime.date(1900, 1, 1)


def _fixed_expense_monthly(month: str, fixed: list[dict[str, Any]]) -> tuple[float, list[dict[str, Any]]]:
    first = _first_day(month)
    last = _last_day(month)
    applicable = []
    for f in fixed:
        start = f.get("start_date")
        end = f.get("end_date")
        if start and start > last.isoformat():
            continue
        if end and end < first.isoformat():
            continue
        period = f.get("period", "aylık")
        if period == "tek seferlik":
            if start and start[:7] != month:
                continue
            amount = _num(f.get("amount_try"))
        else:
            months = PERIOD_MONTHS.get(period, 1) or 1
            amount = round(_num(f.get("amount_try")) / months, 2)
        applicable.append({**f, "_monthly_amount": amount})
    total = round(sum(a["_monthly_amount"] for a in applicable), 2)
    return total, applicable


def _month_expenses(section: str, month: str, records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    if section in ("fixed_expenses", "employees"):
        return records
    return [r for r in records if str(r.get("date", "")).startswith(month)]


def compute_monthly(month: str, data: dict[str, Any] | None = None) -> dict[str, Any]:
    """Belirtilen ay için deterministik finansal tablo hesaplar."""
    if data is None:
        data = data_store.load_data()
    biz = BUSINESS_ID
    sales = [s for s in data.get("sales", []) if s.get("business_id", biz) == biz and str(s.get("date", "")).startswith(month)]
    pos_sales = [p for p in data.get("pos_sales", []) if str(p.get("date", "")).startswith(month)]
    inventory = data.get("inventory", [])
    inv_by_sku = {i["sku"]: i for i in inventory}
    unit_cost = lambda sku: _num(inv_by_sku.get(sku, {}).get("unit_cost_try"))

    employees = [e for e in data.get("employees", []) if e.get("business_id", biz) == biz]
    fixed = [f for f in data.get("fixed_expenses", []) if f.get("business_id", biz) == biz]
    variable = [v for v in data.get("variable_expenses", []) if v.get("business_id", biz) == biz]
    expenses = [e for e in data.get("expenses", []) if e.get("business_id", biz) == biz]
    revenues = [r for r in data.get("revenues", []) if r.get("business_id", biz) == biz]
    debts = [d for d in data.get("debts", []) if d.get("business_id", biz) == biz]

    net_sales = round(sum(_num(s.get("total_try")) for s in sales), 2)
    cogs = round(sum(_num(p.get("consumed_qty")) * unit_cost(p.get("sku")) for p in pos_sales), 2)
    gross_profit = round(net_sales - cogs, 2)
    gross_margin = round(gross_profit / net_sales * 100, 1) if net_sales else None

    personnel_expense, active_employees = _personnel_expense(month, employees)
    fixed_expense, fixed_applicable = _fixed_expense_monthly(month, fixed)
    variable_applicable = [v for v in variable if str(v.get("date", "")).startswith(month)]
    variable_expense = round(sum(_num(v.get("amount_try")) for v in variable_applicable), 2)
    other_applicable = [e for e in expenses if str(e.get("date", "")).startswith(month)]
    other_expense = round(sum(_num(e.get("amount_try")) for e in other_applicable), 2)
    revenue_applicable = [r for r in revenues if str(r.get("date", "")).startswith(month)]
    other_revenue = round(sum(_num(r.get("amount_try")) for r in revenue_applicable), 2)

    total_revenue = round(net_sales + other_revenue, 2)
    total_operating = round(personnel_expense + fixed_expense + variable_expense, 2)
    operating_profit = round(gross_profit - total_operating, 2)
    net_profit = round(total_revenue - cogs - personnel_expense - fixed_expense - variable_expense - other_expense, 2)
    net_margin = round(net_profit / total_revenue * 100, 1) if total_revenue else None

    missing_data: list[str] = []
    if not sales:
        missing_data.append("Satış verisi")
    if not active_employees:
        missing_data.append("Personel giderleri")
    if not fixed_applicable:
        missing_data.append("Sabit giderler")
    if not variable_applicable:
        missing_data.append("Değişken giderler")
    if not other_applicable:
        missing_data.append("Diğer giderler")

    definitive = not missing_data
    debts_unpaid = [d for d in debts if d.get("status") != "Ödendi"]
    debts_total = round(sum(_num(d.get("amount_try")) for d in debts_unpaid), 2)

    return {
        "period": month,
        "net_sales": net_sales,
        "cogs": cogs,
        "gross_profit": gross_profit,
        "gross_margin": gross_margin,
        "other_revenue": other_revenue,
        "total_revenue": total_revenue,
        "personnel_expense": personnel_expense,
        "fixed_expenses": fixed_expense,
        "variable_expenses": variable_expense,
        "other_expenses": other_expense,
        "total_operating_expenses": total_operating,
        "operating_profit": operating_profit,
        "net_profit": net_profit,
        "net_margin": net_margin,
        "definitive": definitive,
        "missing_data": missing_data,
        "employees_active": len(active_employees),
        "unpaid_debts_total": debts_total,
        "unpaid_debts_count": len(debts_unpaid),
        "counts": {
            "sales": len(sales),
            "employees": len(employees),
            "fixed_expenses": len(fixed_applicable),
            "variable_expenses": len(variable_applicable),
            "other_expenses": len(other_applicable),
            "revenues": len(revenue_applicable),
            "debts": len(debts),
        },
    }


def compute_dashboard(month: str) -> dict[str, Any]:
    """Aylık tablo + önceki ayla karşılaştırma (yüzde değişimleri)."""
    current = compute_monthly(month)
    prev_month = _month_shift(month, -1)
    previous = compute_monthly(prev_month)

    def diff(cur, prev):
        if prev is None or prev == 0:
            return None
        if cur is None:
            return None
        return round((cur - prev) / abs(prev) * 100, 1)

    comparison = {
        "sales": diff(current["net_sales"], previous["net_sales"]),
        "cogs": diff(current["cogs"], previous["cogs"]),
        "gross_profit": diff(current["gross_profit"], previous["gross_profit"]),
        "personnel": diff(current["personnel_expense"], previous["personnel_expense"]),
        "fixed": diff(current["fixed_expenses"], previous["fixed_expenses"]),
        "variable": diff(current["variable_expenses"], previous["variable_expenses"]),
        "net_profit": diff(current["net_profit"], previous["net_profit"]),
    }

    return {
        "month": month,
        "current": current,
        "previous": previous,
        "comparison": comparison,
    }


def ai_payload(dashboard: dict[str, Any]) -> dict[str, Any]:
    """AI yorumlama için hesaplanmış verilerin özeti (matematik AI'ya bırakılmaz)."""
    cur = dashboard["current"]
    prev = dashboard["previous"]
    return {
        "period": cur["period"],
        "sales": cur["net_sales"],
        "cogs": cur["cogs"],
        "gross_profit": cur["gross_profit"],
        "gross_margin": cur["gross_margin"],
        "other_revenue": cur["other_revenue"],
        "personnel_expense": cur["personnel_expense"],
        "fixed_expenses": cur["fixed_expenses"],
        "variable_expenses": cur["variable_expenses"],
        "other_expenses": cur["other_expenses"],
        "total_operating_expenses": cur["total_operating_expenses"],
        "operating_profit": cur["operating_profit"],
        "net_profit": cur["net_profit"],
        "net_margin": cur["net_margin"],
        "definitive": cur["definitive"],
        "missing_data": cur["missing_data"],
        "unpaid_debts_total": cur["unpaid_debts_total"],
        "unpaid_debts_count": cur["unpaid_debts_count"],
        "previous_period": {
            "sales": prev["net_sales"],
            "cogs": prev["cogs"],
            "gross_profit": prev["gross_profit"],
            "personnel_expense": prev["personnel_expense"],
            "fixed_expenses": prev["fixed_expenses"],
            "variable_expenses": prev["variable_expenses"],
            "net_profit": prev["net_profit"],
        },
        "comparison": dashboard["comparison"],
    }


FINANCE_SYSTEM_PROMPT = """Sen bir restoran işletmesinin dijital finans müdürüsün.

Sana gönderilen veri İşletme sahibinin girdiği gerçek finansal kayıtlardan BACKEND tarafından hesaplanmıştır. ASLA kendin matematik hesaplama; verilen hesaplanmış değerleri ve yüzde değişimlerini kullan.

Görevin:
1. NE OLDU: Dönemin finansal performansını özetle (satış, SMM, brüt kâr, personel/sabit/değişken gider, net kâr ve marj).
2. NEDEN OLDU: Önceki dönem karşılaştırmasından değişimin ana nedenlerini tespit et (ör. "Net kâr X TL düştü: 1. SMM arttı, 2. Personel giderleri arttı, 3. Elektrik arttı, 4. Satışlar azaldı").
3. NE YAPMALI: Öncelikli aksiyon önerileri ver.

KURALLAR:
- Veri uydurma; sana verilmeyen hiçbir değeri gerçekmiş gibi sunma.
- Eksik veri (missing_data) varsa açıkça belirt ve kullanıcıdan bu veriyi girmesini iste. Eksik veri ile hesaplanan net kârı "kesin" olarak sunma, "tam net kâr değil" diye not düş.
- Yalnızca hesaplanmış değerleri kullan; yüzdeleri verilen comparison'dan oku.
- Kısa, net, aksiyon odaklı, bol emoji. Karmaşık markdown (yıldız, alt çizgi) kullanma.
- Patronun anlayacağı dilden konuş; "brüt marj %31 düştü" yerine "her 100 TL satıştan cebinizde kalan tutar azaldı" gibi ifadeler kullan."""


def generate_ai_commentary(payload: dict[str, Any], api_key: str) -> str:
    body = json.dumps(payload, ensure_ascii=False, default=str)
    prompt = f"""{FINANCE_SYSTEM_PROMPT}

Aşağıda {payload.get('period')} döneminin backend'de hesaplanmış finansal verisi var:
{body}

Bu veriyi analiz ederek işletme sahibi için dönem finansal raporunu üret. Başlık: 📊 Dönem Finansal Raporu"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={api_key}"
    headers = {"Content-Type": "application/json"}
    payload_obj = {"contents": [{"parts": [{"text": prompt}]}]}
    response = requests.post(url, headers=headers, json=payload_obj, timeout=30)
    res_data = response.json()
    if response.status_code == 200 and "candidates" in res_data:
        text = res_data["candidates"][0]["content"]["parts"][0]["text"]
        if text and text.strip():
            return text.strip()
    raise RuntimeError("Gemini finans yorumu üretemedi")


def generate_rule_commentary(dashboard: dict[str, Any]) -> str:
    """AI kapalıysa veya hata olursa kural tabanlı finans yorumu."""
    cur = dashboard["current"]
    prev = dashboard["previous"]
    cmp = dashboard["comparison"]
    month_label = cur["period"]

    def pct(p):
        return "Veri yok" if p is None else f"%{p:+.1f}"

    lines = [f"📊 Dönem Finansal Raporu — {month_label}", ""]
    lines.append("💰 Özet")
    lines.append(f"Net Satış: ₺{cur['net_sales']:,.2f} ({pct(cmp['sales'])} önceki aya göre)")
    lines.append(f"SMM: ₺{cur['cogs']:,.2f} ({pct(cmp['cogs'])})")
    lines.append(f"Brüt Kâr: ₺{cur['gross_profit']:,.2f} ({pct(cmp['gross_profit'])})")
    lines.append(f"Brüt Kâr Marjı: {'%' + str(cur['gross_margin']) if cur['gross_margin'] is not None else 'Veri yok'}")
    lines.append(f"Personel Gideri: ₺{cur['personnel_expense']:,.2f} ({pct(cmp['personnel'])})")
    lines.append(f"Sabit Gider: ₺{cur['fixed_expenses']:,.2f} ({pct(cmp['fixed'])})")
    lines.append(f"Değişken Gider: ₺{cur['variable_expenses']:,.2f} ({pct(cmp['variable'])})")
    lines.append("")
    lines.append("📉 Kârlılık")
    if cur["definitive"]:
        lines.append(f"Faaliyet Kârı: ₺{cur['operating_profit']:,.2f}")
        lines.append(f"Net Kâr: ₺{cur['net_profit']:,.2f} ({pct(cmp['net_profit'])})")
        lines.append(f"Net Kâr Marjı: %{cur['net_margin']}")
    else:
        lines.append("Faaliyet Kârı: Veri eksik olduğu için güvenilir hesaplanamadı")
        lines.append("Net Kâr: Veri eksik olduğu için 'kesin net kâr' gösterilmiyor")
        lines.append(f"🟡 Eksik finansal bilgiler: {', '.join(cur['missing_data'])}")
        lines.append("Bu bilgileri Finans > Giderler bölümünden ekleyebilirsiniz.")
    lines.append("")
    lines.append("⚠️ Değişim Analizi (önceki aya göre)")
    deltas = []
    if cmp["sales"] is not None and cmp["sales"] < 0:
        deltas.append(f"Satışlar %{abs(cmp['sales']):.1f} azaldı")
    if cmp["cogs"] is not None and cmp["cogs"] > 0:
        deltas.append(f"SMM %{cmp['cogs']:.1f} arttı")
    if cmp["personnel"] is not None and cmp["personnel"] > 0:
        deltas.append(f"Personel giderleri %{cmp['personnel']:.1f} arttı")
    if cmp["fixed"] is not None and cmp["fixed"] > 0:
        deltas.append(f"Sabit giderler %{cmp['fixed']:.1f} arttı")
    if cmp["variable"] is not None and cmp["variable"] > 0:
        deltas.append(f"Değişken giderler %{cmp['variable']:.1f} arttı")
    if cmp["net_profit"] is not None and cmp["net_profit"] < 0:
        deltas.append(f"Net kâr %{abs(cmp['net_profit']):.1f} düştü")
    if deltas:
        lines.append("🔴 Dikkat çeken kalemler:")
        for d in deltas:
            lines.append(f"• {d}")
    else:
        lines.append("🟢 Önceki aya göre belirgin bir kötüleşme tespit edilmedi.")
    lines.append("")
    lines.append("🤖 Önerilen Aksiyonlar")
    actions = []
    if cmp["personnel"] is not None and cmp["personnel"] > 5:
        actions.append("Personel maliyetindeki artışın nedenini kontrol edin; vardiyaları satış yoğunluğuna göre yeniden değerlendirin.")
    if cmp["variable"] is not None and cmp["variable"] > 5:
        actions.append("Elektrik, su ve diğer değişken giderlerdeki artışı tüketim bazında kontrol edin.")
    if cmp["cogs"] is not None and cmp["cogs"] > 5:
        actions.append("SMM artışında en büyük paya sahip ürün/malzemeleri inceleyin; tedarikçi fiyatlarını karşılaştırın.")
    if cmp["sales"] is not None and cmp["sales"] < 0:
        actions.append("Satış düşüşünün nedenini araştırın (menü, kampanya, müşteri memnuniyeti).")
    if cur["unpaid_debts_count"]:
        actions.append(f"Ödenmemiş {cur['unpaid_debts_count']} borç kaydı var (toplam ₺{cur['unpaid_debts_total']:,.2f}) — nakit akışı planını gözden geçirin.")
    if not actions:
        actions.append("Belirgin bir aksiyon gerekmiyor; kârlılığı ve giderleri izlemeye devam edin.")
    for a in actions:
        lines.append(f"• {a}")
    return "\n".join(lines)
