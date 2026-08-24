import datetime
import uuid

import requests

import data_store

API_URL = "http://127.0.0.1:8000/api/v1/findings/submit"


def run_stok_agent():
    print("📦 [Stok Agent] Depo ve envanter seviyeleri kontrol ediliyor...")

    inventory = data_store.get_section("inventory")
    sales = data_store.get_section("pos_sales")

    if not inventory:
        print("⚠️ [Stok Agent] Envanter verisi yok. Veri Yönetimi sayfasından stok ekleyin.")
        return

    submitted = 0
    for item in inventory:
        sku = item["sku"]
        current_stock = float(item.get("current_stock", 0))
        threshold = float(item.get("critical_threshold", 5.0))

        item_sales = [s for s in sales if s.get("sku") == sku]
        avg_daily = (
            sum(float(s.get("consumed_qty", 0)) for s in item_sales[-7:]) / len(item_sales[-7:])
            if item_sales
            else 0
        )

        if current_stock >= threshold:
            continue

        finding_id = f"fnd-stk-{uuid.uuid4().hex[:6]}"
        payload = {
            "finding_id": finding_id,
            "source_agent": "stok_agent",
            "created_at": datetime.datetime.utcnow().isoformat() + "Z",
            "category": "INVENTORY_CRITICAL",
            "confidence": 0.98,
            "estimated_impact": {
                "metric": "POTENTIAL_REVENUE_LOSS",
                "value": round(avg_daily * float(item.get("unit_cost_try", 0)) * 3, 2),
                "currency": "TRY",
            },
            "root_entity": {
                "type": "SKU",
                "id": sku,
                "name": item.get("name", sku),
            },
            "evidence": [
                {"field": "current_stock", "value": current_stock, "unit": item.get("unit", "kg")},
                {"field": "critical_threshold", "value": threshold, "unit": item.get("unit", "kg")},
                {"field": "avg_daily_consumption", "value": round(avg_daily, 1), "unit": item.get("unit", "kg")},
            ],
            "recommended_actions": [
                {
                    "action_type": "PURCHASE_ORDER",
                    "target_entity": sku,
                    "suggested_quantity": float(item.get("min_reorder_qty", 25)),
                    "unit": item.get("unit", "kg"),
                }
            ],
            "payload": {
                "urgency": "HIGH",
                "stock_out_estimated_hours": round((current_stock / avg_daily) * 24, 1) if avg_daily > 0 else 999,
            },
        }

        try:
            res = requests.post(API_URL, json=payload, timeout=10)
            print(f"✅ [Stok Agent] {item.get('name')} -> {res.json().get('message')}")
            submitted += 1
        except Exception as e:
            print(f"❌ [Stok Agent] Bağlantı Hatası: {e}")

    if submitted == 0:
        print("ℹ️ [Stok Agent] Kritik stok bulunamadı — tüm seviyeler normal.")


if __name__ == "__main__":
    run_stok_agent()
