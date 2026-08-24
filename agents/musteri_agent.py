import datetime
import uuid

import requests

import data_store

API_URL = "http://127.0.0.1:8000/api/v1/findings/submit"


def run_musteri_agent():
    print("⭐ [Müşteri Agent] Son müşteri geri bildirimleri ve puanlar taranıyor...")

    feedback = data_store.get_section("customer_feedback")

    if not feedback:
        print("⚠️ [Müşteri Agent] Geri bildirim verisi yok. Veri Yönetimi sayfasından kayıt ekleyin.")
        return

    recent = sorted(feedback, key=lambda x: x.get("date", ""), reverse=True)[:5]
    avg_rating = sum(float(f.get("rating", 5)) for f in recent) / len(recent)
    avg_delivery = sum(float(f.get("avg_delivery_time_min", 0)) for f in recent) / len(recent)

    if avg_rating >= 4.0:
        print(f"ℹ️ [Müşteri Agent] Memnuniyet normal (ortalama puan: {avg_rating:.1f})")
        return

    drop_pct = round((4.0 - avg_rating) / 4.0 * 100, 1)
    top_complaint = recent[0].get("complaint", "Genel memnuniyetsizlik")
    channels = ", ".join({f.get("channel", "?") for f in recent})

    finding_id = f"fnd-mst-{uuid.uuid4().hex[:6]}"
    payload = {
        "finding_id": finding_id,
        "source_agent": "musteri_agent",
        "created_at": datetime.datetime.utcnow().isoformat() + "Z",
        "category": "SATISFACTION_DROP",
        "confidence": 0.91,
        "estimated_impact": {
            "metric": "CSAT_SCORE_DROP",
            "value": -drop_pct,
            "unit": "PERCENT",
        },
        "root_entity": {
            "type": "FEEDBACK_CHANNEL",
            "id": "CH-REVIEWS",
            "name": channels,
        },
        "evidence": [
            {"field": "recent_complaint_topic", "value": top_complaint},
            {"field": "avg_rating", "value": round(avg_rating, 1), "unit": "stars"},
            {"field": "avg_delivery_time", "value": round(avg_delivery), "unit": "minutes"},
        ],
        "recommended_actions": [
            {
                "action_type": "IMPROVE_SPEED",
                "target": "Mutfak Çıkış Hızı",
            }
        ],
        "payload": {
            "primary_complaint": top_complaint.split(" ")[0] if top_complaint else "Bekleme",
            "sentiment": "NEGATIVE",
        },
    }

    try:
        res = requests.post(API_URL, json=payload, timeout=10)
        print(f"✅ [Müşteri Agent] Bulgu iletildi -> {res.json().get('message')}")
    except Exception as e:
        print(f"❌ [Müşteri Agent] Bağlantı Hatası: {e}")


if __name__ == "__main__":
    run_musteri_agent()
