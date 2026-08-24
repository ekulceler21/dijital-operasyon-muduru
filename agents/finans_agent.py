import datetime
import uuid

import requests

import data_store
import supplier_research

API_URL = "http://127.0.0.1:8000/api/v1/findings/submit"


def _current_price(data: dict, item: dict) -> float:
    """Malzemenin güncel birim fiyatı: son satın alma veya envanter maliyeti."""
    prices = [
        float(p["unit_price_try"])
        for p in data.get("purchase_history", [])
        if p.get("sku") == item["sku"] and p.get("unit_price_try") is not None
    ]
    if prices:
        return max(prices)
    return float(item.get("unit_cost_try", 0))


def run_finans_agent():
    print("💰 [Finans Agent] Tedarikçi fiyatları, çevredeki satıcılar ve maliyet analizi yapılıyor...")

    data = data_store.load_data()
    inventory = data.get("inventory", [])
    purchases = data.get("purchase_history", [])

    if not inventory:
        print("⚠️ [Finans Agent] Envanter verisi yok. Veri Yönetimi sayfasından malzeme ekleyin.")
        return

    submitted = 0
    for item in inventory:
        sku = item["sku"]
        current_price = _current_price(data, item)
        if current_price <= 0:
            continue

        name = item.get("name", sku)
        unit = item.get("unit", "kg")
        options: list[dict] = []

        # 1) Satın alma geçmişindeki alternatif tedarikçiler
        sku_purchases = sorted(
            [p for p in purchases if p["sku"] == sku],
            key=lambda x: str(x.get("date", "")),
        )
        if len(sku_purchases) >= 2:
            main_supplier = sku_purchases[-1]["supplier"]
            for p in sku_purchases:
                if p["supplier"] != main_supplier:
                    price = float(p.get("unit_price_try", 0))
                    if 0 < price < current_price:
                        options.append(
                            {
                                "price": price,
                                "name": p["supplier"],
                                "source": "purchase_history",
                                "source_label": "Satın alma geçmişi",
                                "rating": None,
                                "address": None,
                            }
                        )

        # 2) Satıcı kataloğu (Google Maps araştırması veya manuel)
        catalog = data_store.get_suppliers_for_sku(sku)
        if not catalog:
            # Malzeme için çevredeki satıcıları araştır ve kataloğa kaydet
            print(f"🔍 [Finans Agent] {name} için çevredeki satıcılar araştırılıyor...")
            candidates = supplier_research.research_material(
                sku, name, item.get("category", "genel"), unit
            )
            if candidates:
                catalog = data_store.upsert_supplier_catalog(sku, candidates)

        for s in catalog:
            price = float(s.get("unit_price_try", 0))
            if 0 < price < current_price:
                source_label = (
                    "Google Maps araştırması" if s.get("source") == "google_maps" else "Simülasyon araştırması"
                    if s.get("source") == "simulation"
                    else "Satıcı kataloğu"
                )
                options.append(
                    {
                        "price": price,
                        "name": s.get("name", "?"),
                        "source": s.get("source", "catalog"),
                        "source_label": source_label,
                        "rating": s.get("rating"),
                        "address": s.get("address"),
                        "distance_km": s.get("distance_km"),
                    }
                )

        if not options:
            print(f"ℹ️ [Finans Agent] {name}: daha ucuz satıcı bulunamadı.")
            continue

        best = min(options, key=lambda o: o["price"])
        savings_pct = round(((current_price - best["price"]) / current_price) * 100, 1)

        finding_id = f"fnd-fin-{uuid.uuid4().hex[:6]}"
        evidence = [
            {"field": "current_price", "value": current_price, "currency": "TRY", "unit": unit},
            {
                "field": "alternative_price",
                "value": best["price"],
                "currency": "TRY",
                "unit": unit,
            },
            {"field": "found_via", "value": best["source_label"]},
        ]
        if best.get("rating"):
            evidence.append({"field": "supplier_rating", "value": best["rating"], "unit": "stars"})
        if best.get("address"):
            evidence.append({"field": "supplier_address", "value": best["address"]})

        payload = {
            "finding_id": finding_id,
            "source_agent": "finans_agent",
            "created_at": datetime.datetime.utcnow().isoformat() + "Z",
            "category": "SUPPLIER_OPTIMIZATION",
            "confidence": 0.92,
            "estimated_impact": {
                "metric": "COST_SAVINGS",
                "value": savings_pct,
                "unit": "PERCENT",
            },
            "root_entity": {
                "type": "SUPPLIER_COMPARISON",
                "id": f"SUP-{sku}",
                "name": f"{name} Tedarikçileri",
            },
            "evidence": evidence,
            "recommended_actions": [
                {
                    "action_type": "SWITCH_SUPPLIER",
                    "target_supplier": best["name"],
                    "estimated_discount": f"{savings_pct}%",
                }
            ],
            "payload": {
                "alt_supplier": best["name"],
                "price_per_unit": best["price"],
                "research_source": best["source"],
            },
        }

        try:
            res = requests.post(API_URL, json=payload, timeout=10)
            print(f"✅ [Finans Agent] {name} -> {res.json().get('message')}")
            submitted += 1
        except Exception as e:
            print(f"❌ [Finans Agent] Bağlantı Hatası: {e}")

    if submitted == 0:
        print("ℹ️ [Finans Agent] Tedarikçi optimizasyonu fırsatı bulunamadı.")


if __name__ == "__main__":
    run_finans_agent()
