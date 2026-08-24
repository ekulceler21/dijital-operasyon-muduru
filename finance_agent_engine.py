import pandas as pd
import uuid
import requests
from datetime import datetime

def calculate_finance_findings(excel_file_path: str):
    df_purchases = pd.read_excel(excel_file_path, sheet_name="Purchase_History")
    df_inventory = pd.read_excel(excel_file_path, sheet_name="Inventory")
    
    findings = []
    
    for sku in df_purchases["sku"].unique():
        item_purchases = df_purchases[df_purchases["sku"] == sku].sort_values("date")
        
        if len(item_purchases) < 2:
            continue
            
        latest_purchase = item_purchases.iloc[-2]  # Özkan Gıda son fiyat
        previous_purchase = item_purchases.iloc[-3] # Bir önceki fiyat
        
        price_change_pct = ((latest_purchase["unit_price_try"] - previous_purchase["unit_price_try"]) / previous_purchase["unit_price_try"]) * 100
        
        if price_change_pct >= 10.0:
            alt_suppliers = item_purchases[item_purchases["supplier"] != latest_purchase["supplier"]]
            cheapest_alt = alt_suppliers.sort_values("unit_price_try").iloc[0] if not alt_suppliers.empty else None
            
            product_name = df_inventory[df_inventory["sku"] == sku]["name"].values[0]
            
            finding_id_str = str(uuid.uuid4())[:8]
            action_id_str = str(uuid.uuid4())[:8]
            
            recommendation_desc = f"{latest_purchase['supplier']} fiyatı %{price_change_pct:.1f} artırdı."
            if cheapest_alt is not None:
                recommendation_desc += f" Siparişi {cheapest_alt['unit_price_try']} TL fiyat sunan '{cheapest_alt['supplier']}' firmasına kaydıralım mı?"
            
            finding = {
                "finding_id": f"fnd-fin-{finding_id_str}",
                "source_agent": "finans_agent",
                "created_at": datetime.now().isoformat(),
                "category": "maliyet_artisi",
                "confidence": 0.98,
                "estimated_impact": {
                    "type": "fazla_maliyet",
                    "amount_try_per_day": round((latest_purchase['unit_price_try'] - cheapest_alt['unit_price_try']) * 13.8, 2),
                    "time_to_materialize_hours": 0
                },
                "root_entity": {"type": "urun", "id": sku, "name": product_name},
                "evidence": [
                    {"metric": "Fiyat Değişimi", "value": f"%{price_change_pct:.1f} zam", "why_it_matters": f"Eski Fiyat: {previous_purchase['unit_price_try']} TL -> Yeni Fiyat: {latest_purchase['unit_price_try']} TL"},
                    {"metric": "Alternatif Tedarikçi", "value": f"{cheapest_alt['supplier']}", "why_it_matters": f"Alternatif Fiyat: {cheapest_alt['unit_price_try']} TL/kg"}
                ],
                "recommended_actions": [
                    {
                        "action_id": f"act-{action_id_str}",
                        "description": recommendation_desc,
                        "action_type": "onay_gerekli",
                        "reversibility": "kolay_geri_alinir"
                    }
                ],
                "payload": {
                    "product_sku": sku, 
                    "current_supplier": latest_purchase['supplier'],
                    "alt_supplier": cheapest_alt['supplier'] if cheapest_alt is not None else None
                }
            }
            findings.append(finding)
            
    return findings

if __name__ == "__main__":
    print("🔍 Finans Agent: Fatura ve maliyet analizi başlatılıyor...")
    findings = calculate_finance_findings("pos_inventory_data.xlsx")
    
    print(f"💰 {len(findings)} beklenmeyen maliyet/zam tespiti yapıldı! API'ye gönderiliyor...\n")
    
    for f in findings:
        try:
            response = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=f)
            if response.status_code == 200:
                print(f"✅ API Yanıtı [{response.status_code}]: Bulgu başarıyla alındı!")
            else:
                print(f"⚠️ API Hatası [{response.status_code}]: {response.text}")
        except Exception as e:
            print(f"❌ API Bağlantı Hatası: {e}")