"""Vardiya planlayıcı — mutfak personeli için dengeli sabah/akşam çizelgesi.

Personel izin günü (0=Pazartesi .. 6=Pazar) ve vardiya tercihi (sabahçı/akşamcı)
tercihlerini staff bölümünden okur, her çalışma gününe Sabah (12:00-20:00) veya
Akşam (16:00-24:00) vardiyası atar. Plan bir kez üretilip `shift_plan` bölümüne
kaydedilir; `view_plan` kayıtlı planı elle düzenleme sonrası da doğru şekilde
görüntüler.
"""

import datetime
import json
import math
from typing import Any

import data_store

DAY_NAMES_TR = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
SHIFTS = [
    {"key": "morning", "label": "Sabah (Açılış)", "hours": "12:00 - 20:00", "icon": "☀"},
    {"key": "evening", "label": "Akşam (Kapanış)", "hours": "16:00 - 24:00", "icon": "☾"},
]


def parse_day_preferences(raw: Any) -> dict[int, str]:
    """Gün bazlı vardiya isteklerini ayrıştırır (hafta içi → 'morning'|'evening').

    Hem '{"2":"morning"}' JSON dizisi hem de dict kabul edilir; boş değerler
    boş sözlüğe çevrilir. Sadece geçerli 'morning'/'evening' değerleri tutulur.
    """
    if isinstance(raw, dict):
        data: dict[str, Any] = {str(k): v for k, v in raw.items()}
    elif isinstance(raw, str):
        if not raw.strip():
            return {}
        try:
            parsed = json.loads(raw)
        except (ValueError, TypeError):
            return {}
        if not isinstance(parsed, dict):
            return {}
        data = {str(k): v for k, v in parsed.items()}
    else:
        return {}
    out: dict[int, str] = {}
    for k, v in data.items():
        try:
            weekday = int(k)
        except (TypeError, ValueError):
            continue
        if weekday < 0 or weekday > 6:
            continue
        if isinstance(v, str) and v.strip().lower() in ("morning", "evening"):
            out[weekday] = v.strip().lower()
    return out


def next_week_start(reference: datetime.date | None = None) -> datetime.date:
    """Referans tarihini takip eden ilk Pazartesi'yi döndürür."""
    ref = reference or datetime.date.today()
    days_until_monday = (0 - ref.weekday()) % 7
    if days_until_monday == 0:
        days_until_monday = 7
    return ref + datetime.timedelta(days=days_until_monday)


def parse_week_start(value: str | None) -> datetime.date:
    if value:
        try:
            return datetime.date.fromisoformat(value)
        except ValueError:
            pass
    return next_week_start()


def parse_off_days(raw: Any) -> set[int]:
    """'preferred_off_days' değerini hafta içi numaraları kümesine çevirir (0=Pazartesi)."""
    if raw is None:
        return set()
    if isinstance(raw, (list, tuple)):
        out: set[int] = set()
        for x in raw:
            try:
                out.add(int(x))
            except (TypeError, ValueError):
                pass
        return out
    if isinstance(raw, str):
        out = set()
        for part in raw.replace(";", ",").split(","):
            part = part.strip()
            if not part:
                continue
            try:
                out.add(int(part))
            except ValueError:
                pass
        return out
    try:
        return {int(raw)}
    except (TypeError, ValueError):
        return set()


def _target_morning(preference: str | None, working_days: int) -> int:
    """Vardiya tercihine göre haftalık hedef sabah sayısı.

    - sabahçı → çalışma günlerinin ~2/3'ü sabah
    - akşamcı → ~1/3'ü sabah
    - fark etmez → yarısı sabah (tam denge)
    """
    pref = (preference or "").strip().lower()
    if pref == "morning":
        return math.ceil(working_days * 2 / 3)
    if pref == "evening":
        return math.floor(working_days / 3)
    return math.ceil(working_days / 2)


