import time
import requests
from stock_agent_engine import calculate_stock_findings
from finance_agent_engine import calculate_finance_findings

def run_unified_demo():
    print("🚀 --- DİJİTAL OPERASYON MÜDÜRÜ ÇAPRAZ ANALİZ TESTİ --- 🚀\n")
    
    # 1. Stok Agent Analizi Çalışıyor
    print("1️⃣ Stok Agent devreye girdi...")
    stock_findings = calculate_stock_findings("pos_inventory_data.xlsx")
    res1 = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=stock_findings[0])
    print(f"   -> Stok Agent Bulgu Gönderdi: {res1.json()['message']}\n")
    
    time.sleep(1)
    
    # 2. Finans Agent Analizi Çalışıyor
    print("2️⃣ Finans Agent devreye girdi...")
    finance_findings = calculate_finance_findings("pos_inventory_data.xlsx")
    res2 = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=finance_findings[0])
    
    combined_action_id = res2.json().get("action_id")
    print(f"   -> Finans Agent Bulgu Gönderdi: {res2.json()['message']}\n")
    
    # 3. Restoran Sahibinin Onayı
    input("👉 Sunucu ekranına (1. Terminal) bakın! İki bulgu birleşti mi? ENTER'a basıp siparişi onaylayın...")
    
    approve_res = requests.post("http://127.0.0.1:8000/api/v1/actions/approve", json={
        "action_id": combined_action_id,
        "approved": True
    })
    
    print("\n📲 SONUÇ:")
    print(approve_res.json()["message"])

if __name__ == "__main__":
    run_unified_demo()