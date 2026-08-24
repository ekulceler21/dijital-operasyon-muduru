"""Operasyonel veri katmanı — agent'lar ve dashboard bu modülü kullanır."""

import datetime
import json
import os
import uuid
from copy import deepcopy
from typing import Any


def _pd():
    """pandas'ı ihtiyaç anında yükler (başlangıç hızı için tembel import)."""
    import pandas as pd
    return pd

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DATA_FILE = os.path.join(DATA_DIR, "operational_data.json")

DEFAULT_DATA: dict[str, list[dict[str, Any]]] = {
    "inventory": [
        {
            "sku": "raw-chick-01",
            "name": "Tavuk Göğsü",
            "category": "et_tavuk",
            "current_stock": 2.1,
            "unit": "kg",
            "unit_cost_try": 155.0,
            "supplier": "Özkan Gıda",
            "min_reorder_qty": 40.0,
            "lead_time_days": 1,
            "critical_threshold": 5.0,
        },
        {
            "sku": "raw-tomato-01",
            "name": "Domates",
            "category": "sebze",
            "current_stock": 25.0,
            "unit": "kg",
            "unit_cost_try": 35.0,
            "supplier": "Yeşil Hal",
            "min_reorder_qty": 30.0,
            "lead_time_days": 1,
            "critical_threshold": 8.0,
        },
        {
            "sku": "raw-beef-01",
            "name": "Dana Kıyma",
            "category": "et_kirmizi",
            "current_stock": 3.5,
            "unit": "kg",
            "unit_cost_try": 430.0,
            "supplier": "Beyaz Et Toptan",
            "min_reorder_qty": 25.0,
            "lead_time_days": 1,
            "critical_threshold": 5.0,
        },
        {
            "sku": "raw-onion-01",
            "name": "Kuru Soğan",
            "category": "sebze",
            "current_stock": 40.0,
            "unit": "kg",
            "unit_cost_try": 18.0,
            "supplier": "Hal Toptan Sebze",
            "min_reorder_qty": 20.0,
            "lead_time_days": 2,
            "critical_threshold": 10.0,
        },
        {
            "sku": "raw-potato-01",
            "name": "Patates",
            "category": "sebze",
            "current_stock": 55.0,
            "unit": "kg",
            "unit_cost_try": 24.0,
            "supplier": "Hal Toptan Sebze",
            "min_reorder_qty": 30.0,
            "lead_time_days": 2,
            "critical_threshold": 15.0,
        },
        {
            "sku": "raw-pepper-01",
            "name": "Sivri Biber",
            "category": "sebze",
            "current_stock": 8.0,
            "unit": "kg",
            "unit_cost_try": 42.0,
            "supplier": "Yeşil Bostan Manav",
            "min_reorder_qty": 10.0,
            "lead_time_days": 1,
            "critical_threshold": 3.0,
        },
        {
            "sku": "raw-yogurt-01",
            "name": "Süzme Yoğurt",
            "category": "sut_peynir",
            "current_stock": 12.0,
            "unit": "kg",
            "unit_cost_try": 90.0,
            "supplier": "Gürpınar Mandıra",
            "min_reorder_qty": 15.0,
            "lead_time_days": 1,
            "critical_threshold": 4.0,
        },
        {
            "sku": "raw-cheese-01",
            "name": "Beyaz Peynir",
            "category": "sut_peynir",
            "current_stock": 6.0,
            "unit": "kg",
            "unit_cost_try": 260.0,
            "supplier": "Gürpınar Mandıra",
            "min_reorder_qty": 10.0,
            "lead_time_days": 1,
            "critical_threshold": 3.0,
        },
        {
            "sku": "raw-butter-01",
            "name": "Tereyağı",
            "category": "sut_peynir",
            "current_stock": 4.0,
            "unit": "kg",
            "unit_cost_try": 380.0,
            "supplier": "Gürpınar Mandıra",
            "min_reorder_qty": 8.0,
            "lead_time_days": 2,
            "critical_threshold": 2.0,
        },
        {
            "sku": "raw-milk-01",
            "name": "Süt",
            "category": "sut_peynir",
            "current_stock": 30.0,
            "unit": "lt",
            "unit_cost_try": 42.0,
            "supplier": "Gürpınar Mandıra",
            "min_reorder_qty": 20.0,
            "lead_time_days": 1,
            "critical_threshold": 8.0,
        },
        {
            "sku": "raw-flour-01",
            "name": "Un",
            "category": "unlu_mamul",
            "current_stock": 35.0,
            "unit": "kg",
            "unit_cost_try": 28.0,
            "supplier": "Anadolu Gıda",
            "min_reorder_qty": 25.0,
            "lead_time_days": 2,
            "critical_threshold": 10.0,
        },
        {
            "sku": "raw-rice-01",
            "name": "Pirinç",
            "category": "paketli_gida",
            "current_stock": 22.0,
            "unit": "kg",
            "unit_cost_try": 75.0,
            "supplier": "Anadolu Gıda",
            "min_reorder_qty": 15.0,
            "lead_time_days": 2,
            "critical_threshold": 6.0,
        },
        {
            "sku": "raw-lentil-01",
            "name": "Kırmızı Mercimek",
            "category": "paketli_gida",
            "current_stock": 18.0,
            "unit": "kg",
            "unit_cost_try": 68.0,
            "supplier": "Anadolu Gıda",
            "min_reorder_qty": 12.0,
            "lead_time_days": 2,
            "critical_threshold": 5.0,
        },
        {
            "sku": "raw-oil-01",
            "name": "Ayçiçek Yağı",
            "category": "paketli_gida",
            "current_stock": 26.0,
            "unit": "lt",
            "unit_cost_try": 58.0,
            "supplier": "Anadolu Gıda",
            "min_reorder_qty": 20.0,
            "lead_time_days": 3,
            "critical_threshold": 8.0,
        },
        {
            "sku": "raw-lemon-01",
            "name": "Limon",
            "category": "meyve",
            "current_stock": 9.0,
            "unit": "kg",
            "unit_cost_try": 32.0,
            "supplier": "Yeşil Bostan Manav",
            "min_reorder_qty": 8.0,
            "lead_time_days": 1,
            "critical_threshold": 3.0,
        },
        {
            "sku": "raw-spice-01",
            "name": "Karışık Baharat",
            "category": "paketli_gida",
            "current_stock": 3.0,
            "unit": "kg",
            "unit_cost_try": 320.0,
            "supplier": "Anadolu Gıda",
            "min_reorder_qty": 2.0,
            "lead_time_days": 3,
            "critical_threshold": 1.0,
        },
    ],
    "pos_sales": [
        {"date": "2026-07-22", "sku": "raw-chick-01", "consumed_qty": 13.8},
        {"date": "2026-07-23", "sku": "raw-chick-01", "consumed_qty": 14.2},
        {"date": "2026-07-24", "sku": "raw-chick-01", "consumed_qty": 18.5},
        {"date": "2026-07-25", "sku": "raw-chick-01", "consumed_qty": 17.0},
        {"date": "2026-07-26", "sku": "raw-chick-01", "consumed_qty": 16.5},
        {"date": "2026-07-27", "sku": "raw-chick-01", "consumed_qty": 19.0},
        {"date": "2026-07-28", "sku": "raw-chick-01", "consumed_qty": 18.5},
        {"date": "2026-07-22", "sku": "raw-tomato-01", "consumed_qty": 4.8},
        {"date": "2026-07-23", "sku": "raw-tomato-01", "consumed_qty": 5.0},
        {"date": "2026-07-24", "sku": "raw-tomato-01", "consumed_qty": 4.5},
    ],
    "purchase_history": [
        {"date": "2026-06-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 130.0},
        {"date": "2026-06-15", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 132.0},
        {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 180.0},
        {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Ege Tavukçuluk", "unit_price_try": 158.4},
    ],
    "kitchen_stations": [
        {
            "station_id": "STN-IZGARA-01",
            "name": "Izgara İstasyonu",
            "peak_hours": "19:00 - 21:00",
            "assigned_staff": 2,
            "required_staff": 3,
        },
        {
            "station_id": "STN-SALATA-01",
            "name": "Salata İstasyonu",
            "peak_hours": "12:00 - 14:00",
            "assigned_staff": 2,
            "required_staff": 2,
        },
    ],
    "customer_feedback": [
        {
            "date": "2026-07-28",
            "channel": "Yemeksepeti",
            "rating": 3.2,
            "complaint": "Geç gelen siparişler ve soğuk servis",
            "avg_delivery_time_min": 48,
        },
        {
            "date": "2026-07-27",
            "channel": "Google Reviews",
            "rating": 3.5,
            "complaint": "Bekleme süresi çok uzun",
            "avg_delivery_time_min": 45,
        },
    ],
    "products": [
        {
            "product_id": "PRD-TAVUK-IZGARA",
            "name": "Tavuk Izgara",
            "category": "ana_yemek",
            "price_try": 180.0,
            "recipe": [
                {"sku": "raw-chick-01", "qty": 0.2, "unit": "kg"},
                {"sku": "raw-tomato-01", "qty": 0.08, "unit": "kg"},
            ],
        },
        {
            "product_id": "PRD-IZGARA-MENU",
            "name": "Izgara Menü",
            "category": "menu",
            "price_try": 240.0,
            "recipe": [
                {"sku": "raw-chick-01", "qty": 0.25, "unit": "kg"},
                {"sku": "raw-tomato-01", "qty": 0.12, "unit": "kg"},
            ],
        },
    ],
    "sales": [],
    "supplier_catalog": [],
    "staff": [
        {"staff_id": "STF-001", "name": "Mehmet Yılmaz", "role": "Aşçıbaşı", "preferred_off_days": "0", "day_preferences": "{}", "requests": ""},
        {"staff_id": "STF-002", "name": "Ali Kaya", "role": "Izgara Ustası", "preferred_off_days": "3", "day_preferences": "{}", "requests": ""},
        {"staff_id": "STF-003", "name": "Hasan Demir", "role": "Aşçı", "preferred_off_days": "1", "day_preferences": "{\"2\": \"morning\"}", "requests": "Çarşamba sabah vardiyasında çalışmak istiyorum"},
        {"staff_id": "STF-004", "name": "Ayşe Şahin", "role": "Yardımcı Aşçı", "preferred_off_days": "2", "day_preferences": "{}", "requests": ""},
        {"staff_id": "STF-005", "name": "Zeynep Aydın", "role": "Yardımcı Aşçı", "preferred_off_days": "5", "day_preferences": "{}", "requests": ""},
        {"staff_id": "STF-006", "name": "Murat Çelik", "role": "Bulaşık / Hazırlık", "preferred_off_days": "6", "day_preferences": "{}", "requests": ""},
    ],
    "shift_plan": [],
    "station_schedule": [],
    "employees": [
        {
            "id": "emp-demo-001",
            "business_id": "biz-default",
            "name": "Mehmet Yılmaz",
            "position": "Aşçıbaşı",
            "net_salary_try": 45000,
            "employer_cost_try": 62000,
            "sgk_employer_cost_try": 17000,
            "work_type": "Tam Zamanlı",
            "hire_date": "2025-03-01",
            "active": "evet",
            "description": "",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
        {
            "id": "emp-demo-002",
            "business_id": "biz-default",
            "name": "Ahmet",
            "position": "Garson",
            "net_salary_try": 25000,
            "employer_cost_try": 34000,
            "sgk_employer_cost_try": 9000,
            "work_type": "Tam Zamanlı",
            "hire_date": "2025-06-15",
            "active": "evet",
            "description": "",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
        {
            "id": "emp-demo-003",
            "business_id": "biz-default",
            "name": "Ayşe Şahin",
            "position": "Yardımcı Aşçı",
            "net_salary_try": 22000,
            "employer_cost_try": 30000,
            "sgk_employer_cost_try": 8000,
            "work_type": "Yarı Zamanlı",
            "hire_date": "2026-01-10",
            "active": "evet",
            "description": "",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
    ],
    "fixed_expenses": [
        {
            "id": "fx-demo-001",
            "business_id": "biz-default",
            "name": "Kira",
            "category": "Kira",
            "amount_try": 80000,
            "period": "aylık",
            "start_date": "2026-01-01",
            "end_date": "",
            "description": "Restoran kirası",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
        {
            "id": "fx-demo-002",
            "business_id": "biz-default",
            "name": "İnternet",
            "category": "İnternet",
            "amount_try": 1200,
            "period": "aylık",
            "start_date": "2026-01-01",
            "end_date": "",
            "description": "",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
        {
            "id": "fx-demo-003",
            "business_id": "biz-default",
            "name": "Muhasebe",
            "category": "Muhasebe",
            "amount_try": 3000,
            "period": "aylık",
            "start_date": "2026-01-01",
            "end_date": "",
            "description": "Mali müşavirlik",
            "created_at": "2026-07-01T08:00:00",
            "updated_at": "2026-07-01T08:00:00",
        },
    ],
    "variable_expenses": [
        {
            "id": "var-demo-001",
            "business_id": "biz-default",
            "name": "Reklam",
            "category": "Reklam",
            "amount_try": 15000,
            "date": "2026-07-05",
            "description": "Sosyal medya reklamı",
            "created_at": "2026-07-05T09:00:00",
            "updated_at": "2026-07-05T09:00:00",
        },
        {
            "id": "var-demo-002",
            "business_id": "biz-default",
            "name": "Elektrik",
            "category": "Elektrik",
            "amount_try": 23500,
            "date": "2026-07-20",
            "description": "",
            "created_at": "2026-07-20T09:00:00",
            "updated_at": "2026-07-20T09:00:00",
        },
        {
            "id": "var-demo-003",
            "business_id": "biz-default",
            "name": "Su",
            "category": "Su",
            "amount_try": 4200,
            "date": "2026-07-20",
            "description": "",
            "created_at": "2026-07-20T09:00:00",
            "updated_at": "2026-07-20T09:00:00",
        },
    ],
    "expenses": [
        {
            "id": "exp-demo-001",
            "business_id": "biz-default",
            "name": "Kargo",
            "category": "Kargo",
            "amount_try": 850,
            "date": "2026-07-12",
            "description": "Online sipariş kargo ücretleri",
            "created_at": "2026-07-12T09:00:00",
            "updated_at": "2026-07-12T09:00:00",
        }
    ],
    "revenues": [
        {
            "id": "rev-demo-001",
            "business_id": "biz-default",
            "revenue_type": "Diğer Gelir",
            "amount_try": 25000,
            "date": "2026-07-31",
            "description": "Özel organizasyon geliri",
            "created_at": "2026-07-31T09:00:00",
            "updated_at": "2026-07-31T09:00:00",
        }
    ],
    "debts": [
        {
            "id": "debt-demo-001",
            "business_id": "biz-default",
            "debt_type": "Tedarikçi borcu",
            "creditor": "ABC Gıda",
            "amount_try": 75000,
            "due_date": "2026-08-15",
            "status": "Ödenmedi",
            "description": "",
            "created_at": "2026-07-15T09:00:00",
            "updated_at": "2026-07-15T09:00:00",
        }
    ],
    "calendar_notes": [],
    "reservations": [],
}

SHEET_MAP = {
    "inventory": "Inventory",
    "pos_sales": "POS_Sales",
    "purchase_history": "Purchase_History",
    "kitchen_stations": "Kitchen_Stations",
    "customer_feedback": "Customer_Feedback",
    "products": "Products",
    "sales": "Sales",
    "supplier_catalog": "Supplier_Catalog",
    "staff": "Staff",
    "shift_plan": "Shift_Plan",
    "station_schedule": "Station_Schedule",
    "employees": "Employees",
    "fixed_expenses": "Fixed_Expenses",
    "variable_expenses": "Variable_Expenses",
    "expenses": "Expenses",
    "revenues": "Revenues",
    "debts": "Debts",
    "calendar_notes": "Calendar_Notes",
    "reservations": "Reservations",
}

VALID_SECTIONS = set(SHEET_MAP.keys())

FIELD_SCHEMAS: dict[str, list[dict[str, Any]]] = {
    "inventory": [
        {"key": "sku", "label": "SKU", "type": "text", "required": True},
        {"key": "name", "label": "Ürün Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "text"},
        {"key": "current_stock", "label": "Mevcut Stok", "type": "number", "step": "0.1"},
        {"key": "unit", "label": "Birim", "type": "select", "options": ["kg", "g", "adet", "lt", "paket"]},
        {"key": "grams_per_unit", "label": "Gramaj / Paket (g)", "type": "number", "step": "1"},
        {"key": "unit_cost_try", "label": "Birim Maliyet (₺)", "type": "number", "step": "0.01"},
        {"key": "sale_price_try", "label": "Satış Fiyatı (₺)", "type": "number", "step": "0.01"},
        {"key": "supplier", "label": "Tedarikçi", "type": "text"},
        {"key": "min_reorder_qty", "label": "Min. Sipariş Miktarı", "type": "number", "step": "0.1"},
        {"key": "lead_time_days", "label": "Tedarik Süresi (gün)", "type": "number", "step": "1"},
        {"key": "critical_threshold", "label": "Kritik Eşik", "type": "number", "step": "0.1"},
        {"key": "expiry_date", "label": "Son Kullanma Tarihi", "type": "date"},
        {"key": "barcode", "label": "Barkod", "type": "text"},
        {"key": "notes", "label": "Not", "type": "textarea"},
    ],
    "pos_sales": [
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "sku", "label": "SKU", "type": "text", "required": True},
        {"key": "consumed_qty", "label": "Tüketilen Miktar", "type": "number", "step": "0.1"},
    ],
    "purchase_history": [
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "sku", "label": "SKU", "type": "text", "required": True},
        {"key": "supplier", "label": "Tedarikçi", "type": "text", "required": True},
        {"key": "unit_price_try", "label": "Birim Fiyat (₺)", "type": "number", "step": "0.01"},
    ],
    "kitchen_stations": [
        {"key": "station_id", "label": "İstasyon ID", "type": "text", "required": True},
        {"key": "name", "label": "İstasyon Adı", "type": "text", "required": True},
        {"key": "peak_hours", "label": "Yoğun Saatler", "type": "text"},
        {"key": "assigned_staff", "label": "Atanan Personel", "type": "number", "step": "1"},
        {"key": "required_staff", "label": "Gerekli Personel", "type": "number", "step": "1"},
    ],
    "customer_feedback": [
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "channel", "label": "Kanal", "type": "select", "options": ["Yemeksepeti", "Getir", "Google Reviews", "Trendyol", "Diğer"]},
        {"key": "rating", "label": "Puan (1-5)", "type": "number", "step": "0.1", "min": 1, "max": 5},
        {"key": "complaint", "label": "Şikayet / Yorum", "type": "textarea"},
        {"key": "avg_delivery_time_min", "label": "Ort. Teslimat (dk)", "type": "number", "step": "1"},
    ],
    "products": [
        {"key": "product_id", "label": "Ürün ID", "type": "text", "required": True},
        {"key": "name", "label": "Ürün Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "text"},
        {"key": "price_try", "label": "Satış Fiyatı (₺)", "type": "number", "step": "0.01"},
        {"key": "recipe", "label": "Reçete (JSON)", "type": "textarea", "placeholder": '[{"sku": "raw-chick-01", "qty": 0.2, "unit": "kg"}]'},
    ],
    "sales": [
        {"key": "sale_id", "label": "Satış ID", "type": "text"},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "product_id", "label": "Ürün ID", "type": "text"},
        {"key": "product_name", "label": "Ürün Adı", "type": "text"},
        {"key": "quantity", "label": "Adet", "type": "number", "step": "1"},
        {"key": "unit_price_try", "label": "Birim Fiyat (₺)", "type": "number", "step": "0.01"},
        {"key": "total_try", "label": "Toplam (₺)", "type": "number", "step": "0.01"},
    ],
    "supplier_catalog": [
        {"key": "supplier_id", "label": "Satıcı ID", "type": "text"},
        {"key": "name", "label": "Satıcı Adı", "type": "text", "required": True},
        {"key": "sku", "label": "Malzeme SKU", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "text"},
        {"key": "address", "label": "Adres", "type": "text"},
        {"key": "phone", "label": "Telefon", "type": "text"},
        {"key": "rating", "label": "Puan", "type": "number", "step": "0.1", "min": 0, "max": 5},
        {"key": "lat", "label": "Enlem", "type": "number", "step": "0.000001"},
        {"key": "lng", "label": "Boylam", "type": "number", "step": "0.000001"},
        {"key": "unit_price_try", "label": "Birim Fiyat (₺)", "type": "number", "step": "0.01"},
        {"key": "unit", "label": "Birim", "type": "select", "options": ["kg", "adet", "lt", "paket"]},
        {"key": "distance_km", "label": "Mesafe (km)", "type": "number", "step": "0.1"},
        {"key": "source", "label": "Kaynak", "type": "select", "options": ["google_maps", "simulation", "manuel"]},
        {"key": "favorite", "label": "Favori", "type": "select", "options": ["hayır", "evet"]},
        {"key": "research_date", "label": "Araştırma Tarihi", "type": "date"},
    ],
    "staff": [
        {"key": "staff_id", "label": "Personel ID", "type": "text", "required": True},
        {"key": "name", "label": "Ad Soyad", "type": "text", "required": True},
        {"key": "role", "label": "Görev", "type": "select", "options": ["Aşçıbaşı", "Izgara Ustası", "Aşçı", "Yardımcı Aşçı", "Bulaşık / Hazırlık", "Diğer"]},
        {"key": "preferred_off_days", "label": "İzin Günleri", "type": "text", "placeholder": "0,1 — 0=Pazartesi .. 6=Pazar"},
        {"key": "day_preferences", "label": "Günlük Vardiya İstekleri (JSON)", "type": "text", "placeholder": '{"2":"morning","4":"evening"}'},
        {"key": "requests", "label": "İstek / Not", "type": "textarea", "placeholder": "örn: Çarşamba sabah çalışmak istiyorum"},
    ],
    "shift_plan": [
        {"key": "week_start", "label": "Hafta Başlangıcı", "type": "date"},
        {"key": "date", "label": "Tarih", "type": "date"},
        {"key": "weekday", "label": "Hafta Günü", "type": "number", "step": "1"},
        {"key": "day_name", "label": "Gün", "type": "text"},
        {"key": "shift", "label": "Vardiya", "type": "select", "options": ["morning", "evening"]},
        {"key": "shift_label", "label": "Vardiya Adı", "type": "text"},
        {"key": "hours", "label": "Saatler", "type": "text"},
        {"key": "icon", "label": "İkon", "type": "text"},
        {"key": "staff_id", "label": "Personel ID", "type": "text"},
        {"key": "name", "label": "Personel", "type": "text"},
        {"key": "role", "label": "Görev", "type": "text"},
        {"key": "min_per_shift", "label": "Vardiya Başına Personel", "type": "number", "step": "1"},
    ],
    "station_schedule": [
        {"key": "station_id", "label": "İstasyon ID", "type": "text"},
        {"key": "station_name", "label": "İstasyon Adı", "type": "text"},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "day_name", "label": "Gün", "type": "text"},
        {"key": "open_hours", "label": "Açık Olduğu Saat (günde)", "type": "number", "step": "0.5", "required": True},
        {"key": "planned_staff", "label": "Planlanan Personel", "type": "number", "step": "1", "required": True},
        {"key": "staff_capacity", "label": "Personel Kapasitesi (sipariş/saat)", "type": "number", "step": "0.5"},
    ],
    "service_times": [
        {"key": "product_id", "label": "Ürün ID", "type": "text", "required": True},
        {"key": "product_name", "label": "Ürün Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "text"},
        {"key": "prep_time_min", "label": "Hazırlama (dk)", "type": "number", "step": "0.5", "min": 0},
        {"key": "service_time_min", "label": "Servis / Paketleme (dk)", "type": "number", "step": "0.5", "min": 0},
        {"key": "total_time_min", "label": "Toplam Süre (dk) = Hazırlama + Servis", "type": "number", "step": "0.5", "min": 0},
        {"key": "required_staff", "label": "Gerekli Personel (kişi)", "type": "number", "step": "1", "min": 1},
        {"key": "station", "label": "Bölüm / İstasyon", "type": "text"},
        {"key": "peak_factor", "label": "Yoğunluk Katsayısı (0-1)", "type": "number", "step": "0.05", "min": 0.1, "max": 1},
    ],
    "hourly_orders": [
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "hour", "label": "Saat (0-23)", "type": "number", "step": "1", "min": 0, "max": 23, "required": True},
        {"key": "product_id", "label": "Ürün ID", "type": "text"},
        {"key": "product_name", "label": "Ürün Adı", "type": "text"},
        {"key": "quantity", "label": "Adet", "type": "number", "step": "1", "min": 0},
    ],
    "staffing_settings": [
        {"key": "id", "label": "Ayar ID", "type": "text"},
        {"key": "efficiency", "label": "Verimlilik Katsayısı (0-1)", "type": "number", "step": "0.01", "min": 0.1, "max": 1},
        {"key": "target_service_min", "label": "Hedef Maks. Servis (dk)", "type": "number", "step": "1", "min": 1},
        {"key": "open_time", "label": "Açılış (sa:dk)", "type": "text"},
        {"key": "close_time", "label": "Kapanış (sa:dk)", "type": "text"},
        {"key": "closed_periods", "label": "Kapalı Aralıklar (örn. 14:00-17:00)", "type": "text"},
    ],
    "employees": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "name", "label": "Personel Adı", "type": "text", "required": True},
        {"key": "position", "label": "Pozisyon", "type": "select", "options": ["Aşçıbaşı", "Izgara Ustası", "Aşçı", "Yardımcı Aşçı", "Garson", "Servis Elemanı", "Bulaşık / Hazırlık", "Kasiyer", "Diğer"]},
        {"key": "net_salary_try", "label": "Net Maaş (₺)", "type": "number", "step": "0.01"},
        {"key": "employer_cost_try", "label": "İşveren Toplam Maliyet (₺)", "type": "number", "step": "0.01"},
        {"key": "sgk_employer_cost_try", "label": "SGK / İşveren Maliyeti (₺)", "type": "number", "step": "0.01"},
        {"key": "work_type", "label": "Çalışma Tipi", "type": "select", "options": ["Tam Zamanlı", "Yarı Zamanlı", "Part Time", "Sezonluk"]},
        {"key": "hire_date", "label": "İşe Giriş Tarihi", "type": "date", "required": True},
        {"key": "active", "label": "Durum", "type": "select", "options": ["evet", "hayır"]},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "fixed_expenses": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "name", "label": "Gider Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "select", "options": ["Kira", "İnternet", "Muhasebe", "Sigorta", "Yazılım", "Güvenlik", "Temizlik", "Diğer"]},
        {"key": "amount_try", "label": "Tutar (₺)", "type": "number", "step": "0.01", "min": 0},
        {"key": "period", "label": "Periyot", "type": "select", "options": ["aylık", "3 aylık", "6 aylık", "yıllık", "tek seferlik"]},
        {"key": "start_date", "label": "Başlangıç Tarihi", "type": "date"},
        {"key": "end_date", "label": "Bitiş Tarihi", "type": "date"},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "variable_expenses": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "name", "label": "Gider Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "select", "options": ["Elektrik", "Su", "Doğalgaz", "Reklam", "Pazarlama", "Ambalaj", "Nakliye", "Komisyon", "Bakım", "Tamir", "Diğer"]},
        {"key": "amount_try", "label": "Tutar (₺)", "type": "number", "step": "0.01", "min": 0},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "expenses": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "name", "label": "Gider Adı", "type": "text", "required": True},
        {"key": "category", "label": "Kategori", "type": "select", "options": ["Bakım", "Tamir", "Komisyon", "Kargo", "Temizlik", "Sigorta", "Yazılım", "Reklam", "Danışmanlık", "Diğer"]},
        {"key": "amount_try", "label": "Tutar (₺)", "type": "number", "step": "0.01", "min": 0},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "revenues": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "revenue_type", "label": "Gelir Türü", "type": "select", "options": ["Diğer Gelir", "Online Satış", "Kira Geliri", "Otel / Rezervasyon", "İade / Komisyon Düzeltmesi", "Diğer"]},
        {"key": "amount_try", "label": "Tutar (₺)", "type": "number", "step": "0.01", "min": 0},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "debts": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "business_id", "label": "İşletme", "type": "text"},
        {"key": "debt_type", "label": "Borç Türü", "type": "select", "options": ["Tedarikçi borcu", "Kredi", "Vergi", "Maaş borcu", "Kira borcu", "Diğer"]},
        {"key": "creditor", "label": "Alacaklı / Tedarikçi", "type": "text", "required": True},
        {"key": "amount_try", "label": "Tutar (₺)", "type": "number", "step": "0.01", "min": 0},
        {"key": "due_date", "label": "Vade Tarihi", "type": "date", "required": True},
        {"key": "status", "label": "Ödeme Durumu", "type": "select", "options": ["Ödenmedi", "Ödendi", "Kısmen Ödendi", "Ertelendi"]},
        {"key": "description", "label": "Açıklama", "type": "textarea"},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
        {"key": "updated_at", "label": "Güncelleme", "type": "text"},
    ],
    "calendar_notes": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "title", "label": "Not Başlığı", "type": "text", "required": True},
        {"key": "text", "label": "Not Detayı", "type": "textarea"},
        {"key": "tag", "label": "Etiket", "type": "select", "options": ["genel", "satış", "tedarik", "personel", "reklam", "diğer"]},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
    ],
    "reservations": [
        {"key": "id", "label": "ID", "type": "text"},
        {"key": "date", "label": "Tarih", "type": "date", "required": True},
        {"key": "time", "label": "Saat", "type": "text"},
        {"key": "customer", "label": "Müşteri Adı", "type": "text", "required": True},
        {"key": "guests", "label": "Kişi Sayısı", "type": "number", "step": "1", "min": 1},
        {"key": "phone", "label": "Telefon", "type": "text"},
        {"key": "note", "label": "Rezervasyon Notu", "type": "textarea"},
        {"key": "status", "label": "Durum", "type": "select", "options": ["bekliyor", "onaylandı", "iptal"]},
        {"key": "created_at", "label": "Oluşturulma", "type": "text"},
    ],
}