def _repair_balance(plan: list[dict[str, Any]], employees: list[dict[str, Any]]) -> None:
    """Greedy çözümdeki sabah/akşam fazlalıklarını aynı gün içinde takas ederek düzeltir.

    Her takas, bir personelin sabah sayısını 1 azaltıp başka birinin sabah
    sayısını 1 artırır; böylece herkes hedef sabah sayısına (tercih + çalışma
    günleri bazlı) yaklaşır.
    """
    by_id = {e["staff_id"]: e for e in employees}

    for _ in range(len(employees) * 7):
        over = [e for e in employees if e["morning_count"] > e["target_morning"]]
        under = [e for e in employees if e["morning_count"] < e["target_morning"]]
        if not over or not under:
            return
        swapped = False
        for oe in over:
            oe_plan = [p for p in plan if p["shift"] == "morning" and p["staff_id"] == oe["staff_id"]]
            for p in oe_plan:
                q = next(
                    (
                        x
                        for x in plan
                        if x["shift"] == "evening"
                        and x["date"] == p["date"]
                        and x["staff_id"] in {u["staff_id"] for u in under}
                    ),
                    None,
                )
                if not q:
                    continue
                ue = by_id[q["staff_id"]]
                # Gün bazlı istekleri ihlal edecek takasları atla: oe o gün sabah
                # istiyorsa sabahı bırakamaz, ue o gün akşam istiyorsa akşamı alamaz.
                oe_day_pref = oe["day_preferences"].get(p["weekday"])
                ue_day_pref = ue["day_preferences"].get(p["weekday"])
                if oe_day_pref == "morning" or ue_day_pref == "evening":
                    continue
                q["staff_id"], p["staff_id"] = p["staff_id"], q["staff_id"]
                q["name"], p["name"] = p["name"], q["name"]
                q["role"], p["role"] = p["role"], q["role"]
                oe["morning_count"] -= 1
                oe["evening_count"] += 1
                ue["morning_count"] += 1
                ue["evening_count"] -= 1
                swapped = True
                break
            if swapped:
                break
        if not swapped:
            return


def build_shift_plan(
    week_start: str | None = None,
    staff: list[dict[str, Any]] | None = None,
    min_per_shift: int = 2,
) -> dict[str, Any]:
    """Yeni bir haftalık vardiya planı üretir ve tam görünümle döndürür.

    Her gün müsait personel önce sabah ihtiyacı en yüksek olanlar olacak
    şekilde sıralanır, kabaca yarısı sabah yarısı akşama atanır; ardından
    takas onarımı ile herkes kendi tercih hedefine yaklaşır.
    """
    start = parse_week_start(week_start)
    min_per_shift = max(1, int(min_per_shift))

    if staff is None:
        staff = data_store.get_section("staff")

    employees: list[dict[str, Any]] = []
    for s in staff:
        name = (s.get("name") or "").strip()
        if not name:
            continue
        employees.append(
            {
                "staff_id": s.get("staff_id") or f"stf-{len(employees) + 1}",
                "name": name,
                "role": s.get("role", ""),
                "preference": "any",
                "off_days": parse_off_days(s.get("preferred_off_days")),
                "day_preferences": parse_day_preferences(s.get("day_preferences")),
                "requests": (s.get("requests") or "").strip(),
            }
        )

    days = [start + datetime.timedelta(days=i) for i in range(7)]
    for e in employees:
        e["working_days"] = [d for d in range(7) if d not in e["off_days"]]
        e["target_morning"] = _target_morning(e["preference"], len(e["working_days"]))
        e["morning_count"] = 0
        e["evening_count"] = 0

    plan: list[dict[str, Any]] = []
    for day_idx, day in enumerate(days):
        available = [e for e in employees if day_idx not in e["off_days"]]
        # Gün bazlı istekler önce gelir: o gün sabah isteyen en öne, akşam
        # isteyen en sona; kalan denge (hedef sabah sayısına uzaklık) ile
        # çözülür.
        available.sort(
            key=lambda e: (
                _day_affinity(e, day_idx),
                e["morning_count"] - e["target_morning"],
                e["name"],
            )
        )
        split_at = len(available) // 2
        if len(available) % 2 == 1 and day_idx % 2 == 0:
            split_at += 1
        groups = [("morning", available[:split_at]), ("evening", available[split_at:])]

        for shift_key, group in groups:
            meta = next(sh for sh in SHIFTS if sh["key"] == shift_key)
            for e in group:
                if shift_key == "morning":
                    e["morning_count"] += 1
                else:
                    e["evening_count"] += 1
                plan.append(
                    {
                        "week_start": start.isoformat(),
                        "date": day.isoformat(),
                        "weekday": day_idx,
                        "day_name": DAY_NAMES_TR[day_idx],
                        "shift": shift_key,
                        "shift_label": meta["label"],
                        "hours": meta["hours"],
                        "icon": meta["icon"],
                        "staff_id": e["staff_id"],
                        "name": e["name"],
                        "role": e["role"],
                        "preference": e["preference"],
                        "min_per_shift": min_per_shift,
                    }
                )

    _repair_balance(plan, employees)
    return view_plan(plan)


