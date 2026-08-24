import pandas as pd
import uuid
import requests
from datetime import datetime

def calculate_stock_findings(excel_file_path: str):
    df_inventory = pd.read_excel(excel_file_path, sheet_name="Inventory")
    df_sales = pd.read_excel(excel_file_path, sheet_name="POS_Sales")
    
    findings = []
    
    for _, item in df_inventory.iterrows():
        sku = item["sku"]
        current_stock = float(item["current_stock"])
        unit_cost = float(item["unit_cost_try"])
        
        item_sales = df_sales[df_sales["sku"] == sku].sort_values("date")
        if item_sales.empty: 
            continue
            
        recent_sales = item_sales.tail(7)["consumed_qty"]
        avg_daily = float(recent_sales.mean())
        
        days_until_stockout = current_stock / avg_daily if avg_daily > 0 else 999.0
        
        if days_until_stockout <= 3.0:
            finding_id_str = str(uuid.uuid4())[:8]
            action_id_str = str(uuid.uuid4())[:8]
            
            finding = {
                "finding_id": f"fnd-stk-{finding_id_str}",
                "source_agent": "stok_agent",
                "created_at": datetime.now().isoformat(),
                "category": "stok",
                "confidence": 0.95,
                "estimated_impact": {
                    "type": "gelir_kaybi",
                    "amount_try_per_day": round(avg_daily * unit_cost * 3.0, 2),
                    "time_to_materialize_hours": round(days_until_stockout * 24, 1)
                },
                "root_entity": {"type": "urun", "id": sku, "name": item["name"]},
                "evidence": [
                    {"metric": "Mevcut Stok", "value": f"{current_stock} {item['unit']}", "why_it_matters": f"Günlük ortalama tüketim {avg_daily:.1f} {item['unit']}."}
                ],
                "recommended_actions": [
                    {
                        "action_id": f"act-{action_id_str}",
                        "description": f"{item['supplier']} firmasına {item['min_reorder_qty']:.0f} {item['unit']} {item['name']} siparişi verilsin mi?",
                        "action_type": "onay_gerekli",
                        "reversibility": "zor_geri_alinir"
                    }
                ],
                "payload": {"product_sku": sku, "predicted_stockout_days": round(days_until_stockout, 1)}
            }
            findings.append(finding)
            
    return findings

if __name__ == "__main__":
    print("🔍 'pos_inventory_data.xlsx' analizi başlatılıyor...")
    findings = calculate_stock_findings("pos_inventory_data.xlsx")
    
    print(f"🚨 {len(findings)} kritik stok tespiti yapıldı! API'ye gönderiliyor...\n")
    
    for f in findings:
        try:
            response = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=f)
            print(f"API Yanıtı [{response.status_code}]: {response.json()['message']}")
        except Exception as e:
            print(f"❌ API ile bağlantı kurulamadı. Lütfen 'main.py' sunucusunun çalıştığından emin olun. Hata: {e}")