def get_field_schema(section: str) -> list[dict[str, Any]]:
    if section not in FIELD_SCHEMAS:
        raise KeyError(f"Bilinmeyen bölüm: {section}")
    return FIELD_SCHEMAS[section]


def _default_data() -> dict[str, list[dict[str, Any]]]:
    """DEFAULT_DATA kopyası; yeni şema alanları için varsayılan değerleri tamamlar."""
    data = deepcopy(DEFAULT_DATA)
    for item in data.get("inventory", []):
        item.setdefault("sale_price_try", None)
        item.setdefault("grams_per_unit", None)
        item.setdefault("barcode", "")
        item.setdefault("notes", "")
    return data


DEFAULT_DATA = _default_data()


def _coerce_value(field_type: str, value: Any) -> Any:
    if value is None or (isinstance(value, float) and _pd().isna(value)):
        return None if field_type != "text" else ""
    if field_type in ("number", "date"):
        if field_type == "number":
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0.0
        return str(value)[:10]
    return str(value).strip() if value is not None else ""


def normalize_row(section: str, row: dict[str, Any]) -> dict[str, Any]:
    schema = get_field_schema(section)
    normalized: dict[str, Any] = {}
    for field in schema:
        key = field["key"]
        raw = row.get(key, row.get(key.replace("_", " "), ""))
        normalized[key] = _coerce_value(field["type"], raw)
    return normalized