def _day_affinity(employee: dict[str, Any], day_idx: int) -> int:
    """O günkü vardiya isteğine göre sıralama puanı (−1=öne sabah, +1=sonda akşam)."""
    pref = employee["day_preferences"].get(day_idx)
    if pref == "morning":
        return -1
    if pref == "evening":
        return 1
    return 0


def view_plan(plan_rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Kayıtlı vardiya planı satırlarından tam görünümü üretir.

    Görünüm (summary, warnings, days) plan satırlarından hesaplanır, böylece
    elle düzenlemeler GET'te kaybolmaz. Personel listesi staff bölümünden gelir;
    plana henüz girmemiş personel de matriste görünür (boş hücrelerle).
    """
    if not plan_rows:
        return {
            "week_start": None,
            "week_end": None,
            "days": [],
            "min_per_shift": 2,
            "shifts": SHIFTS,
            "plan": [],
            "summary": [],
            "warnings": [],
        }

    start = datetime.date.fromisoformat(plan_rows[0]["week_start"])
    min_per_shift = int(plan_rows[0].get("min_per_shift", 2))
    staff = data_store.get_section("staff")
    staff_by_id = {s.get("staff_id"): s for s in staff}

    by_emp: dict[str, list[dict[str, Any]]] = {}
    for p in plan_rows:
        by_emp.setdefault(p["staff_id"], []).append(p)

    days = [
        {"date": (start + datetime.timedelta(days=i)).isoformat(), "weekday": i, "day_name": DAY_NAMES_TR[i]}
        for i in range(7)
    ]

    summary: list[dict[str, Any]] = []
    for s in staff:
        sid = s.get("staff_id")
        if not sid or not (s.get("name") or "").strip():
            continue
        rows = by_emp.get(sid, [])
        morning = sum(1 for p in rows if p["shift"] == "morning")
        evening = sum(1 for p in rows if p["shift"] == "evening")
        off_days = sorted(parse_off_days(s.get("preferred_off_days")))
        day_preferences = parse_day_preferences(s.get("day_preferences"))
        summary.append(
            {
                "staff_id": sid,
                "name": s["name"],
                "role": s.get("role", ""),
                "preference": "any",
                "working_days": len(rows),
                "off_days": [DAY_NAMES_TR[d] for d in off_days],
                "morning": morning,
                "evening": evening,
                "imbalance": abs(morning - evening),
                "requests": (s.get("requests") or "").strip(),
                "day_preferences": day_preferences,
            }
        )

    warnings: list[str] = []
    for day_idx, day in enumerate(days):
        day_plan = [p for p in plan_rows if p["weekday"] == day_idx]
        short_date = f"{day['date'][8:10]}.{day['date'][5:7]}"
        for sh in SHIFTS:
            count = sum(1 for p in day_plan if p["shift"] == sh["key"])
            if count < min_per_shift:
                warnings.append(
                    f"{DAY_NAMES_TR[day_idx]} ({short_date}) {sh['label']} {sh['hours']}: "
                    f"yalnızca {count} personel (minimum {min_per_shift})"
                )

    return {
        "week_start": start.isoformat(),
        "week_end": (start + datetime.timedelta(days=6)).isoformat(),
        "days": days,
        "min_per_shift": min_per_shift,
        "shifts": SHIFTS,
        "plan": plan_rows,
        "summary": summary,
        "warnings": warnings,
    }
