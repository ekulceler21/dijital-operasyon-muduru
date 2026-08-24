import requests

def test_flow():
    # 1. Stok Agent'ı çalıştırıp bulguyu tetikleyelim
    from stock_agent_engine import calculate_stock_findings
    findings = calculate_stock_findings("pos_inventory_data.xlsx")
    
    if not findings:
        print("Bulgu bulunamadı.")
        return

    # API'ye bulgu gönder
    response = requests.post("http://127.0.0.1:8000/api/v1/findings/submit", json=findings[0])
    res_data = response.json()
    
    action_id = res_data["action_id"]
    print(f"\n💬 WhatsApp Bildirimi Gönderildi. Oluşturulan Action ID: {action_id}\n")
    
    # 2. Restoran Sahibinin WhatsApp'taki "EVET / ONAYLA" butonuna bastığını simüle edelim
    input("👉 Restoran sahibi 'Siparişi Onayla' butonuna basmak üzere. Devam etmek için ENTER'a bas...")
    
    approve_res = requests.post("http://127.0.0.1:8000/api/v1/actions/approve", json={
        "action_id": action_id,
        "approved": True
    })
    
    print("\n📩 API Yanıtı:")
    print(approve_res.json()["message"])

if __name__ == "__main__":
    test_flow()