def validate_row(section: str, row: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    schema = get_field_schema(section)
    for field in schema:
        if not field.get("required"):
            continue
        val = row.get(field["key"])
        if val is None or (isinstance(val, str) and not val.strip()):
            errors.append(f"{field['label']} zorunludur")
    return errors


def merge_data(
    current: dict[str, list[dict[str, Any]]],
    incoming: dict[str, list[dict[str, Any]]],
    mode: str = "replace",
) -> dict[str, list[dict[str, Any]]]:
    result = deepcopy(current)
    for section in VALID_SECTIONS:
        rows = incoming.get(section)
        if rows is None:
            continue
        cleaned = [normalize_row(section, r) for r in rows]
        if mode == "append":
            result[section] = result.get(section, []) + cleaned
        else:
            result[section] = cleaned
    return result


def ensure_data_file() -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    if not os.path.exists(DATA_FILE):
        save_data(deepcopy(DEFAULT_DATA))


def load_data() -> dict[str, list[dict[str, Any]]]:
    ensure_data_file()
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)
    changed = False
    for section in VALID_SECTIONS:
        if section not in data:
            data[section] = deepcopy(DEFAULT_DATA[section])
            changed = True
    if changed:
        save_data(data)
    return data


def save_data(data: dict[str, list[dict[str, Any]]]) -> None:
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_section(section: str) -> list[dict[str, Any]]:
    data = load_data()
    if section not in data:
        raise KeyError(f"Bilinmeyen bölüm: {section}")
    return data[section]


