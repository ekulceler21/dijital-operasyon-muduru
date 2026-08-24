import requests
import json
from datetime import datetime

def run_full_digest_test():
    print("🚀 --- DİJİTAL OPERASYON MÜDÜRÜ: 4 AGENT'LI SABAH ÖZETİ TESTİ --- 🚀\n")
    
    # 1. STOK AGENT BULGUSU
    stok_finding = {
        "finding_id": "fnd-stk-001",
        "source_agent": "stok_agent",
        "created_at": datetime.now().isoformat(),
        "category": "stok_riski",
        "confidence": 0.95,
        "estimated_impact": {"type": "ciro_kaybi", "amount_try_per_day": 6417.0, "time_to_materialize_hours": 4},
        "root_entity": {"type": "urun", "id": "raw-chick-01", "name": "Tavuk Göğüs"},
        "evidence": [{"metric": "Mevcut Stok", "value": "12 kg", "why_it_matters": "Tüketim hızı son 3 günde %62 arttı."}],
        "recommended_actions": [{"action_id": "act-stk-1", "description": "40 kg Tavuk Göğüs siparişi verilsin.", "action_type": "onay_gerekli", "reversibility": "kolay"}],
        "payload": {}
    }

    # 2. FINANS AGENT BULGUSU
    finans_finding = {
        "finding_id": "fnd-fin-001",
        "source_agent": "finans_agent",
        "created_at": datetime.now().isoformat(),
        "category": "maliyet_artisi",
        "confidence": 0.98,
        "estimated_impact": {"type": "fazla_maliyet", "amount_try_per_day": 234.0, "time_to_materialize_hours": 0},
        "root_entity": {"type": "urun", "id": "raw-chick-01", "name": "Tavuk Göğüs"},
        "evidence": [{"metric": "Fiyat Değişimi", "value": "%17.4 zam", "why_it_matters": "Eski Fiyat: 132 TL -> Yeni Fiyat: 155 TL"}],
        "recommended_actions": [{"action_id": "act-fin-1", "description": "Tedarikçiyi Ege Et Deposu olarak değiştir.", "action_type": "onay_gerekli", "reversibility": "kolay"}],
        "payload": {"current_supplier": "Özkan Gıda", "alt_supplier": "Ege Et Deposu"}
    }

    # 3. MUTFAK AGENT BULGUSU
    mutfak_finding = {
        "finding_id": "fnd-mtf-001",
        "source_agent": "mutfak_agent",
        "created_at": datetime.now().isoformat(),
        "category": "servis_gecikmesi",
        "confidence": 0.89,
        "estimated_impact": {"type": "musteri_kaybi", "amount_try_per_day": 1500.0, "time_to_materialize_hours": 24},
        "root_entity": {"type": "istasyon", "id": "ist-izgara", "name": "Izgara İstasyonu"},
        "evidence": [{"metric": "Ortalama Servis Süresi", "value": "24 dk", "why_it_matters": "Hedef 15 dk'nın 9 dk üzerinde!"}],
        "recommended_actions": [{"action_id": "act-mtf-1", "description": "Akşam vardiyasında ızgara istasyonuna 1 destek personel kaydırılsın.", "action_type": "onay_gerekli", "reversibility": "kolay"}],
        "payload": {"related_sku": "raw-chick-01"}
    }

    # 4. MÜŞTERİ DENEYİMİ AGENT BULGUSU
    musteri_finding = {
        "finding_id": "fnd-mst-001",
        "source_agent": "musteri_agent",
        "created_at": datetime.now().isoformat(),
        "category": "olumsuz_yorum",
        "confidence": 0.92,
        "estimated_impact": {"type": "itibar_kaybi", "amount_try_per_day": 0.0, "time_to_materialize_hours": 48},
        "root_entity": {"type": "urun", "id": "raw-chick-01", "name": "Tavuk Külbastı"},
        "evidence": [{"metric": "Google & Zomato Yorumları", "value": "3 olumsuz yorum", "why_it_matters": "'Tavuk çok geç geldi ve soğuktu' şikayetleri yoğunlaştı."}],
        "recommended_actions": [{"action_id": "act-mst-1", "description": "Şikayetçi müşterilere özür kuponu tanımlansın.", "action_type": "onay_gerekli", "reversibility": "kolay"}],
        "payload": {}
    }

    # Bulguları API'ye sırayla gönderiyoruz
    all_findings = [stok_finding, finans_finding, mutfak_finding, musteri_finding]
    
    print("📥 4 Farklı Agent'tan bulgular Operasyon Müdürü Agent'a iletiliyor...\n")
    for f in all_findings:
        res = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=f)
        print(f"  • [{f['source_agent'].upper()}] -> Bulgu İletildi ({res.status_code})")

if __name__ == "__main__":
    run_full_digest_test()
    