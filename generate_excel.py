import pandas as pd
from datetime import datetime, timedelta

def build_demo_data():
    # 1. Stok Sayım Verisi
    inventory_data = [
        {
            "sku": "raw-chick-01", "name": "Tavuk Göğüs", "category": "et_tavuk",
            "current_stock": 12.0, "unit": "kg", "unit_cost_try": 155.0,
            "supplier": "Özkan Gıda", "min_reorder_qty": 40.0, "lead_time_days": 1
        },
        {
            "sku": "raw-tomato-01", "name": "Domates", "category": "sebze",
            "current_stock": 25.0, "unit": "kg", "unit_cost_try": 35.0,
            "supplier": "Yeşil Hal", "min_reorder_qty": 30.0, "lead_time_days": 1
        }
    ]

    # 2. POS Satış Geçmişi
    dates = [datetime(2026, 7, 14) + timedelta(days=i) for i in range(14)]
    pos_sales_data = []

    for d in dates[:7]:
        pos_sales_data.append({"date": d.strftime("%Y-%m-%d"), "sku": "raw-chick-01", "consumed_qty": 8.5})
    for d in dates[7:]:
        pos_sales_data.append({"date": d.strftime("%Y-%m-%d"), "sku": "raw-chick-01", "consumed_qty": 13.8})

    for d in dates:
        pos_sales_data.append({"date": d.strftime("%Y-%m-%d"), "sku": "raw-tomato-01", "consumed_qty": 4.8})

    # 3. Tedarikçi Fatura Fiyat Geçmişi (Finans Agent İçin Yeni Tablo)
    purchase_history_data = [
        {"date": "2026-06-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 130.0},
        {"date": "2026-06-15", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 132.0},
        {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 155.0}, # %17.4 Zam!
        {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Ege Et Deposu (Alternatif)", "unit_price_try": 138.0}, # Alternatif Fiyat
    ]

    kitchen_stations_data = [
        {"station_id": "STN-IZGARA-01", "name": "Izgara İstasyonu", "peak_hours": "19:00 - 21:00", "assigned_staff": 2, "required_staff": 3},
        {"station_id": "STN-SALATA-01", "name": "Salata İstasyonu", "peak_hours": "12:00 - 14:00", "assigned_staff": 2, "required_staff": 2},
    ]

    customer_feedback_data = [
        {"date": "2026-07-28", "channel": "Yemeksepeti", "rating": 3.2, "complaint": "Geç gelen siparişler", "avg_delivery_time_min": 48},
        {"date": "2026-07-27", "channel": "Google Reviews", "rating": 3.5, "complaint": "Bekleme süresi uzun", "avg_delivery_time_min": 45},
    ]

    with pd.ExcelWriter("pos_inventory_data.xlsx", engine="openpyxl") as writer:
        pd.DataFrame(inventory_data).to_excel(writer, sheet_name="Inventory", index=False)
        pd.DataFrame(pos_sales_data).to_excel(writer, sheet_name="POS_Sales", index=False)
        pd.DataFrame(purchase_history_data).to_excel(writer, sheet_name="Purchase_History", index=False)
        pd.DataFrame(kitchen_stations_data).to_excel(writer, sheet_name="Kitchen_Stations", index=False)
        pd.DataFrame(customer_feedback_data).to_excel(writer, sheet_name="Customer_Feedback", index=False)

    print("✅ 'pos_inventory_data.xlsx' finans verileriyle güncellendi!")

if __name__ == "__main__":
    build_demo_data()