def set_section(section: str, rows: list[dict[str, Any]]) -> None:
    data = load_data()
    data[section] = rows
    save_data(data)


def add_row(section: str, row: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_row(section, row)
    errors = validate_row(section, normalized)
    if errors:
        raise ValueError("; ".join(errors))
    data = load_data()
    data[section].append(normalized)
    save_data(data)
    return normalized


def update_row(section: str, index: int, row: dict[str, Any]) -> dict[str, Any]:
    normalized = normalize_row(section, row)
    errors = validate_row(section, normalized)
    if errors:
        raise ValueError("; ".join(errors))
    data = load_data()
    if index < 0 or index >= len(data[section]):
        raise IndexError("Kayıt bulunamadı")
    data[section][index] = normalized
    save_data(data)
    return normalized


def delete_row(section: str, index: int) -> None:
    data = load_data()
    if index < 0 or index >= len(data[section]):
        raise IndexError("Kayıt bulunamadı")
    del data[section][index]
    save_data(data)


def update_inventory_row(index: int, row: dict[str, Any]) -> dict[str, Any]:
    """Envanter satırını günceller; SKU değiştiyse başvuru kayıtlarındaki
    (pos_sales, purchase_history, supplier_catalog, ürün reçeteleri) eski
    SKU'ları da yeni değerle yeniden adlandırır."""
    normalized = normalize_row("inventory", row)
    errors = validate_row("inventory", normalized)
    if errors:
        raise ValueError("; ".join(errors))
    data = load_data()
    if index < 0 or index >= len(data.get("inventory", [])):
        raise IndexError("Kayıt bulunamadı")
    old_sku = data["inventory"][index].get("sku")
    new_sku = normalized.get("sku")
    data["inventory"][index] = normalized
    if old_sku and new_sku and old_sku != new_sku:
        _rename_inventory_sku(data, old_sku, new_sku)
    save_data(data)
    return normalized


def _rename_inventory_sku(data: dict[str, Any], old_sku: str, new_sku: str) -> None:
    for entry in data.get("pos_sales", []):
        if entry.get("sku") == old_sku:
            entry["sku"] = new_sku
    for entry in data.get("purchase_history", []):
        if entry.get("sku") == old_sku:
            entry["sku"] = new_sku
    for entry in data.get("supplier_catalog", []):
        if entry.get("sku") == old_sku:
            entry["sku"] = new_sku
    for product in data.get("products", []):
        recipe = parse_recipe(product.get("recipe"))
        changed = False
        for ing in recipe:
            if ing.get("sku") == old_sku:
                ing["sku"] = new_sku
                changed = True
        if changed:
            product["recipe"] = json.dumps(recipe, ensure_ascii=False)


def reset_to_demo() -> dict[str, list[dict[str, Any]]]:
    demo = deepcopy(DEFAULT_DATA)
    save_data(demo)
    return demo


def build_mock_data() -> dict[str, list[dict[str, Any]]]:
    """Deterministik, zengin önizleme (mock) verisi.

    Kampanya motoru, reklam ekranı ve genel otomasyonun zengin çıktı
    üretebilmesi için işletme verisini gerçekçi şekilde doldurur:
    çok envanter stoğu (fazla+kritik karışımı), 30 günlük satış/tüketim
    geçmişi, reçeteli ürünler, mutfak istasyonları, müşteri geri bildirimi
    ve rezervasyonlar. Rastgelelik deterministic (sabit tohum) ile üretilir.
    """
    import random

    rnd = random.Random(20260809)
    today = datetime.date.today()

    def _exp(days_from_today: int) -> str:
        return (today + datetime.timedelta(days=days_from_today)).isoformat()

    inventory = [
        # expiry_date: geçmiş (negatif) = tarihi geçti; 0..3 = yaklaşıyor
        dict(sku="RAW-TAVUK", name="Tavuk Göğsü", category="et_tavuk", unit="kg",
             unit_cost_try=130.0, current_stock=34.0, critical_threshold=4.0,
             lead_time_days=1, min_reorder_qty=10, expiry_date=_exp(8)),
        dict(sku="RAW-DANA", name="Dana Kıyma", category="et_dana", unit="kg",
             unit_cost_try=240.0, current_stock=60.0, critical_threshold=6.0,
             lead_time_days=1, min_reorder_qty=15, expiry_date=_exp(25)),
        dict(sku="RAW-EKMEK", name="Hamburger Ekmeği", category="unlu", unit="adet",
             unit_cost_try=8.0, current_stock=220.0, critical_threshold=30.0,
             lead_time_days=1, min_reorder_qty=40, expiry_date=_exp(40)),
        dict(sku="RAW-PATATES", name="Patates", category="sebze", unit="kg",
             unit_cost_try=22.0, current_stock=90.0, critical_threshold=15.0,
             lead_time_days=2, min_reorder_qty=25, expiry_date=_exp(30)),
        dict(sku="RAW-MARUL", name="Marul", category="sebze", unit="kg",
             unit_cost_try=45.0, current_stock=3.0, critical_threshold=5.0,
             lead_time_days=1, min_reorder_qty=4, expiry_date=_exp(2)),
        dict(sku="RAW-DOMATES", name="Domates", category="sebze", unit="kg",
             unit_cost_try=32.0, current_stock=40.0, critical_threshold=8.0,
             lead_time_days=1, min_reorder_qty=12, expiry_date=_exp(-2)),
        dict(sku="RAW-AYRAN", name="Ayran (Cam Kutu)", category="icecek", unit="adet",
             unit_cost_try=6.0, current_stock=120.0, critical_threshold=20.0,
             lead_time_days=1, min_reorder_qty=30, expiry_date=_exp(90)),
        dict(sku="RAW-KOLA", name="Kola (Cam Şişe)", category="icecek", unit="adet",
             unit_cost_try=10.0, current_stock=300.0, critical_threshold=24.0,
             lead_time_days=2, min_reorder_qty=40, expiry_date=_exp(150)),
        dict(sku="RAW-SU", name="Su (Cam)", category="icecek", unit="adet",
             unit_cost_try=3.0, current_stock=90.0, critical_threshold=18.0,
             lead_time_days=1, min_reorder_qty=24, expiry_date=_exp(180)),
        dict(sku="RAW-KAHVE", name="Çekirdek Kahve", category="sicak_icecek", unit="kg",
             unit_cost_try=380.0, current_stock=8.0, critical_threshold=2.0,
             lead_time_days=1, min_reorder_qty=3, expiry_date=_exp(220)),
        dict(sku="RAW-DONDURMA", name="Dondurma", category="tatli", unit="kg",
             unit_cost_try=95.0, current_stock=18.0, critical_threshold=4.0,
             lead_time_days=1, min_reorder_qty=6, expiry_date=_exp(1)),
        dict(sku="RAW-SUT", name="Süt", category="sut", unit="L",
             unit_cost_try=30.0, current_stock=12.0, critical_threshold=3.0,
             lead_time_days=1, min_reorder_qty=6, expiry_date=_exp(3)),
        dict(sku="RAW-ICE", name="Buz", category="sarf", unit="kg",
             unit_cost_try=2.0, current_stock=40.0, critical_threshold=10.0,
             lead_time_days=1, min_reorder_qty=8, expiry_date=_exp(3)),
    ]

    products = [
        dict(product_id="PRD-TAVUK-IZGARA", name="Tavuk Izgara", category="Izgara", price_try=180.0,
             recipe=json.dumps([{"sku": "RAW-TAVUK", "qty": 0.25, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-BURGER", name="Izgara Burger", category="Izgara", price_try=150.0,
             recipe=json.dumps([{"sku": "RAW-DANA", "qty": 0.2, "unit": "kg"},
                                {"sku": "RAW-EKMEK", "qty": 1.0, "unit": "adet"},
                                {"sku": "RAW-MARUL", "qty": 0.03, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-DANA-MENU", name="Dana Menü", category="Ana Yemek", price_try=260.0,
             recipe=json.dumps([{"sku": "RAW-DANA", "qty": 0.3, "unit": "kg"},
                                {"sku": "RAW-PATATES", "qty": 0.25, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-ADANA", name="Adana Kebap", category="Izgara", price_try=220.0,
             recipe=json.dumps([{"sku": "RAW-DANA", "qty": 0.25, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-CORBA", name="Sebze Çorba", category="Çorba", price_try=60.0,
             recipe=json.dumps([{"sku": "RAW-PATATES", "qty": 0.15, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-SALATA", name="Mevsim Salata", category="Salata", price_try=70.0,
             recipe=json.dumps([{"sku": "RAW-MARUL", "qty": 0.15, "unit": "kg"},
                                {"sku": "RAW-DOMATES", "qty": 0.1, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-AYRAN", name="Ayran", category="İçecek", price_try=15.0,
             recipe=json.dumps([{"sku": "RAW-AYRAN", "qty": 1.0, "unit": "adet"}], ensure_ascii=False)),
        dict(product_id="PRD-KOLA", name="Kola", category="İçecek", price_try=20.0,
             recipe=json.dumps([{"sku": "RAW-KOLA", "qty": 1.0, "unit": "adet"}], ensure_ascii=False)),
        dict(product_id="PRD-SU", name="Su", category="İçecek", price_try=10.0,
             recipe=json.dumps([{"sku": "RAW-SU", "qty": 1.0, "unit": "adet"}], ensure_ascii=False)),
        dict(product_id="PRD-KAHVE", name="Türk Kahvesi", category="Sıcak İçecek", price_try=45.0,
             recipe=json.dumps([{"sku": "RAW-KAHVE", "qty": 0.012, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-DONDURMA", name="Dondurma", category="Tatlı", price_try=50.0,
             recipe=json.dumps([{"sku": "RAW-DONDURMA", "qty": 0.12, "unit": "kg"}], ensure_ascii=False)),
        dict(product_id="PRD-SUTLAC", name="Sütlaç", category="Tatlı", price_try=45.0,
             recipe=json.dumps([{"sku": "RAW-SUT", "qty": 0.25, "unit": "L"}], ensure_ascii=False)),
        dict(product_id="PRD-PATATES-KIZ", name="Kızarmış Patates", category="Atıştırmalık", price_try=45.0,
             recipe=json.dumps([{"sku": "RAW-PATATES", "qty": 0.2, "unit": "kg"}], ensure_ascii=False)),
    ]

    # Ürün bazlı operasyon verisi: her ürünün ortalama hazırlama + servis/paketleme
    # süresi, gerektirdiği personel sayısı, üretildiği istasyon ve yoğun saatlerdeki
    # kapasite düşüşü (peak_factor < 1 ise o saatlerde iş yükü 1/peak_factor çarpılır).
    # total_time_min = prep_time_min + service_time_min; girdide boşsa hesaplanır.
    service_times = [
        # Izgara İstasyonu — sıcak üretim, yoğun saatte kapasite düşüşü belirgin
        dict(product_id="PRD-TAVUK-IZGARA", product_name="Tavuk Izgara", category="Izgara",
             prep_time_min=7, service_time_min=2, total_time_min=9, required_staff=1, station="Izgara İstasyonu", peak_factor=0.9),
        dict(product_id="PRD-BURGER", product_name="Izgara Burger", category="Izgara",
             prep_time_min=6, service_time_min=2, total_time_min=8, required_staff=1, station="Izgara İstasyonu", peak_factor=0.85),
        dict(product_id="PRD-ADANA", product_name="Adana Kebap", category="Izgara",
             prep_time_min=10, service_time_min=3, total_time_min=13, required_staff=2, station="Izgara İstasyonu", peak_factor=0.85),
        dict(product_id="PRD-DANA-MENU", product_name="Dana Menü", category="Ana Yemek",
             prep_time_min=9, service_time_min=3, total_time_min=12, required_staff=2, station="Ana Mutfak", peak_factor=0.9),
        # Ana Mutfak
        dict(product_id="PRD-CORBA", product_name="Sebze Çorba", category="Çorba",
             prep_time_min=8, service_time_min=2, total_time_min=10, required_staff=1, station="Ana Mutfak", peak_factor=1.0),
        dict(product_id="PRD-SALATA", product_name="Mevsim Salata", category="Salata",
             prep_time_min=5, service_time_min=2, total_time_min=7, required_staff=1, station="Ana Mutfak", peak_factor=1.0),
        dict(product_id="PRD-PATATES-KIZ", product_name="Kızarmış Patates", category="Atıştırmalık",
             prep_time_min=6, service_time_min=2, total_time_min=8, required_staff=1, station="Ana Mutfak", peak_factor=0.95),
        # Bar & İçecek — hazır ürünler, düşük iş yükü
        dict(product_id="PRD-AYRAN", product_name="Ayran", category="İçecek",
             prep_time_min=1, service_time_min=1, total_time_min=2, required_staff=1, station="Bar & İçecek", peak_factor=1.0),
        dict(product_id="PRD-KOLA", product_name="Kola", category="İçecek",
             prep_time_min=1, service_time_min=1, total_time_min=2, required_staff=1, station="Bar & İçecek", peak_factor=1.0),
        dict(product_id="PRD-SU", product_name="Su", category="İçecek",
             prep_time_min=0.5, service_time_min=0.5, total_time_min=1, required_staff=1, station="Bar & İçecek", peak_factor=1.0),
        dict(product_id="PRD-KAHVE", product_name="Türk Kahvesi", category="Sıcak İçecek",
             prep_time_min=3, service_time_min=1, total_time_min=4, required_staff=1, station="Bar & İçecek", peak_factor=0.95),
        # Tatlı İstasyonu
        dict(product_id="PRD-DONDURMA", product_name="Dondurma", category="Tatlı",
             prep_time_min=3, service_time_min=2, total_time_min=5, required_staff=1, station="Tatlı İstasyonu", peak_factor=1.0),
        dict(product_id="PRD-SUTLAC", product_name="Sütlaç", category="Tatlı",
             prep_time_min=12, service_time_min=3, total_time_min=15, required_staff=2, station="Tatlı İstasyonu", peak_factor=0.9),
    ]
    service_by_product = {s["product_id"]: s for s in service_times}

    # Günlük satış adet temelleri (deterministik); en düşük satıcı "Sütlaç".
    base_units = {
        "PRD-TAVUK-IZGARA": 18.0, "PRD-BURGER": 12.0, "PRD-DANA-MENU": 6.0,
        "PRD-ADANA": 7.0, "PRD-CORBA": 3.0, "PRD-SALATA": 4.0,
        "PRD-AYRAN": 22.0, "PRD-KOLA": 16.0, "PRD-SU": 18.0,
        "PRD-KAHVE": 15.0, "PRD-DONDURMA": 5.0, "PRD-SUTLAC": 0.3,
        "PRD-PATATES-KIZ": 9.0,
    }
    recipe_of = {p["product_id"]: data_store_parse_recipe(p["recipe"]) for p in products}

    sales: list[dict[str, Any]] = []
    pos_sales: list[dict[str, Any]] = []
    for i in range(30, 0, -1):
        day = today - datetime.timedelta(days=i)
        weekend = day.weekday() >= 5
        wfactor = 1.35 if weekend else 1.0
        per_day_sku: dict[str, float] = {}
        for pid, base in base_units.items():
            jitter = rnd.uniform(0.85, 1.15)
            qty = max(0, round(base * wfactor * jitter))
            if qty == 0:
                continue
            product = next(p for p in products if p["product_id"] == pid)
            sales.append({
                "sale_id": f"sls-{pid}-{day.isoformat()}",
                "date": day.isoformat(),
                "product_id": pid,
                "product_name": product["name"],
                "quantity": float(qty),
                "unit_price_try": product["price_try"],
                "total_try": round(product["price_try"] * qty, 2),
            })
            for ing in recipe_of[pid]:
                per_day_sku[ing["sku"]] = per_day_sku.get(ing["sku"], 0.0) + qty * float(ing.get("qty", 0))
        for sku, consumed in per_day_sku.items():
            pos_sales.append({"date": day.isoformat(), "sku": sku,
                              "consumed_qty": round(consumed, 2)})

    # Saatlik sipariş dağılımı: ürünün günlük adedini gerçekçi bir talep eğrisine
    # göre saatlere dağıtır (öğle zirvesi 12-14, akşam zirvesi 18-21). Mutfak Agent
    # personel ihtiyacını bu saatlik iş yükünden hesaplar; yoğun saatlerdeki açık
    # böylece yakalanır. Son 10 gün üretilir (station_schedule penceresiyle aynı).
    _HOURLY_WEIGHTS = {
        10: 0.03, 11: 0.04, 12: 0.10, 13: 0.10, 14: 0.07, 15: 0.04,
        16: 0.04, 17: 0.07, 18: 0.14, 19: 0.18, 20: 0.13, 21: 0.06,
    }
    hourly_orders: list[dict[str, Any]] = []
    for i in range(10, 0, -1):
        day = today - datetime.timedelta(days=i)
        day_sales = {s["product_id"]: s for s in sales if s.get("date") == day.isoformat()}
        for hour, weight in _HOURLY_WEIGHTS.items():
            for pid, sale in day_sales.items():
                qty = round(float(sale.get("quantity", 0)) * weight)
                if qty <= 0:
                    continue
                hourly_orders.append({
                    "date": day.isoformat(),
                    "hour": hour,
                    "product_id": pid,
                    "product_name": sale.get("product_name", pid),
                    "quantity": float(qty),
                })

    kitchen_stations = [
        dict(station_id="STN-IZGARA-01", name="Izgara İstasyonu", peak_hours="19:00 - 21:00",
             assigned_staff=3, required_staff=3, capacity_per_staff=14),
        dict(station_id="STN-MUTFAK-02", name="Ana Mutfak", peak_hours="12:30 - 14:00",
             assigned_staff=4, required_staff=4, capacity_per_staff=12),
        dict(station_id="STN-BAR-03", name="Bar & İçecek", peak_hours="19:00 - 21:00",
             assigned_staff=2, required_staff=2, capacity_per_staff=10),
        dict(station_id="STN-TATLI-04", name="Tatlı İstasyonu", peak_hours="17:00 - 20:00",
             assigned_staff=2, required_staff=2, capacity_per_staff=9),
    ]

    # Mutfak Agent için "istasyon × gün" çizelgesi: planlanan personel + günlük
    # açık saat. Kapasite varsayımı sabittir: 1 personel = 12 sipariş/saat.
    # Mock normal günleri ihtiyaca tam dolu üretir; iki belirli istasyon-gün
    # bilinçli olarak eksik personelle planlanır ki agent'ın çift sinyalli
    # (hesap eksikliği + yavaş servis) bulgusu gerçek veriyle ortaya çıksın.
    _DAY_NAMES_TR = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

    def _day_orders(day: datetime.date) -> int:
        return round(sum(float(s.get("quantity", 0) or 0)
                         for s in sales if s.get("date") == day.isoformat()))

    import math as _math
    recent_days = [today - datetime.timedelta(days=i) for i in range(10, 0, -1)]
    orders_by_day = {d.isoformat(): _day_orders(d) for d in recent_days}
    busiest = sorted(orders_by_day, key=lambda d: orders_by_day[d], reverse=True)
    understaff: dict[str, str] = {
        "STN-IZGARA-01": busiest[0],
        "STN-MUTFAK-02": busiest[1],
    }
    station_capacity = {
        st["station_id"]: float(st.get("capacity_per_staff", 12) or 12)
        for st in kitchen_stations
    }
    station_schedule: list[dict[str, Any]] = []
    for day in recent_days:
        orders = orders_by_day[day.isoformat()]
        open_hours = 10.0 if day.weekday() >= 5 else 8.0
        for station in kitchen_stations:
            if station["station_id"] == "STN-TATLI-04" and day.weekday() in (2, 3):
                continue  # bazı günler plan yok — agent sessizce atlar
            cap = station_capacity[station["station_id"]]
            need = max(0, _math.ceil(orders / (cap * open_hours)))
            if station["station_id"] in understaff:
                forced = understaff[station["station_id"]] == day.isoformat()
                planned = max(0, need - 1) if forced else need
            else:
                planned = max(need, int(station.get("assigned_staff", 2)))
            station_schedule.append(dict(
                station_id=station["station_id"],
                station_name=station["name"],
                date=day.isoformat(),
                day_name=_DAY_NAMES_TR[day.weekday()],
                open_hours=round(open_hours, 1),
                planned_staff=int(planned),
                staff_capacity=cap,
            ))

    # Vardiya planı: istasyon çizelgesiyle aynı pencereyi (son 10 gün) kapsar.
    # Mutfak Raporu'nda her bulgu günü için "o gün kim çalışıyor" listesi buradan gelir.
    import shift_scheduler
    staff_rows = (load_data() or {}).get("staff") or DEFAULT_DATA.get("staff", [])
    plan_rows: list[dict[str, Any]] = []
    _week_starts: list[datetime.date] = []
    for d in (today - datetime.timedelta(days=9), today - datetime.timedelta(days=2)):
        _ws = d - datetime.timedelta(days=d.weekday())
        if _ws not in _week_starts:
            _week_starts.append(_ws)
    for _ws in _week_starts:
        _view = shift_scheduler.build_shift_plan(week_start=_ws.isoformat(), staff=staff_rows)
        plan_rows.extend(_view.get("plan", []))

    customer_feedback = [
        dict(date=(today - datetime.timedelta(days=n)).isoformat(), channel="Google", rating=r,
             complaint="", avg_delivery_time_min=32)
        for n, r in [(1, 4.8), (3, 4.5), (5, 4.2), (7, 3.8), (9, 5.0), (12, 4.6)]
    ]

    reservations = [
        dict(date=(today - datetime.timedelta(days=d)).isoformat(), time="20:00",
             customer=f"Rezervasyon {d}", guests=g, phone="05000000000")
        for d, g in [(1, 6), (2, 8), (4, 5), (8, 3), (9, 7), (11, 4)]
    ]

    calendar_notes = [
        dict(date=today.isoformat(), title="Servis planlaması",
             text="Akşam rezervasyonlarına göre servis masası tam kadro."),
        dict(date=(today + datetime.timedelta(days=7)).isoformat(), title="Tedarikçi ziyareti",
             text="Haftalık et teslimatı için dana stoğu kritik eşiğe yaklaşmadan sipariş edilmeli."),
    ]

    purchase_history = [
        dict(date=(today - datetime.timedelta(days=8)).isoformat(), sku=m["sku"],
             supplier="Toplu Gıda A.Ş.", unit_price_try=m["unit_cost_try"])
        for m in inventory
    ]

    current = load_data()
    merged: dict[str, list[dict[str, Any]]] = deepcopy(current)
    merged.update({
        "inventory": inventory,
        "products": products,
        "service_times": service_times,
        "sales": sales,
        "pos_sales": pos_sales,
        "hourly_orders": hourly_orders,
        "kitchen_stations": kitchen_stations,
        "station_schedule": station_schedule,
        "customer_feedback": customer_feedback,
        "reservations": reservations,
        "calendar_notes": calendar_notes,
        "purchase_history": purchase_history,
        "shift_plan": plan_rows,
        "staffing_settings": [
            dict(id="set-plan-1", efficiency=0.85, target_service_min=15,
                 open_time="10:00", close_time="22:00", closed_periods=""),
        ],
    })
    return merged


def data_store_parse_recipe(recipe: Any) -> list[dict[str, Any]]:
    return parse_recipe(recipe)


def parse_recipe(recipe: Any) -> list[dict[str, Any]]:
    """Ürün reçetesini (JSON string veya liste) normalize eder."""
    if isinstance(recipe, str):
        try:
            recipe = json.loads(recipe)
        except (json.JSONDecodeError, TypeError):
            return []
    if not isinstance(recipe, list):
        return []
    return [r for r in recipe if isinstance(r, dict) and r.get("sku")]


def record_sale(
    product_id: str,
    quantity: float,
    unit_price_try: float | None = None,
    sale_date: str | None = None,
) -> dict[str, Any]:
    """POS satışı kaydeder: reçetedeki malzemeleri stoktan düşer,
    tüketimi pos_sales günlüğüne ekler ve satışı sales bölümüne yazar."""
    data = load_data()
    product = next((p for p in data.get("products", []) if p.get("product_id") == product_id), None)
    if not product:
        raise ValueError("Ürün bulunamadı")

    qty = float(quantity)
    if qty <= 0:
        raise ValueError("Adet pozitif bir sayı olmalı")

    price = float(unit_price_try) if unit_price_try is not None else float(product.get("price_try", 0))
    date = sale_date or datetime.date.today().isoformat()

    recipe = parse_recipe(product.get("recipe"))
    if not recipe:
        raise ValueError(
            f"'{product.get('name', product_id)}' için reçete tanımlı değil — Veri Yönetimi > Ürünler'den ekleyin"
        )

    inventory = {i["sku"]: i for i in data.get("inventory", [])}
    stock_updates = []
    warnings = []
    insufficient = []

    for item in recipe:
        sku = item["sku"]
        consume = round(float(item.get("qty", 0)) * qty, 3)
        mat = inventory.get(sku)
        if not mat:
            warnings.append(f"{sku} envanterde bulunamadı — stok düşümü yapılamadı")
            continue
        old = float(mat.get("current_stock", 0))
        new = round(old - consume, 3)
        mat["current_stock"] = new
        stock_updates.append(
            {
                "sku": sku,
                "name": mat.get("name", sku),
                "unit": mat.get("unit", "kg"),
                "deducted": consume,
                "previous": old,
                "current": new,
            }
        )
        if new < float(mat.get("critical_threshold", 0)):
            insufficient.append(mat.get("name", sku))

    if insufficient:
        warnings.append(f"Kritik eşik altına düştü: {', '.join(insufficient)}")

    for item in recipe:
        data.setdefault("pos_sales", []).append(
            {"date": date, "sku": item["sku"], "consumed_qty": round(float(item.get("qty", 0)) * qty, 3)}
        )

    total = round(price * qty, 2)
    sale = {
        "sale_id": f"sls-{uuid.uuid4().hex[:8]}",
        "date": date,
        "product_id": product_id,
        "product_name": product.get("name", product_id),
        "quantity": qty,
        "unit_price_try": price,
        "total_try": total,
    }
    data.setdefault("sales", []).append(sale)
    save_data(data)

    return {"sale": sale, "stock_updates": stock_updates, "warnings": warnings, "total_try": total}


def cashier_checkout(
    items: list[dict[str, Any]],
    deductions: list[dict[str, Any]] | None = None,
    sale_date: str | None = None,
) -> dict[str, Any]:
    """Kasiyer satışı: sepetteki ürünleri sales'e yazar ve her ürünün reçetesindeki
    malzemeleri stoktan tek kayıtta düşer. Manuel düşüm (deductions) artık kullanılmaz."""
    data = load_data()
    products = {p.get("product_id"): p for p in data.get("products", [])}
    inventory = {i["sku"]: i for i in data.get("inventory", [])}

    date = sale_date or datetime.date.today().isoformat()

    sales_rows: list[dict[str, Any]] = []
    stock_updates: list[dict[str, Any]] = []
    warnings: list[str] = []
    total = 0.0

    for item in items:
        product_id = item.get("product_id")
        product = products.get(product_id)
        if not product:
            raise ValueError(f"Ürün bulunamadı: {product_id}")
        qty = float(item.get("quantity", 0))
        if qty <= 0:
            raise ValueError("Adet pozitif bir sayı olmalı")
        price = float(item.get("unit_price_try")) if item.get("unit_price_try") is not None else float(product.get("price_try", 0))
        line_total = round(price * qty, 2)
        sale_id = f"sls-{uuid.uuid4().hex[:8]}"
        sales_rows.append(
            {
                "sale_id": sale_id,
                "date": date,
                "product_id": product_id,
                "product_name": product.get("name", product_id),
                "quantity": qty,
                "unit_price_try": price,
                "total_try": line_total,
            }
        )
        total += line_total

        recipe = parse_recipe(product.get("recipe"))
        if not recipe:
            warnings.append(f"'{product.get('name', product_id)}' için reçete yok — stok düşümü yapılmadı")
            continue
        for ing in recipe:
            sku = ing.get("sku")
            mat = inventory.get(sku)
            if not mat:
                warnings.append(f"{sku} envanterde bulunamadı — düşüm yapılamadı")
                continue
            consume = round(float(ing.get("qty", 0)) * qty, 3)
            if consume <= 0:
                continue
            old = float(mat.get("current_stock", 0))
            new = round(old - consume, 3)
            mat["current_stock"] = new
            stock_updates.append(
                {
                    "sku": sku,
                    "name": mat.get("name", sku),
                    "unit": mat.get("unit", "kg"),
                    "deducted": consume,
                    "previous": old,
                    "current": new,
                }
            )
            data.setdefault("pos_sales", []).append(
                {"date": date, "sku": sku, "consumed_qty": consume, "sale_id": sale_id}
            )
            if new < float(mat.get("critical_threshold", 0) or 0):
                warnings.append(f"Kritik eşik altına düştü: {mat.get('name', sku)}")

    if not sales_rows:
        raise ValueError("Sepet boş — satılacak ürün seçin")

    data.setdefault("sales", []).extend(sales_rows)
    save_data(data)

    return {
        "sales_count": len(sales_rows),
        "total_try": round(total, 2),
        "stock_updates": stock_updates,
        "warnings": warnings,
    }


def reverse_sale(sale_id: str) -> dict[str, Any]:
    """Satışı geri alır: satış kaydını siler, reçetedeki malzemeleri stoktan
    geri ekler ve o satışa ait tüketim günlüğü kayıtlarını kaldırır."""
    data = load_data()
    sale = next((s for s in data.get("sales", []) if s.get("sale_id") == sale_id), None)
    if not sale:
        raise ValueError("Satış bulunamadı")

    product_id = sale.get("product_id")
    qty = float(sale.get("quantity", 0))
    product = next((p for p in data.get("products", []) if p.get("product_id") == product_id), None)

    restored: list[dict[str, Any]] = []
    if product and qty > 0:
        inventory = {i["sku"]: i for i in data.get("inventory", [])}
        for ing in parse_recipe(product.get("recipe")):
            sku = ing.get("sku")
            mat = inventory.get(sku)
            if not mat:
                continue
            add = round(float(ing.get("qty", 0)) * qty, 3)
            if add <= 0:
                continue
            old = float(mat.get("current_stock", 0))
            mat["current_stock"] = round(old + add, 3)
            restored.append(
                {
                    "sku": sku,
                    "name": mat.get("name", sku),
                    "unit": mat.get("unit", "kg"),
                    "added": add,
                    "current": mat["current_stock"],
                }
            )

    data["sales"] = [s for s in data.get("sales", []) if s.get("sale_id") != sale_id]
    data["pos_sales"] = [e for e in data.get("pos_sales", []) if e.get("sale_id") != sale_id]
    save_data(data)

    return {
        "status": "success",
        "message": f"Satış geri alındı: {sale.get('product_name')}",
        "product_name": sale.get("product_name"),
        "total_refunded_try": sale.get("total_try"),
        "restored": restored,
    }


def manual_stock_deduction(sku: str, quantity: float, deduct_date: str | None = None) -> dict[str, Any]:
    """POS satışı olmadan stoktan doğrudan miktar düşer ve tüketimi pos_sales'e işler."""
    data = load_data()
    mat = next((i for i in data.get("inventory", []) if i["sku"] == sku), None)
    if not mat:
        raise ValueError(f"{sku} envanterde bulunamadı")

    qty = float(quantity)
    if qty <= 0:
        raise ValueError("Düşülecek miktar pozitif bir sayı olmalı")

    old = float(mat.get("current_stock", 0))
    new = round(old - qty, 3)
    mat["current_stock"] = new

    date = deduct_date or datetime.date.today().isoformat()
    data.setdefault("pos_sales", []).append({"date": date, "sku": sku, "consumed_qty": round(qty, 3)})
    save_data(data)

    return {
        "sku": sku,
        "name": mat.get("name", sku),
        "unit": mat.get("unit", "kg"),
        "deducted": round(qty, 3),
        "previous": old,
        "current": new,
    }


def upsert_supplier_catalog(sku: str, entries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Bir malzemenin otomatik (maps/simülasyon) katalog kayıtlarını yeniler; manuel kayıtları korur.

    Yenileme sırasında aynı malzemedeki mevcut favoriler (satıcı adı bazlı)
    korunur, böylece yeniden araştırma favorileri silmez.
    """
    data = load_data()
    auto_sources = {"google_maps", "simulation"}
    kept = [
        e
        for e in data.get("supplier_catalog", [])
        if not (e.get("sku") == sku and e.get("source") in auto_sources)
    ]
    favorites = {
        e.get("name"): e.get("favorite", "hayır")
        for e in data.get("supplier_catalog", [])
        if e.get("sku") == sku
        and e.get("source") in auto_sources
        and e.get("favorite") == "evet"
    }
    research_date = datetime.date.today().isoformat()
    normalized = []
    for e in entries:
        row = deepcopy(e)
        row["research_date"] = research_date
        if row.get("name") in favorites:
            row["favorite"] = favorites[row["name"]]
        else:
            row["favorite"] = row.get("favorite", "hayır")
        normalized.append(row)
    data["supplier_catalog"] = kept + normalized
    save_data(data)
    return data["supplier_catalog"]


def get_suppliers_for_sku(sku: str) -> list[dict[str, Any]]:
    return [e for e in load_data().get("supplier_catalog", []) if e.get("sku") == sku]


def import_from_excel(file_path: str, mode: str = "replace") -> dict[str, list[dict[str, Any]]]:
    pd = _pd()
    data = load_data()
    incoming: dict[str, list[dict[str, Any]]] = {}
    for section, sheet in SHEET_MAP.items():
        try:
            df = pd.read_excel(file_path, sheet_name=sheet)
            df = df.where(pd.notna(df), None)
            incoming[section] = df.to_dict(orient="records")
        except ValueError:
            pass
    merged = merge_data(data, incoming, mode)
    save_data(merged)
    return merged


def import_from_json(file_path: str, mode: str = "replace") -> dict[str, list[dict[str, Any]]]:
    with open(file_path, encoding="utf-8") as f:
        incoming = json.load(f)
    if not isinstance(incoming, dict):
        raise ValueError("JSON kök öğesi bir nesne olmalıdır")
    data = load_data()
    merged = merge_data(data, incoming, mode)
    save_data(merged)
    return merged


def import_section_csv(section: str, file_path: str, mode: str = "append") -> dict[str, list[dict[str, Any]]]:
    if section not in VALID_SECTIONS:
        raise KeyError(f"Bilinmeyen bölüm: {section}")
    pd = _pd()
    df = pd.read_csv(file_path)
    df = df.where(pd.notna(df), None)
    incoming = {section: df.to_dict(orient="records")}
    data = load_data()
    merged = merge_data(data, incoming, mode)
    save_data(merged)
    return merged


def export_to_excel(file_path: str) -> str:
    pd = _pd()
    data = load_data()
    with pd.ExcelWriter(file_path, engine="openpyxl") as writer:
        for section, sheet in SHEET_MAP.items():
            pd.DataFrame(data.get(section, [])).to_excel(writer, sheet_name=sheet, index=False)
    return file_path


def get_data_summary() -> dict[str, Any]:
    data = load_data()
    return {
        "inventory_count": len(data.get("inventory", [])),
        "pos_sales_count": len(data.get("pos_sales", [])),
        "purchase_history_count": len(data.get("purchase_history", [])),
        "kitchen_stations_count": len(data.get("kitchen_stations", [])),
        "customer_feedback_count": len(data.get("customer_feedback", [])),
        "products_count": len(data.get("products", [])),
        "sales_count": len(data.get("sales", [])),
        "suppliers_count": len(data.get("supplier_catalog", [])),
        "staff_count": len(data.get("staff", [])),
        "shift_plan_count": len(data.get("shift_plan", [])),
        "employees_count": len(data.get("employees", [])),
        "fixed_expenses_count": len(data.get("fixed_expenses", [])),
        "variable_expenses_count": len(data.get("variable_expenses", [])),
        "expenses_count": len(data.get("expenses", [])),
        "revenues_count": len(data.get("revenues", [])),
        "debts_count": len(data.get("debts", [])),
        "has_data": any(len(v) > 0 for v in data.values()),
    }
