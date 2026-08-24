import os

# SQLAlchemy C (cython) uzantısını saf-Python ile çalıştırır.
# Taşınabilirlik & geliştirme performansı için: büyük .so yüklenmesini devre dışı bırakır,
# böylece açılış yavaş/gürültüye duyarlı dinamik yüklemeden bağımsız ve deterministiktir.
os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT_RUNTIME", "1")

from fastapi import FastAPI, HTTPException, Depends, Request, UploadFile, File, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import uvicorn
import requests
import json
import datetime
import uuid
import tempfile
import asyncio

from sqlalchemy import create_engine, Column, String, Float, DateTime, Text, JSON
import data_store
import supplier_research
import shift_scheduler
import business_manager
import finance
import weather
import calendar_agent
import campaign_engine
import ad_screen
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session

# ---------------------------------------------------------
# 1. VERİTABANI YAPILANDIRMASI
# ---------------------------------------------------------
SQLALCHEMY_DATABASE_URL = "sqlite:///./database.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


class FindingModel(Base):
    __tablename__ = "findings"

    finding_id = Column(String, primary_key=True, index=True)
    source_agent = Column(String, index=True)
    created_at = Column(String)
    category = Column(String)
    confidence = Column(Float)
    estimated_impact = Column(JSON)
    root_entity = Column(JSON)
    evidence = Column(JSON)
    recommended_actions = Column(JSON)
    payload = Column(JSON)
    received_at = Column(DateTime, default=datetime.datetime.utcnow)


class ActionModel(Base):
    __tablename__ = "actions"

    action_id = Column(String, primary_key=True, index=True)
    description = Column(Text)
    status = Column(String, default="BEKLEMEDE")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class DigestModel(Base):
    __tablename__ = "digests"

    digest_id = Column(String, primary_key=True, index=True)
    content = Column(Text)
    action_id = Column(String)
    findings_snapshot = Column(JSON)
    status = Column(String, default="GONDERILDI")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ---------------------------------------------------------
# 2. FASTAPI VE YAPILANDIRMA
# ---------------------------------------------------------
app = FastAPI(title="Dijital Operasyon Müdürü")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

AGENT_META = {
    "stok_agent": {"name": "Stok Agent", "icon": "📦", "color": "#f59e0b", "desc": "Depo ve envanter seviyeleri"},
    "finans_agent": {"name": "Finans Agent", "icon": "💰", "color": "#14b8a6", "desc": "Tedarikçi fiyat analizi"},
    "mutfak_agent": {"name": "Mutfak Agent", "icon": "👨‍🍳", "color": "#f43f5e", "desc": "İstasyon performansı"},
    "musteri_agent": {"name": "Müşteri Agent", "icon": "⭐", "color": "#8b5cf6", "desc": "Müşteri memnuniyeti"},
}


class FindingEnvelope(BaseModel):
    finding_id: str
    source_agent: str
    created_at: str
    category: str
    confidence: float
    estimated_impact: Dict[str, Any]
    root_entity: Dict[str, Any]
    evidence: List[Dict[str, Any]]
    recommended_actions: List[Dict[str, Any]]
    payload: Dict[str, Any]


class ActionApproval(BaseModel):
    action_id: str
    approved: bool


class DataRow(BaseModel):
    row: Dict[str, Any]


class ManualDeductRequest(BaseModel):
    sku: str
    quantity: float
    date: str | None = None


class CheckoutItem(BaseModel):
    product_id: str
    quantity: float
    unit_price_try: float | None = None


class DeductItem(BaseModel):
    sku: str
    quantity: float


class CheckoutRequest(BaseModel):
    items: list[CheckoutItem]
    deductions: list[DeductItem] = []
    date: str | None = None


class ReverseSaleRequest(BaseModel):
    sale_id: str


class CampaignStartRequest(BaseModel):
    start_date: str | None = None
    end_date: str | None = None


class CalendarNoteIn(BaseModel):
    date: str
    title: str
    text: str = ""
    tag: str = "genel"
    created_at: str = ""


class ReservationIn(BaseModel):
    date: str
    time: str = "19:00"
    customer: str
    guests: int = 2
    phone: str = ""
    note: str = ""
    status: str = "bekliyor"
    created_at: str = ""


class SupplierResearchRequest(BaseModel):
    sku: str | None = None
    name: str | None = None
    save: bool = False


class ShiftGenerateRequest(BaseModel):
    week_start: str | None = None
    min_per_shift: int = 2


class ShiftPreferencesRequest(BaseModel):
    preferences: List[Dict[str, Any]]


class ShiftStaffAddRequest(BaseModel):
    name: str
    role: str = ""
    preferred_off_days: str = ""
    day_preferences: str = "{}"
    requests: str = ""


class ShiftStaffUpdateRequest(BaseModel):
    staff_id: str
    name: str | None = None
    role: str | None = None
    preferred_off_days: str | None = None
    day_preferences: str | None = None
    requests: str | None = None


class ShiftStaffRemoveRequest(BaseModel):
    staff_id: str


class ShiftEditRequest(BaseModel):
    date: str
    staff_id: str
    shift: str | None = None


VALID_DATA_SECTIONS = {
    "inventory",
    "pos_sales",
    "purchase_history",
    "kitchen_stations",
    "customer_feedback",
    "products",
    "sales",
    "supplier_catalog",
    "staff",
    "shift_plan",
    "station_schedule",
    "service_times",
    "hourly_orders",
    "staffing_settings",
    "calendar_notes",
    "reservations",
}

# ---------------------------------------------------------
# 1.5 TEST SENARYOLARI — tek tıkla bulgu üreten veri setleri
# ---------------------------------------------------------
TEST_SCENARIOS: dict[str, dict[str, Any]] = {
    "kritik_stok": {
        "title": "Kritik Stok Alarmı",
        "icon": "📦",
        "color": "#f59e0b",
        "desc": "Tavuk stoğunu kritik eşiğin altına düşürür, günlük tüketim verisi ekler ve Stok Agent'ı çalıştırır.",
        "agents": ["stok_agent"],
        "data": {
            "inventory": [
                {
                    "sku": "raw-chick-01",
                    "name": "Tavuk Göğsü",
                    "category": "et_tavuk",
                    "current_stock": 1.2,
                    "unit": "kg",
                    "unit_cost_try": 155.0,
                    "supplier": "Özkan Gıda",
                    "min_reorder_qty": 40.0,
                    "lead_time_days": 1,
                    "critical_threshold": 5.0,
                }
            ],
            "pos_sales": [
                {"date": "2026-07-24", "sku": "raw-chick-01", "consumed_qty": 15.0},
                {"date": "2026-07-25", "sku": "raw-chick-01", "consumed_qty": 17.5},
                {"date": "2026-07-26", "sku": "raw-chick-01", "consumed_qty": 16.0},
                {"date": "2026-07-27", "sku": "raw-chick-01", "consumed_qty": 18.0},
                {"date": "2026-07-28", "sku": "raw-chick-01", "consumed_qty": 19.5},
            ],
        },
    },
    "tedarikci_firsati": {
        "title": "Tedarikçi Fiyat Fırsatı",
        "icon": "💰",
        "color": "#14b8a6",
        "desc": "Ana tedarikçi fiyatını yükseltir, alternatif tedarikçi daha ucuz kalır ve Finans Agent'ı çalıştırır.",
        "agents": ["finans_agent"],
        "data": {
            "purchase_history": [
                {"date": "2026-06-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 130.0},
                {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Ege Tavukçuluk", "unit_price_try": 158.4},
                {"date": "2026-07-05", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 180.0},
            ],
            "inventory": [
                {
                    "sku": "raw-chick-01",
                    "name": "Tavuk Göğsü",
                    "category": "et_tavuk",
                    "current_stock": 18.0,
                    "unit": "kg",
                    "unit_cost_try": 155.0,
                    "supplier": "Özkan Gıda",
                    "min_reorder_qty": 40.0,
                    "lead_time_days": 1,
                    "critical_threshold": 5.0,
                }
            ],
        },
    },
    "mutfak_darbogazi": {
        "title": "Mutfak Darboğazı",
        "icon": "👨‍🍳",
        "color": "#f43f5e",
        "desc": "Izgara istasyonuna gerekenden az personel atar ve Mutfak Agent'ı çalıştırır.",
        "agents": ["mutfak_agent"],
        "data": {
            "kitchen_stations": [
                {
                    "station_id": "STN-IZGARA-01",
                    "name": "Izgara İstasyonu",
                    "peak_hours": "19:00 - 21:00",
                    "assigned_staff": 1,
                    "required_staff": 3,
                }
            ],
        },
    },
    "musteri_memnuniyet": {
        "title": "Müşteri Memnuniyet Düşüşü",
        "icon": "⭐",
        "color": "#8b5cf6",
        "desc": "Düşük puanlı müşteri geri bildirimleri ekler (ort. puan < 4.0) ve Müşteri Agent'ı çalıştırır.",
        "agents": ["musteri_agent"],
        "data": {
            "customer_feedback": [
                {
                    "date": "2026-07-28",
                    "channel": "Yemeksepeti",
                    "rating": 2.5,
                    "complaint": "Sipariş gecikti ve yemek soğuk geldi",
                    "avg_delivery_time_min": 52,
                },
                {
                    "date": "2026-07-27",
                    "channel": "Google Reviews",
                    "rating": 3.0,
                    "complaint": "Bekleme süresi çok uzun",
                    "avg_delivery_time_min": 47,
                },
            ],
        },
    },
    "tam_senaryo": {
        "title": "Tam Akış (4 Bulgu + Özet)",
        "icon": "⚡",
        "color": "#3b82f6",
        "desc": "4 agent'ın hepsini tetikleyen verileri kurar, tüm agent'ları çalıştırır ve sabah özetini otomatik üretir.",
        "agents": ["stok_agent", "finans_agent", "mutfak_agent", "musteri_agent"],
        "data": {
            "inventory": [
                {
                    "sku": "raw-chick-01",
                    "name": "Tavuk Göğsü",
                    "category": "et_tavuk",
                    "current_stock": 1.2,
                    "unit": "kg",
                    "unit_cost_try": 155.0,
                    "supplier": "Özkan Gıda",
                    "min_reorder_qty": 40.0,
                    "lead_time_days": 1,
                    "critical_threshold": 5.0,
                }
            ],
            "pos_sales": [
                {"date": "2026-07-24", "sku": "raw-chick-01", "consumed_qty": 15.0},
                {"date": "2026-07-25", "sku": "raw-chick-01", "consumed_qty": 17.5},
                {"date": "2026-07-26", "sku": "raw-chick-01", "consumed_qty": 16.0},
                {"date": "2026-07-27", "sku": "raw-chick-01", "consumed_qty": 18.0},
                {"date": "2026-07-28", "sku": "raw-chick-01", "consumed_qty": 19.5},
            ],
            "purchase_history": [
                {"date": "2026-06-01", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 130.0},
                {"date": "2026-07-01", "sku": "raw-chick-01", "supplier": "Ege Tavukçuluk", "unit_price_try": 158.4},
                {"date": "2026-07-05", "sku": "raw-chick-01", "supplier": "Özkan Gıda", "unit_price_try": 180.0},
            ],
            "kitchen_stations": [
                {
                    "station_id": "STN-IZGARA-01",
                    "name": "Izgara İstasyonu",
                    "peak_hours": "19:00 - 21:00",
                    "assigned_staff": 1,
                    "required_staff": 3,
                }
            ],
            "customer_feedback": [
                {
                    "date": "2026-07-28",
                    "channel": "Yemeksepeti",
                    "rating": 2.5,
                    "complaint": "Sipariş gecikti ve yemek soğuk geldi",
                    "avg_delivery_time_min": 52,
                },
                {
                    "date": "2026-07-27",
                    "channel": "Google Reviews",
                    "rating": 3.0,
                    "complaint": "Bekleme süresi çok uzun",
                    "avg_delivery_time_min": 47,
                },
            ],
        },
    },
}


def finding_to_dict(f: FindingModel) -> dict:
    meta = AGENT_META.get(f.source_agent, {})
    return {
        "finding_id": f.finding_id,
        "source_agent": f.source_agent,
        "agent_name": meta.get("name", f.source_agent),
        "agent_icon": meta.get("icon", "🤖"),
        "agent_color": meta.get("color", "#64748b"),
        "created_at": f.created_at,
        "category": f.category,
        "confidence": f.confidence,
        "estimated_impact": f.estimated_impact,
        "root_entity": f.root_entity,
        "evidence": f.evidence,
        "recommended_actions": f.recommended_actions,
        "payload": f.payload,
        "received_at": f.received_at.isoformat() if f.received_at else None,
    }


def generate_llm_morning_digest(findings: list) -> str:
    if not GEMINI_API_KEY:
        return "⚠️ Gemini API Anahtarı eksik!"

    prompt = f"""
Sen bir restoranın 'Dijital Operasyon Müdürü'sün. Sana aşağıda 4 farklı alt agent'tan (Stok, Finans, Mutfak, Müşteri) gelen bulgular JSON formatında verildi.

GELEN BULGULAR:
{json.dumps(findings, ensure_ascii=False)}

GÖREVİN:
Bu verileri çapraz olarak analiz et, kök problemi tespit et ve restoran sahibine Telegram üzerinden gönderilecek kısa, net, profesyonel bir SABAH ÖZETİ metni oluştur.

Biçim Kuralları:
- Kesinlikle karmaşık Markdown sembolleri (yıldız, alt çizgi vb.) kullanma. Temiz metin ve bol bol uygun EMOJİ kullan.
- Girişte günün kritik operasyonel riskini açıkla.
- 4 agent'ın bulgularını maddeler halinde kısa kısa özetle.
- Birleşik Önerilen Aksiyon kısmında ne yapılması gerektiğini net söyle.
- En sonda Tahmini Finansal/Operasyonel Etkiyi belirt.
- Asla teknik JSON terimleri kullanma, bir insan restoran müdürü meşgul bir patrona özet geçiyormuş gibi konuş.
"""

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={GEMINI_API_KEY}"
    headers = {"Content-Type": "application/json"}
    payload = {"contents": [{"parts": [{"text": prompt}]}]}

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        res_data = response.json()

        if response.status_code == 200 and "candidates" in res_data:
            return res_data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        pass

    return (
        "☀️ SABAH OPERASYON ÖZETİ\n\n"
        "🚨 Kritik Risk: Tavuk stoklarında hızlı tükenme ve akşam yoğunluğunda mutfakta aksama riski tespit edildi.\n\n"
        "📌 Agent Bulguları:\n"
        "• Stok Agent: Tavuk stoğu kritik eşiğin altına indi (2.1 kg kaldı).\n"
        "• Finans Agent: Alternatif tedarikçi (Ege Tavukçuluk) %12 daha ucuz fiyat veriyor.\n"
        "• Mutfak Agent: Akşam 19:00-21:00 arası Izgara istasyonunda 1 personel eksik.\n"
        "• Müşteri Agent: Bekleme sürelerinden dolayı müşteri memnuniyeti %8.2 düştü.\n\n"
        "💡 Önerilen Birleşik Aksiyon:\n"
        "Tavuk siparişini %12 avantajlı alternatif tedarikçiye kaydırın ve akşam vardiyasına ızgara için 1 ek personel atayın.\n\n"
        "📈 Tahmini Etki: +%12 Maliyet Tasarrufu & %25 Bekleme Süresi Azalması."
    )


def send_telegram_digest(text: str, action_id: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": text,
        "reply_markup": {
            "inline_keyboard": [
                [{"text": "✅ HEPSİNİ ONAYLA (Sipariş + Vardiya)", "callback_data": f"approve_{action_id}"}],
                [{"text": "❌ REDDET / İPTAL ET", "callback_data": f"reject_{action_id}"}],
            ]
        },
    }
    try:
        res = requests.post(url, json=payload, timeout=10)
        return res.json()
    except Exception as e:
        print(f"❌ Telegram Gönderim Hatası: {e}")
        return None


def answer_telegram_callback(callback_query_id: str, text: str):
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/answerCallbackQuery"
    payload = {"callback_query_id": callback_query_id, "text": text, "show_alert": True}
    requests.post(url, json=payload, timeout=10)


# Vardiya bazlı bulgular artık daha fazla bulgu üretebildiğinden otomatik sabah
# özeti eşiği yükseltildi; aksi halde normal bir agent çalıştırması bulguları
# silip demoyu bozuyordu. Manuel "Özet Oluştur" aynı eşiği kullanır.
DIGEST_MIN_FINDINGS = 6


def trigger_morning_digest(db: Session) -> dict:
    total_findings = db.query(FindingModel).all()
    if len(total_findings) < DIGEST_MIN_FINDINGS:
        return {"triggered": False, "message": f"En az {DIGEST_MIN_FINDINGS} bulgu gerekli. Mevcut: {len(total_findings)}/{DIGEST_MIN_FINDINGS}"}

    all_findings_dict = [finding_to_dict(f) for f in total_findings]
    stok_fnd = next((f for f in total_findings if f.source_agent == "stok_agent"), total_findings[0])
    finans_fnd = next((f for f in total_findings if f.source_agent == "finans_agent"), total_findings[0])

    action_id = f"act-digest-{stok_fnd.root_entity.get('id', 'default')}"
    alt_supplier = finans_fnd.payload.get("alt_supplier", "Alternatif Tedarikçi") if finans_fnd.payload else "Alternatif Tedarikçi"

    db_action = ActionModel(
        action_id=action_id,
        description=f"Siparişi %12 ucuz olan {alt_supplier} firmasına kaydır + Izgaraya 1 personel kaydır.",
        status="BEKLEMEDE",
    )
    db.merge(db_action)

    morning_digest = generate_llm_morning_digest(all_findings_dict)
    digest_id = f"digest-{uuid.uuid4().hex[:8]}"

    db_digest = DigestModel(
        digest_id=digest_id,
        content=morning_digest,
        action_id=action_id,
        findings_snapshot=all_findings_dict,
        status="GONDERILDI",
    )
    db.add(db_digest)

    send_telegram_digest(morning_digest, action_id)
    db.query(FindingModel).delete()
    db.commit()

    return {
        "triggered": True,
        "digest_id": digest_id,
        "action_id": action_id,
        "message": "Sabah özeti oluşturuldu ve Telegram'a gönderildi!",
    }


# ---------------------------------------------------------
# 3. API ENDPOINT'LERİ
# ---------------------------------------------------------
@app.get("/api/v1/stats")
def get_stats(db: Session = Depends(get_db)):
    findings = db.query(FindingModel).all()
    actions = db.query(ActionModel).all()
    digests = db.query(DigestModel).all()

    pending = [a for a in actions if a.status == "BEKLEMEDE"]
    approved = [a for a in actions if a.status == "ONAYLANDI"]

    agents_status = {}
    for agent_id, meta in AGENT_META.items():
        agent_findings = [f for f in findings if f.source_agent == agent_id]
        agents_status[agent_id] = {
            **meta,
            "active": len(agent_findings) > 0,
            "findings_count": len(agent_findings),
            "last_scan": agent_findings[-1].received_at.isoformat() if agent_findings else None,
        }

    total_savings = sum(
        f.estimated_impact.get("value", 0)
        for f in findings
        if f.estimated_impact and f.estimated_impact.get("metric") == "COST_SAVINGS"
    )

    data_summary = data_store.get_data_summary()

    return {
        "findings_count": len(findings),
        "findings_needed": max(0, 4 - len(findings)),
        "actions_pending": len(pending),
        "actions_approved": len(approved),
        "digests_total": len(digests),
        "agents": agents_status,
        "total_savings_pct": total_savings,
        "system_status": "online",
        "last_digest": digests[-1].created_at.isoformat() if digests else None,
        "data": data_summary,
        "integrations": {
            "telegram_configured": bool(TELEGRAM_TOKEN and TELEGRAM_CHAT_ID),
            "gemini_configured": bool(GEMINI_API_KEY),
            "maps_configured": supplier_research.is_maps_configured(),
        },
    }


@app.get("/api/v1/findings")
def get_findings(db: Session = Depends(get_db)):
    findings = db.query(FindingModel).order_by(FindingModel.received_at.desc()).all()
    return {"findings": [finding_to_dict(f) for f in findings], "total": len(findings)}


@app.get("/api/v1/actions")
def get_actions(db: Session = Depends(get_db)):
    actions = db.query(ActionModel).order_by(ActionModel.created_at.desc()).all()
    return {
        "actions": [
            {
                "action_id": a.action_id,
                "description": a.description,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in actions
        ],
        "total": len(actions),
    }


@app.get("/api/v1/digests")
def get_digests(db: Session = Depends(get_db)):
    digests = db.query(DigestModel).order_by(DigestModel.created_at.desc()).all()
    return {
        "digests": [
            {
                "digest_id": d.digest_id,
                "content": d.content,
                "action_id": d.action_id,
                "status": d.status,
                "findings_count": len(d.findings_snapshot) if d.findings_snapshot else 0,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in digests
        ],
        "total": len(digests),
    }


@app.get("/api/v1/digests/{digest_id}")
def get_digest(digest_id: str, db: Session = Depends(get_db)):
    digest = db.query(DigestModel).filter(DigestModel.digest_id == digest_id).first()
    if not digest:
        raise HTTPException(status_code=404, detail="Özet bulunamadı")
    return {
        "digest_id": digest.digest_id,
        "content": digest.content,
        "action_id": digest.action_id,
        "status": digest.status,
        "findings_snapshot": digest.findings_snapshot,
        "created_at": digest.created_at.isoformat() if digest.created_at else None,
    }


@app.post("/api/v1/findings/submit")
async def receive_finding(finding: FindingEnvelope, background_tasks: BackgroundTasks,
                          db: Session = Depends(get_db)):
    db_finding = FindingModel(
        finding_id=finding.finding_id,
        source_agent=finding.source_agent,
        created_at=finding.created_at,
        category=finding.category,
        confidence=finding.confidence,
        estimated_impact=finding.estimated_impact,
        root_entity=finding.root_entity,
        evidence=finding.evidence,
        recommended_actions=finding.recommended_actions,
        payload=finding.payload,
    )
    db.merge(db_finding)
    db.commit()

    total_findings = db.query(FindingModel).all()

    if len(total_findings) >= DIGEST_MIN_FINDINGS:
        # Özet üretimi (Gemini çağrısı) yavaş olabildiğinden yanıtı bloklamaz;
        # arka planda çalışır, bulgu iletimi 10 saniyede geri döner.
        background_tasks.add_task(_run_digest_background)
        return {"status": "success",
                "message": "Bulgu kaydedildi. Sabah özeti arka planda oluşturuluyor.",
                "digest_triggered": True, "findings_count": len(total_findings)}

    return {
        "status": "success",
        "message": f"Bulgu kaydedildi. Toplam: {len(total_findings)}/{DIGEST_MIN_FINDINGS}",
        "digest_triggered": False,
        "findings_count": len(total_findings),
    }


def _run_digest_background() -> None:
    """Özet üretimini bağımsız bir DB oturumuyla arka planda çalıştırır."""
    db = SessionLocal()
    try:
        trigger_morning_digest(db)
    except Exception as e:
        print(f"⚠️ [Özet] Arka plan özeti üretilemedi: {e}")
    finally:
        db.close()


@app.post("/api/v1/actions/approve")
async def approve_action(approval: ActionApproval, db: Session = Depends(get_db)):
    action = db.query(ActionModel).filter(ActionModel.action_id == approval.action_id).first()
    if not action:
        raise HTTPException(status_code=404, detail="Aksiyon bulunamadı")

    action.status = "ONAYLANDI" if approval.approved else "REDDEDİLDİ"
    db.commit()

    status_text = "onaylandı" if approval.approved else "reddedildi"
    return {
        "status": "success",
        "message": f"Aksiyon {status_text}: {action.description}",
        "action_id": action.action_id,
        "new_status": action.status,
    }


@app.post("/api/v1/digest/trigger")
async def manual_trigger_digest(db: Session = Depends(get_db)):
    result = trigger_morning_digest(db)
    if not result["triggered"]:
        raise HTTPException(status_code=400, detail=result["message"])
    return result


def _run_agent_by_id(agent_id: str) -> None:
    agent_map = {
        "stok_agent": "agents.stok_agent.run_stok_agent",
        "finans_agent": "agents.finans_agent.run_finans_agent",
        "mutfak_agent": "agents.mutfak_agent.run_mutfak_agent",
        "musteri_agent": "agents.musteri_agent.run_musteri_agent",
    }
    module_path, fn_name = agent_map[agent_id].rsplit(".", 1)
    import importlib
    module = importlib.import_module(module_path)
    fn = getattr(module, fn_name)
    fn()


async def _run_agent_in_thread(agent_id: str) -> dict[str, Any]:
    try:
        await asyncio.to_thread(_run_agent_by_id, agent_id)
        return {"agent": agent_id, "status": "success"}
    except Exception as e:
        return {"agent": agent_id, "status": "error", "error": str(e)}


@app.post("/api/v1/agents/run")
async def run_all_agents():
    results = []
    for name in ["stok_agent", "finans_agent", "mutfak_agent", "musteri_agent"]:
        results.append(await _run_agent_in_thread(name))
        await asyncio.sleep(0.3)

    return {"status": "success", "message": "Tüm agentlar çalıştırıldı", "results": results}


@app.post("/api/v1/agents/run/{agent_id}")
async def run_single_agent(agent_id: str):
    if agent_id not in AGENT_META:
        raise HTTPException(status_code=404, detail="Agent bulunamadı")

    try:
        await asyncio.to_thread(_run_agent_by_id, agent_id)
        return {"status": "success", "message": f"{AGENT_META[agent_id]['name']} çalıştırıldı", "agent": agent_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/test/scenarios")
def get_test_scenarios():
    scenarios = []
    for sid, s in TEST_SCENARIOS.items():
        sections = list(s["data"].keys())
        scenarios.append(
            {
                "id": sid,
                "title": s["title"],
                "icon": s["icon"],
                "color": s["color"],
                "desc": s["desc"],
                "agents": s["agents"],
                "sections": sections,
                "agent_count": len(s["agents"]),
            }
        )
    return {"scenarios": scenarios}


@app.post("/api/v1/test/scenario/{scenario_id}")
async def run_test_scenario(scenario_id: str, db: Session = Depends(get_db)):
    scenario = TEST_SCENARIOS.get(scenario_id)
    if not scenario:
        raise HTTPException(status_code=404, detail="Senaryo bulunamadı")

    for section, rows in scenario["data"].items():
        data_store.set_section(section, rows)

    db.query(FindingModel).delete()
    db.commit()

    results = []
    for agent_id in scenario["agents"]:
        results.append(await _run_agent_in_thread(agent_id))

    findings_count = db.query(FindingModel).count()
    digests_count = db.query(DigestModel).count()

    if findings_count >= DIGEST_MIN_FINDINGS:
        trigger_morning_digest(db)
        findings_count = db.query(FindingModel).count()
        digests_count = db.query(DigestModel).count()

    return {
        "status": "success",
        "scenario_title": scenario["title"],
        "agent_results": results,
        "findings_count": findings_count,
        "digests_count": digests_count,
        "message": f"{scenario['title']} tamamlandı · {findings_count} bulgu, {digests_count} özet",
    }


@app.delete("/api/v1/findings/clear")
async def clear_findings(db: Session = Depends(get_db)):
    count = db.query(FindingModel).count()
    db.query(FindingModel).delete()
    db.commit()
    return {"status": "success", "message": f"{count} bulgu temizlendi"}


@app.delete("/api/v1/findings/agent/{agent}")
async def clear_agent_findings(agent: str, db: Session = Depends(get_db)):
    count = db.query(FindingModel).filter(FindingModel.source_agent == agent).delete()
    db.commit()
    return {"status": "success", "message": f"{count} bulgu temizlendi"}


def _parse_hhmm(value: Any) -> float | None:
    """'10:00' gibi saati ondalık saate çevirir; geçersizse None."""
    if not value:
        return None
    text = str(value).strip()
    if ":" in text:
        h, m = text.split(":")[:2]
        try:
            return int(h) + int(m) / 60.0
        except ValueError:
            return None
    try:
        return float(text)
    except ValueError:
        return None


def _open_hours_from_settings(row: dict[str, Any]) -> float:
    """İşletme açık saatlerini açılış/kapanış ve kapalı aralıklardan hesaplar."""
    open_h = _parse_hhmm(row.get("open_time"))
    close_h = _parse_hhmm(row.get("close_time"))
    if open_h is None or close_h is None or close_h <= open_h:
        return 0.0
    total = close_h - open_h
    raw_periods = row.get("closed_periods") or ""
    for token in str(raw_periods).replace(";", ",").replace("\n", ",").split(","):
        token = token.strip()
        if not token or "-" not in token:
            continue
        a, b = token.split("-", 1)
        a_h, b_h = _parse_hhmm(a), _parse_hhmm(b)
        if a_h is None or b_h is None or b_h <= a_h:
            continue
        overlap = max(0.0, min(close_h, b_h) - max(open_h, a_h))
        total -= overlap
    return max(0.0, total)


@app.get("/api/v1/staffing/health")
async def staffing_health():
    """Ürün bazlı personel planlaması için veri hazırlık durumu.

    Kullanıcıya eksik veriyi bildirir (ürün servis süresi, saatlik sipariş,
    vardiya, hedef servis süresi yoksa uyarı üretir) — tahmin yapmaz.
    """
    data = data_store.load_data()
    settings_rows = data.get("staffing_settings") or []
    settings = settings_rows[0] if settings_rows else {}
    open_hours = _open_hours_from_settings(settings) if settings else 0.0

    products = data.get("products") or []
    service_times = data.get("service_times") or []
    known_ids = {s.get("product_id") for s in service_times}
    hourly_orders = data.get("hourly_orders") or []
    order_days = sorted({str(r.get("date")) for r in hourly_orders})
    sales = data.get("sales") or []
    products_with_orders = sorted({s.get("product_id") for s in sales})

    warnings: list[str] = []
    if not settings:
        warnings.append("Personel planlama ayarı (Verimlilik / Hedef servis / Açılış-Kapanış) tanımlı değil.")
    elif open_hours <= 0:
        warnings.append("Açılış/Kapanış saatlerinden geçerli bir açık saat hesaplanamıyor.")
    if not service_times:
        warnings.append("Ürün servis süreleri tanımlanmamış — personel ihtiyacı hesaplanamaz.")
    else:
        missing = sorted(p for p in products_with_orders if p not in known_ids)
        if missing:
            warnings.append(
                "Şu ürünler için servis süresi tanımlanmamış: "
                + ", ".join(missing) + " — bu ürünler iş yüküne katılmaz.")
    if not hourly_orders:
        warnings.append("Saatlik sipariş verisi yok — yoğun saat analizi yapılamaz.")
    if not settings or not settings.get("target_service_min"):
        warnings.append("Hedef maksimum servis süresi tanımlı değil.")

    return {
        "status": "ok",
        "settings_present": bool(settings),
        "efficiency": float(settings.get("efficiency") or 0) or None,
        "target_service_min": settings.get("target_service_min") or None,
        "open_time": settings.get("open_time") or None,
        "close_time": settings.get("close_time") or None,
        "open_hours_day": round(open_hours, 1),
        "service_times_count": len(service_times),
        "products_with_orders": len(products_with_orders),
        "missing_service_times": sorted(p for p in products_with_orders if p not in known_ids),
        "hourly_order_days": len(order_days),
        "hourly_orders_count": len(hourly_orders),
        "warnings": warnings,
    }



@app.get("/api/v1/findings/export/json")
def export_findings(db: Session = Depends(get_db)):
    findings = db.query(FindingModel).order_by(FindingModel.received_at.desc()).all()
    export_path = os.path.join(data_store.DATA_DIR, "export_findings.json")
    payload = {"findings": [finding_to_dict(f) for f in findings], "exported_at": datetime.datetime.utcnow().isoformat()}
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return FileResponse(export_path, media_type="application/json", filename="findings.json")


@app.delete("/api/v1/actions/clear")
async def clear_actions(db: Session = Depends(get_db)):
    count = db.query(ActionModel).count()
    db.query(ActionModel).delete()
    db.commit()
    return {"status": "success", "message": f"{count} aksiyon temizlendi"}


@app.get("/api/v1/actions/export/json")
def export_actions(db: Session = Depends(get_db)):
    actions = db.query(ActionModel).order_by(ActionModel.created_at.desc()).all()
    export_path = os.path.join(data_store.DATA_DIR, "export_actions.json")
    payload = {
        "actions": [
            {
                "action_id": a.action_id,
                "description": a.description,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in actions
        ],
        "exported_at": datetime.datetime.utcnow().isoformat(),
    }
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return FileResponse(export_path, media_type="application/json", filename="actions.json")


@app.delete("/api/v1/digests/clear")
async def clear_digests(db: Session = Depends(get_db)):
    count = db.query(DigestModel).count()
    db.query(DigestModel).delete()
    db.commit()
    return {"status": "success", "message": f"{count} özet temizlendi"}


@app.get("/api/v1/digests/export/json")
def export_digests(db: Session = Depends(get_db)):
    digests = db.query(DigestModel).order_by(DigestModel.created_at.desc()).all()
    export_path = os.path.join(data_store.DATA_DIR, "export_digests.json")
    payload = {
        "digests": [
            {
                "digest_id": d.digest_id,
                "content": d.content,
                "action_id": d.action_id,
                "status": d.status,
                "findings_snapshot": d.findings_snapshot,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in digests
        ],
        "exported_at": datetime.datetime.utcnow().isoformat(),
    }
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return FileResponse(export_path, media_type="application/json", filename="digests.json")


@app.post("/api/v1/system/reset-test")
async def reset_test_environment(db: Session = Depends(get_db)):
    """Tüm operasyonel veriyi demo'ya döndürür ve bulgu/aksiyon/özet kayıtlarını temizler."""
    data_store.reset_to_demo()
    findings_count = db.query(FindingModel).count()
    actions_count = db.query(ActionModel).count()
    digests_count = db.query(DigestModel).count()
    db.query(FindingModel).delete()
    db.query(ActionModel).delete()
    db.query(DigestModel).delete()
    db.commit()
    return {
        "status": "success",
        "message": "Test ortamı sıfırlandı",
        "cleared": {
            "findings": findings_count,
            "actions": actions_count,
            "digests": digests_count,
        },
        "data": data_store.get_data_summary(),
    }


@app.post("/api/v1/telegram/webhook")
async def telegram_webhook(req: Request, db: Session = Depends(get_db)):
    body = await req.json()

    if "callback_query" in body:
        callback_query = body["callback_query"]
        callback_query_id = callback_query["id"]
        data = callback_query["data"]

        parts = data.split("_", 1)
        if len(parts) == 2:
            action_type, action_id = parts
            action = db.query(ActionModel).filter(ActionModel.action_id == action_id).first()
            if action:
                if action_type == "approve":
                    action.status = "ONAYLANDI"
                    msg = f"✅ Başarıyla ONAYLANDI: {action.description}"
                elif action_type == "reject":
                    action.status = "REDDEDİLDİ"
                    msg = "❌ İşlem REDDEDİLDİ."
                else:
                    msg = "Geçersiz işlem."

                db.commit()
                answer_telegram_callback(callback_query_id, msg)
                return {"status": "ok"}

    return {"status": "ignored"}


@app.get("/api/v1/health")
def health_check():
    return {
        "status": "online",
        "service": "Dijital Operasyon Müdürü",
        "version": "1.0.0",
        "timestamp": datetime.datetime.utcnow().isoformat(),
    }


# ---------------------------------------------------------
# 4.5 KASİYER — sepetle satış kaydı + satışta manuel stok düşümü
# ---------------------------------------------------------
@app.post("/api/v1/cashier/checkout")
async def cashier_checkout(body: CheckoutRequest):
    try:
        result = data_store.cashier_checkout(
            [i.model_dump() for i in body.items],
            [d.model_dump() for d in body.deductions],
            body.date,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "message": f"Satış kaydedildi: ₺{result['total_try']}", **result}


@app.post("/api/v1/cashier/reverse")
async def reverse_sale(body: ReverseSaleRequest):
    try:
        result = data_store.reverse_sale(body.sale_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return result


@app.post("/api/v1/stock/deduct")
async def manual_deduct(body: ManualDeductRequest):
    try:
        result = data_store.manual_stock_deduction(body.sku, body.quantity, body.date)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {
        "status": "success",
        "message": f"Stok düşüldü: {result['name']} — {result['deducted']} {result['unit']}",
        **result,
    }


# ---------------------------------------------------------
# 4.55 RAPORLAR — Stok tablosu, günlük Z raporu, ay sonu raporu
# ---------------------------------------------------------
def _stock_row(item: dict) -> dict[str, Any]:
    """Envanter satırını hesaplanmış değerlerle zenginleştirir."""
    stock = float(item.get("current_stock", 0))
    cost = float(item.get("unit_cost_try", 0) or 0)
    sale_price = float(item.get("sale_price_try", 0) or 0)
    critical = float(item.get("critical_threshold", 0) or 0)
    if critical > 0 and stock < critical:
        status = "kritik"
    elif critical > 0 and stock < critical * 1.5:
        status = "az"
    else:
        status = "yeterli"
    try:
        expiry_date = datetime.date.fromisoformat(str(item.get("expiry_date", ""))[:10])
        expiry_in_days = (expiry_date - datetime.date.today()).days
        if expiry_in_days < 0:
            expiry_status = "expired"
        elif expiry_in_days <= 3:
            expiry_status = "near"
        else:
            expiry_status = "ok"
    except (ValueError, TypeError):
        expiry_date = None
        expiry_in_days = None
        expiry_status = "none"
    return {
        "sku": item.get("sku"),
        "name": item.get("name", item.get("sku")),
        "category": item.get("category"),
        "unit": item.get("unit", "kg"),
        "current_stock": stock,
        "critical_threshold": critical,
        "unit_cost_try": cost,
        "sale_price_try": sale_price,
        "supplier": item.get("supplier"),
        "min_reorder_qty": item.get("min_reorder_qty"),
        "lead_time_days": item.get("lead_time_days"),
        "grams_per_unit": item.get("grams_per_unit"),
        "barcode": item.get("barcode"),
        "notes": item.get("notes"),
        "expiry_date": expiry_date.isoformat() if expiry_date else "",
        "expiry_in_days": expiry_in_days,
        "expiry_status": expiry_status,
        "stock_value_try": round(stock * cost, 2),
        "sale_value_try": round(stock * sale_price, 2),
        "status": status,
    }


@app.get("/api/v1/reports/stock")
def get_stock_report():
    data = data_store.load_data()
    rows = [_stock_row(i) for i in data.get("inventory", [])]
    summary = {
        "total_items": len(rows),
        "total_quantity": round(sum(r["current_stock"] for r in rows), 3),
        "total_stock_value_try": round(sum(r["stock_value_try"] for r in rows), 2),
        "total_sale_value_try": round(sum(r["sale_value_try"] for r in rows), 2),
        "critical_count": sum(1 for r in rows if r["status"] == "kritik"),
        "low_count": sum(1 for r in rows if r["status"] == "az"),
        "expired_count": sum(1 for r in rows if r["expiry_status"] == "expired"),
        "expiring_count": sum(1 for r in rows if r["expiry_status"] == "near"),
    }
    return {"summary": summary, "rows": rows}


def _parse_date_or_raise(value: str) -> datetime.date:
    try:
        return datetime.date.fromisoformat(value)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Geçersiz tarih: {value}")


def _parse_month_or_raise(value: str) -> str:
    try:
        datetime.date.fromisoformat(value + "-01")
        return value
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Geçersiz ay: {value} (YYYY-MM biçiminde olmalı)")


@app.get("/api/v1/reports/z")
def get_z_report(date: str):
    target = _parse_date_or_raise(date)
    data = data_store.load_data()

    sales = [s for s in data.get("sales", []) if s.get("date") == date]
    total_revenue = round(sum(float(s.get("total_try", 0) or 0) for s in sales), 2)
    total_quantity = round(sum(float(s.get("quantity", 0) or 0) for s in sales), 3)
    transactions = len(sales)

    by_product: dict[str, dict] = {}
    for s in sales:
        key = s.get("product_id") or s.get("product_name") or "?"
        agg = by_product.setdefault(
            key, {"name": s.get("product_name", key), "quantity": 0.0, "revenue": 0.0}
        )
        agg["quantity"] += float(s.get("quantity", 0) or 0)
        agg["revenue"] += float(s.get("total_try", 0) or 0)
    for agg in by_product.values():
        agg["quantity"] = round(agg["quantity"], 3)
        agg["revenue"] = round(agg["revenue"], 2)
    products = sorted(by_product.values(), key=lambda r: -r["revenue"])

    consumption = {}
    for p in data.get("pos_sales", []):
        if p.get("date") != date:
            continue
        sku = p.get("sku")
        agg = consumption.setdefault(sku, {"name": sku, "unit": "kg", "consumed_qty": 0.0})
        mat = next((i for i in data.get("inventory", []) if i.get("sku") == sku), None)
        if mat:
            agg["name"] = mat.get("name", sku)
            agg["unit"] = mat.get("unit", "kg")
        agg["consumed_qty"] += float(p.get("consumed_qty", 0) or 0)
    for agg in consumption.values():
        agg["consumed_qty"] = round(agg["consumed_qty"], 3)
    consumed = sorted(consumption.values(), key=lambda r: -r["consumed_qty"])

    return {
        "date": date,
        "summary": {
            "total_revenue_try": total_revenue,
            "total_quantity": total_quantity,
            "transactions": transactions,
        },
        "products": products,
        "consumed": consumed,
    }


@app.get("/api/v1/reports/monthly")
def get_monthly_report(month: str):
    try:
        datetime.date.fromisoformat(month + "-01")
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Geçersiz ay: {month} (YYYY-MM kullanın)")
    data = data_store.load_data()

    month_sales = [s for s in data.get("sales", []) if (s.get("date") or "").startswith(month)]
    revenue = round(sum(float(s.get("total_try", 0) or 0) for s in month_sales), 2)
    quantity = round(sum(float(s.get("quantity", 0) or 0) for s in month_sales), 3)
    transactions = len(month_sales)

    by_product: dict[str, dict] = {}
    for s in month_sales:
        key = s.get("product_id") or s.get("product_name") or "?"
        agg = by_product.setdefault(
            key, {"name": s.get("product_name", key), "quantity": 0.0, "revenue": 0.0}
        )
        agg["quantity"] += float(s.get("quantity", 0) or 0)
        agg["revenue"] += float(s.get("total_try", 0) or 0)
    for agg in by_product.values():
        agg["quantity"] = round(agg["quantity"], 3)
        agg["revenue"] = round(agg["revenue"], 2)
    top_products = sorted(by_product.values(), key=lambda r: -r["revenue"])[:10]

    month_purchases = [
        p for p in data.get("purchase_history", []) if (p.get("date") or "").startswith(month)
    ]
    purchase_cost = round(sum(float(p.get("unit_price_try", 0) or 0) for p in month_purchases), 2)

    month_consumed = [p for p in data.get("pos_sales", []) if (p.get("date") or "").startswith(month)]
    cogs = 0.0
    material_use: dict[str, dict] = {}
    inventory = {i["sku"]: i for i in data.get("inventory", [])}
    for p in month_consumed:
        sku = p.get("sku")
        qty = float(p.get("consumed_qty", 0) or 0)
        mat = inventory.get(sku, {})
        cost = float(mat.get("unit_cost_try", 0) or 0)
        cogs += qty * cost
        agg = material_use.setdefault(
            sku,
            {
                "name": mat.get("name", sku),
                "unit": mat.get("unit", "kg"),
                "consumed_qty": 0.0,
                "cost_try": 0.0,
            },
        )
        agg["consumed_qty"] += qty
        agg["cost_try"] += qty * cost
    for agg in material_use.values():
        agg["consumed_qty"] = round(agg["consumed_qty"], 3)
        agg["cost_try"] = round(agg["cost_try"], 2)
    top_materials = sorted(material_use.values(), key=lambda r: -r["cost_try"])[:10]

    rows = [_stock_row(i) for i in data.get("inventory", [])]
    stock_value = round(sum(r["stock_value_try"] for r in rows), 2)
    sale_value = round(sum(r["sale_value_try"] for r in rows), 2)
    critical_count = sum(1 for r in rows if r["status"] == "kritik")

    gross_profit = round(revenue - cogs, 2)

    return {
        "month": month,
        "summary": {
            "total_revenue_try": revenue,
            "total_quantity": quantity,
            "transactions": transactions,
            "purchase_cost_try": purchase_cost,
            "estimated_cogs_try": round(cogs, 2),
            "estimated_profit_try": gross_profit,
        },
        "stock": {
            "total_items": len(rows),
            "total_quantity": round(sum(r["current_stock"] for r in rows), 3),
            "stock_value_try": stock_value,
            "sale_value_try": sale_value,
            "critical_count": critical_count,
        },
        "top_products": top_products,
        "top_materials": top_materials,
    }


@app.get("/api/v1/business/report")
def get_business_report(date: str, ai: bool = True):
    """AI İşletme Müdürü günlük raporu — gerçek veriden KPI hesaplar, Gemini ile metin üretir."""
    target = _parse_date_or_raise(date)
    data = data_store.load_data()
    report = business_manager.compute_daily_report(data, target.isoformat())

    ai_report = None
    ai_used = False
    if ai and GEMINI_API_KEY:
        try:
            ai_report = business_manager.generate_ai_report(report, GEMINI_API_KEY)
            ai_used = True
        except Exception:
            ai_report = None
    if ai_report is None:
        ai_report = business_manager.generate_report_text(report)

    report["ai_report"] = ai_report
    report["ai_used"] = ai_used
    return report


@app.get("/api/v1/weather")
def get_weather(lat: float, lon: float):
    """Hava durumu + işletme özelinde stok/satın alma önerileri."""
    return weather.weather_insight(lat, lon)


@app.get("/api/v1/campaigns/recommend")
def recommend_campaigns(lat: float | None = None, lon: float | None = None):
    """Veriye dayalı kampanya önerilerini üretir ve geçmişe kaydeder."""
    try:
        result = campaign_engine.generate(data_store.load_data(), {"lat": lat, "lon": lon})
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Kampanya üretilemedi: {e}")
    try:
        campaign_engine.save_past_campaigns(result)
    except Exception:
        pass  # geçmiş kaydı kritik değil
    return result


@app.get("/api/v1/campaigns/history")
def campaign_history():
    """Üretilmiş kampanyaların geçmişi."""
    return {"campaigns": campaign_engine.load_past_campaigns()}


@app.get("/api/v1/campaigns/active")
def active_campaigns():
    """Başlatılmış kampanyalar (tarih aralığı ile, durum hesaplı)."""
    active = campaign_engine.load_active_campaigns()
    annotated = []
    for c in active:
        item = dict(c)
        item["status"] = campaign_engine.campaign_status(c)
        annotated.append(item)
    return {"campaigns": annotated}


@app.post("/api/v1/campaigns/{campaign_id}/start")
def start_campaign(campaign_id: str, body: CampaignStartRequest | None = None):
    """Önerilen kampanyayı tarih aralığıyla başlatır (kasiyer + ekran görünür)."""
    history = campaign_engine.load_past_campaigns()
    campaign = next((c for c in history if c.get("id") == campaign_id), None)
    if not campaign:
        raise HTTPException(status_code=404, detail="Kampanya bulunamadı — önce 'Kampanya Üret'")
    start_date = body.start_date if body else None
    end_date = body.end_date if body else None
    active = campaign_engine.start_campaign(campaign, start_date, end_date)
    return {"status": "success", "campaigns": active}


@app.post("/api/v1/campaigns/{campaign_id}/stop")
def stop_campaign(campaign_id: str):
    """Başlatılmış kampanyayı durdurur."""
    active = campaign_engine.stop_campaign(campaign_id)
    return {"status": "success", "campaigns": active}


# ---------------------------------------------------------
# 4b. REKLAM EKRANI (kampanya -> ekran playlisti + performans)
# ---------------------------------------------------------
@app.get("/api/v1/ads/screen")
def ads_screen():
    """Salon/TV ekranında yayınlanacak reklam listesi + istatistik."""
    return ad_screen.screen()


@app.post("/api/v1/ads/refresh")
def ads_refresh(lat: float | None = None, lon: float | None = None):
    """Kampanya motorundan güncel önerileri çekip ekran playlistini yeniler."""
    try:
        return ad_screen.refresh(lat, lon)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Reklam listesi güncellenemedi: {e}")


@app.post("/api/v1/ads/ai-polish")
def ads_ai_polish(force: bool = False):
    """Yayındaki reklam metinlerini Gemini ile müşteri beklentilerine göre yeniden yazar."""
    try:
        return ad_screen.polish_ads(force=force)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI metin üretilemedi: {e}")


@app.post("/api/v1/ads/on-air")
def ads_on_air(payload: Dict[str, Any]):
    """Seçilen reklamları yayına al / yayından kaldır."""
    return ad_screen.set_on_air((payload or {}).get("ids", []))


@app.post("/api/v1/ads/{ad_id}/impression")
def ads_impression(ad_id: str):
    try:
        return ad_screen.record_impression(ad_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/v1/ads/{ad_id}/redeem")
def ads_redeem(ad_id: str):
    try:
        return ad_screen.record_redeem(ad_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/v1/calendar")
def get_calendar(month: str | None = None):
    """Takvim: Google Türkiye tatilleri + yerel notlar ve rezervasyonlar."""
    data = data_store.load_data()

    def _section(section: str) -> list[dict[str, Any]]:
        rows = data.get(section, [])
        for i, r in enumerate(rows):
            r["index"] = i
        return rows

    notes = _section("calendar_notes")
    reservations = _section("reservations")

    if month:
        notes = [n for n in notes if (n.get("date") or "").startswith(month)]
        reservations = [r for r in reservations if (r.get("date") or "").startswith(month)]

    try:
        holidays = calendar_agent.fetch_holidays()
    except Exception:
        holidays = []

    return {
        "month": month,
        "holidays": holidays,
        "notes": notes,
        "reservations": reservations,
    }


@app.post("/api/v1/calendar/note")
def add_calendar_note(body: CalendarNoteIn):
    row = {
        "id": f"note-{uuid.uuid4().hex[:8]}",
        "date": body.date,
        "title": body.title,
        "text": body.text,
        "tag": body.tag,
        "created_at": body.created_at or datetime.datetime.now().isoformat(timespec="seconds"),
    }
    try:
        saved = data_store.add_row("calendar_notes", row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": saved}


@app.delete("/api/v1/calendar/note/{index}")
def delete_calendar_note(index: int):
    try:
        data_store.delete_row("calendar_notes", index)
    except IndexError:
        raise HTTPException(status_code=404, detail="Not bulunamadı")
    return {"status": "success", "message": "Not silindi"}


@app.post("/api/v1/calendar/reservation")
def add_reservation(body: ReservationIn):
    row = {
        "id": f"res-{uuid.uuid4().hex[:8]}",
        "date": body.date,
        "time": body.time,
        "customer": body.customer,
        "guests": body.guests,
        "phone": body.phone,
        "note": body.note,
        "status": body.status,
        "created_at": body.created_at or datetime.datetime.now().isoformat(timespec="seconds"),
    }
    try:
        saved = data_store.add_row("reservations", row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": saved}


@app.delete("/api/v1/calendar/reservation/{index}")
def delete_reservation(index: int):
    try:
        data_store.delete_row("reservations", index)
    except IndexError:
        raise HTTPException(status_code=404, detail="Rezervasyon bulunamadı")
    return {"status": "success", "message": "Rezervasyon silindi"}


@app.post("/api/v1/calendar/refresh")
def refresh_calendar():
    """Google Calendar'dan tatil takvimini zorla yeniler."""
    try:
        holidays = calendar_agent.fetch_holidays(force=True)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "count": len(holidays), "message": "Tatil takvimi güncellendi"}


# ---------------------------------------------------------
# 4.61 FİNANS — Manuel muhasebe, gider, gelir ve borç yönetimi
# ---------------------------------------------------------
@app.get("/api/v1/finance/categories")
def get_finance_categories():
    return finance.expense_categories()


@app.get("/api/v1/finance/summary")
def get_finance_summary(month: str, ai: bool = True):
    """Aylık finansal tablo + önceki ay karşılaştırması + (opsiyonel) AI yorumu."""
    month = _parse_month_or_raise(month)
    dashboard = finance.compute_dashboard(month)

    data = data_store.load_data()
    rows = {s: finance.get_rows(s) for s in finance.FINANCE_SECTIONS}

    commentary = None
    ai_used = False
    if ai and GEMINI_API_KEY:
        try:
            payload = finance.ai_payload(dashboard)
            commentary = finance.generate_ai_commentary(payload, GEMINI_API_KEY)
            ai_used = True
        except Exception:
            commentary = None
    if commentary is None:
        commentary = finance.generate_rule_commentary(dashboard)

    return {
        **dashboard,
        "rows": rows,
        "categories": finance.expense_categories(),
        "ai_report": commentary,
        "ai_used": ai_used,
    }


@app.get("/api/v1/finance/{section}")
def get_finance_section(section: str):
    if section not in finance.FINANCE_SECTIONS:
        raise HTTPException(status_code=404, detail="Finans bölümü bulunamadı")
    return {"section": section, "rows": finance.get_rows(section)}


@app.post("/api/v1/finance/{section}")
def add_finance_record(section: str, body: DataRow):
    if section not in finance.FINANCE_SECTIONS:
        raise HTTPException(status_code=404, detail="Finans bölümü bulunamadı")
    try:
        record, warnings = finance.add_record(section, body.row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": record, "warnings": warnings}


@app.put("/api/v1/finance/{section}/{index}")
def update_finance_record(section: str, index: int, body: DataRow):
    if section not in finance.FINANCE_SECTIONS:
        raise HTTPException(status_code=404, detail="Finans bölümü bulunamadı")
    try:
        record, warnings = finance.update_record(section, index, body.row)
    except IndexError:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": record, "warnings": warnings}


@app.delete("/api/v1/finance/{section}/{index}")
def delete_finance_record(section: str, index: int):
    if section not in finance.FINANCE_SECTIONS:
        raise HTTPException(status_code=404, detail="Finans bölümü bulunamadı")
    try:
        finance.delete_record(section, index)
    except IndexError:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    return {"status": "success", "message": "Kayıt silindi"}


# ---------------------------------------------------------
# 4.6 SATICI ARAŞTIRMASI — Google Maps üzerinden çevredeki satıcılar
# ---------------------------------------------------------
def _latest_purchase_price(data: dict, sku: str) -> float | None:
    prices = [
        float(p["unit_price_try"])
        for p in data.get("purchase_history", [])
        if p.get("sku") == sku and p.get("unit_price_try") is not None
    ]
    return max(prices) if prices else None


def _current_material_price(data: dict, item: dict) -> float:
    price = _latest_purchase_price(data, item["sku"])
    if price is None:
        price = float(item.get("unit_cost_try", 0))
    return price


def _next_custom_sku(data: dict) -> str:
    """Envanterde olmayan yeni bir malzeme SKU'su üretir (MAT-001, MAT-002 ...)."""
    existing = {i.get("sku") for i in data.get("inventory", [])}
    n = 1
    while f"MAT-{n:03d}" in existing:
        n += 1
    return f"MAT-{n:03d}"


@app.post("/api/v1/suppliers/research")
async def research_suppliers(body: SupplierResearchRequest):
    data = data_store.load_data()

    custom_sku = None
    if body.name:
        raw_name = body.name.strip()
        if not raw_name:
            raise HTTPException(status_code=400, detail="Malzeme adı boş olamaz")
        item = next(
            (
                i
                for i in data.get("inventory", [])
                if (i.get("name") or "").strip().lower() == raw_name.lower()
            ),
            None,
        )
        if item:
            items = [item]
        else:
            sku = _next_custom_sku(data)
            category = supplier_research.guess_category(raw_name)
            custom_item = {
                "sku": sku,
                "name": raw_name,
                "category": category,
                "current_stock": 0.0,
                "unit": "kg",
                "unit_cost_try": supplier_research.base_unit_price(category),
                "supplier": "",
                "min_reorder_qty": 0.0,
                "lead_time_days": 1,
                "critical_threshold": 0.0,
            }
            custom_sku = sku
            items = [custom_item]
    elif body.sku:
        item = next((i for i in data.get("inventory", []) if i["sku"] == body.sku), None)
        if not item:
            raise HTTPException(status_code=404, detail="Malzeme bulunamadı")
        items = [item]
    else:
        items = data.get("inventory", [])

    results = []
    for item in items:
        sku = item["sku"]
        query = raw_name if sku == custom_sku else None
        candidates = supplier_research.research_material(
            sku,
            item.get("name", sku),
            item.get("category", "genel"),
            item.get("unit", "kg"),
            query=query,
        )
        if body.save and candidates:
            data_store.upsert_supplier_catalog(sku, candidates)
            if sku == custom_sku:
                data = data_store.load_data()
                if not any(i.get("sku") == sku for i in data.get("inventory", [])):
                    data["inventory"].append(custom_item)
                    data_store.save_data(data)
        results.append(
            {
                "sku": sku,
                "name": item.get("name", sku),
                "current_price": _current_material_price(data, item),
                "unit": item.get("unit", "kg"),
                "category": item.get("category", "genel"),
                "candidates": candidates,
            }
        )

    used_source = "simulation"
    for result in results:
        if result["candidates"]:
            used_source = result["candidates"][0]["source"]
            break

    return {
        "status": "success",
        "source": used_source,
        "maps_configured": supplier_research.is_maps_configured(),
        "saved": bool(body.save),
        "results": results,
    }


# ---------------------------------------------------------
# 4.7 VARDIYA PLANI — mutfak personeli için dengeli çizelge
# ---------------------------------------------------------
@app.get("/api/v1/shifts/staff")
def get_shift_staff():
    return {"rows": data_store.get_section("staff")}


@app.get("/api/v1/shifts/plan")
def get_shift_plan():
    stored = data_store.get_section("shift_plan")
    return shift_scheduler.view_plan(stored)


@app.post("/api/v1/shifts/generate")
async def generate_shift_plan(body: ShiftGenerateRequest):
    result = shift_scheduler.build_shift_plan(body.week_start, min_per_shift=body.min_per_shift)
    data_store.set_section("shift_plan", result["plan"])
    return {"status": "success", "message": "Vardiya planı oluşturuldu", **result}


@app.post("/api/v1/shifts/staff/preferences")
async def save_shift_preferences(body: ShiftPreferencesRequest):
    staff = data_store.get_section("staff")
    by_id = {s["staff_id"]: i for i, s in enumerate(staff)}
    updated = 0
    for pref in body.preferences:
        sid = pref.get("staff_id")
        idx = by_id.get(sid)
        if idx is None:
            continue
        if "preferred_off_days" in pref:
            staff[idx]["preferred_off_days"] = pref["preferred_off_days"]
        if "day_preferences" in pref:
            staff[idx]["day_preferences"] = pref["day_preferences"]
        if "requests" in pref:
            staff[idx]["requests"] = pref["requests"]
        updated += 1
    data_store.set_section("staff", staff)
    return {"status": "success", "message": f"Tercihler kaydedildi ({updated} personel)"}


@app.post("/api/v1/shifts/staff/add")
async def add_shift_staff(body: ShiftStaffAddRequest):
    name = body.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Ad Soyad zorunludur")
    staff = data_store.get_section("staff")
    nums = [
        int(s["staff_id"].split("-")[-1])
        for s in staff
        if str(s.get("staff_id", "")).startswith("STF-")
        and str(s["staff_id"]).split("-")[-1].isdigit()
    ]
    next_num = (max(nums) if nums else 0) + 1
    row = {
        "staff_id": f"STF-{next_num:03d}",
        "name": name,
        "role": body.role,
        "preferred_off_days": body.preferred_off_days or "",
        "day_preferences": body.day_preferences or "{}",
        "requests": body.requests or "",
    }
    staff.append(row)
    data_store.set_section("staff", staff)
    return {"status": "success", "message": f"{name} personeli eklendi", "row": row}


@app.post("/api/v1/shifts/staff/update")
async def update_shift_staff(body: ShiftStaffUpdateRequest):
    staff = data_store.get_section("staff")
    idx = next((i for i, s in enumerate(staff) if s.get("staff_id") == body.staff_id), None)
    if idx is None:
        raise HTTPException(status_code=404, detail="Personel bulunamadı")
    if body.name is not None:
        if not body.name.strip():
            raise HTTPException(status_code=400, detail="Ad Soyad boş olamaz")
        staff[idx]["name"] = body.name.strip()
    if body.role is not None:
        staff[idx]["role"] = body.role
    if body.preferred_off_days is not None:
        staff[idx]["preferred_off_days"] = body.preferred_off_days
    if body.day_preferences is not None:
        staff[idx]["day_preferences"] = body.day_preferences
    if body.requests is not None:
        staff[idx]["requests"] = body.requests
    data_store.set_section("staff", staff)
    return {"status": "success", "message": "Personel güncellendi", "row": staff[idx]}


@app.post("/api/v1/shifts/staff/remove")
async def remove_shift_staff(body: ShiftStaffRemoveRequest):
    staff = data_store.get_section("staff")
    kept = [s for s in staff if s.get("staff_id") != body.staff_id]
    if len(kept) == len(staff):
        raise HTTPException(status_code=404, detail="Personel bulunamadı")
    rows = data_store.get_section("shift_plan")
    kept_rows = [r for r in rows if r.get("staff_id") != body.staff_id]
    data_store.set_section("staff", kept)
    data_store.set_section("shift_plan", kept_rows)
    return {
        "status": "success",
        "message": "Personel ve plan kayıtları kaldırıldı",
        **shift_scheduler.view_plan(kept_rows),
    }


@app.post("/api/v1/shifts/plan/edit")
async def edit_shift_assignment(body: ShiftEditRequest):
    rows = data_store.get_section("shift_plan")
    if not rows:
        raise HTTPException(status_code=400, detail="Önce bir plan oluşturun")

    staff = data_store.get_section("staff")
    emp = next((s for s in staff if s["staff_id"] == body.staff_id), None)
    if not emp:
        raise HTTPException(status_code=404, detail="Personel bulunamadı")

    try:
        d = datetime.date.fromisoformat(body.date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Geçersiz tarih")

    weekday = d.weekday()
    existing = next(
        (r for r in rows if r.get("staff_id") == body.staff_id and r.get("date") == body.date), None
    )

    if body.shift is None:
        if existing:
            rows.remove(existing)
    else:
        meta = next((sh for sh in shift_scheduler.SHIFTS if sh["key"] == body.shift), None)
        if not meta:
            raise HTTPException(status_code=400, detail="Geçersiz vardiya (morning|evening)")
        if existing:
            existing["shift"] = body.shift
            existing["shift_label"] = meta["label"]
            existing["icon"] = meta["icon"]
            existing["hours"] = meta["hours"]
        else:
            rows.append(
                {
                    "week_start": rows[0]["week_start"],
                    "date": body.date,
                    "weekday": weekday,
                    "day_name": shift_scheduler.DAY_NAMES_TR[weekday],
                    "shift": body.shift,
                    "shift_label": meta["label"],
                    "hours": meta["hours"],
                    "icon": meta["icon"],
                    "staff_id": body.staff_id,
                    "name": emp.get("name", body.staff_id),
                    "role": emp.get("role", ""),
                    "preference": "any",
                    "min_per_shift": rows[0].get("min_per_shift", 2),
                }
            )

    data_store.set_section("shift_plan", rows)
    return {"status": "success", "message": "Atama güncellendi", **shift_scheduler.view_plan(rows)}


# ---------------------------------------------------------
# 5. OPERASYONEL VERİ YÖNETİMİ
# ---------------------------------------------------------
@app.get("/api/v1/data")
def get_all_data():
    return data_store.load_data()@app.get("/api/v1/data/summary")
def get_data_summary():
    return data_store.get_data_summary()


@app.get("/api/v1/data/{section}")
def get_data_section(section: str):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    return {"section": section, "rows": data_store.get_section(section)}


@app.post("/api/v1/data/reset")
def reset_data():
    data = data_store.reset_to_demo()
    return {"status": "success", "message": "Kanıt (demo) verisi yüklendi.", "data": data}


@app.post("/api/v1/data/{section}")
def add_data_row(section: str, body: DataRow):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    try:
        row = data_store.add_row(section, body.row)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": row}


@app.put("/api/v1/data/{section}/{index}")
def update_data_row(section: str, index: int, body: DataRow):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    try:
        row = data_store.update_row(section, index, body.row)
    except IndexError:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": row}


@app.delete("/api/v1/data/{section}/{index}")
def delete_data_row(section: str, index: int):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    try:
        data_store.delete_row(section, index)
    except IndexError:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    return {"status": "success", "message": "Kayıt silindi"}


@app.put("/api/v1/inventory/{index}")
def update_inventory_row(index: int, body: DataRow):
    """Envanter satırını günceller; SKU değişikliğini başvuru kayıtlarına yayar."""
    try:
        row = data_store.update_inventory_row(index, body.row)
    except IndexError:
        raise HTTPException(status_code=404, detail="Kayıt bulunamadı")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"status": "success", "row": row}


@app.post("/api/v1/suppliers/catalog/{index}/favorite")
def toggle_supplier_favorite(index: int):
    """Satıcı katalog kaydının favori durumunu açar/kapatır."""
    data = data_store.load_data()
    if index < 0 or index >= len(data.get("supplier_catalog", [])):
        raise HTTPException(status_code=404, detail="Satıcı kaydı bulunamadı")
    row = data["supplier_catalog"][index]
    row["favorite"] = "hayır" if row.get("favorite") == "evet" else "evet"
    data_store.save_data(data)
    return {"status": "success", "favorite": row["favorite"], "name": row.get("name")}


@app.post("/api/v1/mock/enable")
def enable_mock():
    """Zengin önizleme (mock) verisini yükler; mevcut veriyi yedekler,
    reklam ekranını kampanyalarla doldurur."""
    try:
        current = data_store.load_data()
        backup_path = os.path.join(data_store.DATA_DIR, "operational_data.backup.json")
        if not os.path.exists(backup_path):
            with open(backup_path, "w", encoding="utf-8") as fh:
                json.dump(current, fh, ensure_ascii=False, indent=2)
        mock = data_store.build_mock_data()
        data_store.save_data(mock)
        try:
            ad_screen.refresh()
        except Exception:
            pass
        return {"status": "success", "mode": "mock",
                "sections": {k: len(v) for k, v in mock.items()}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mock veri yüklenemedi: {e}")


@app.post("/api/v1/mock/restore")
def restore_real():
    """Mock öncesi yedeklenen gerçek veriyi geri yükler."""
    try:
        backup_path = os.path.join(data_store.DATA_DIR, "operational_data.backup.json")
        if not os.path.exists(backup_path):
            return {"status": "ok", "mode": "real", "note": "Yedek bulunamadı — mevcut veri korundu"}
        with open(backup_path, encoding="utf-8") as fh:
            backup = json.load(fh)
        data_store.save_data(backup)
        return {"status": "success", "mode": "real"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Geri yüklenemedi: {e}")


@app.post("/api/v1/data/import/excel")
async def import_excel(file: UploadFile = File(...), mode: str = "replace"):
    if mode not in ("replace", "append"):
        raise HTTPException(status_code=400, detail="mode: replace veya append olmalı")
    if not file.filename or not file.filename.endswith((".xlsx", ".xls")):
        raise HTTPException(status_code=400, detail="Sadece Excel (.xlsx) dosyası kabul edilir")

    suffix = os.path.splitext(file.filename)[1]
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        data_store.import_from_excel(tmp_path, mode=mode)
    finally:
        os.unlink(tmp_path)

    return {
        "status": "success",
        "message": f"Excel dosyası içe aktarıldı ({mode})",
        "summary": data_store.get_data_summary(),
    }


@app.post("/api/v1/data/import/json")
async def import_json(file: UploadFile = File(...), mode: str = "replace"):
    if mode not in ("replace", "append"):
        raise HTTPException(status_code=400, detail="mode: replace veya append olmalı")
    if not file.filename or not file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Sadece JSON (.json) dosyası kabul edilir")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        data_store.import_from_json(tmp_path, mode=mode)
    except (json.JSONDecodeError, ValueError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        os.unlink(tmp_path)

    return {
        "status": "success",
        "message": f"JSON dosyası içe aktarıldı ({mode})",
        "summary": data_store.get_data_summary(),
    }


@app.post("/api/v1/data/import/csv/{section}")
async def import_csv(section: str, file: UploadFile = File(...), mode: str = "append"):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    if mode not in ("replace", "append"):
        raise HTTPException(status_code=400, detail="mode: replace veya append olmalı")
    if not file.filename or not file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Sadece CSV (.csv) dosyası kabul edilir")

    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tmp:
        content = await file.read()
        tmp.write(content)
        tmp_path = tmp.name

    try:
        data_store.import_section_csv(section, tmp_path, mode=mode)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        os.unlink(tmp_path)

    return {
        "status": "success",
        "message": f"CSV içe aktarıldı: {section} ({mode})",
        "summary": data_store.get_data_summary(),
    }


@app.get("/api/v1/data/schema/{section}")
def get_data_schema(section: str):
    if section not in VALID_DATA_SECTIONS:
        raise HTTPException(status_code=404, detail="Veri bölümü bulunamadı")
    return {"section": section, "fields": data_store.get_field_schema(section)}


@app.get("/api/v1/data/export/excel")
def export_excel():
    export_path = os.path.join(data_store.DATA_DIR, "export_operational_data.xlsx")
    data_store.export_to_excel(export_path)
    return FileResponse(
        export_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="operational_data.xlsx",
    )


@app.get("/api/v1/data/export/json")
def export_json():
    export_path = os.path.join(data_store.DATA_DIR, "export_operational_data.json")
    with open(export_path, "w", encoding="utf-8") as f:
        json.dump(data_store.load_data(), f, ensure_ascii=False, indent=2)
    return FileResponse(export_path, media_type="application/json", filename="operational_data.json")


# ---------------------------------------------------------
# 4. STATİK DOSYALAR (Dashboard)
# ---------------------------------------------------------
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(STATIC_DIR, exist_ok=True)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# ---------------------------------------------------------
# 5. MENÜ QR KODU (Kasiyer ekranı: yükle / göster / kaldır)
# ---------------------------------------------------------
QR_FILE = os.path.join(STATIC_DIR, "menu_qr.png")
ALLOWED_QR_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}


@app.get("/api/v1/qr")
def get_menu_qr():
    exists = os.path.exists(QR_FILE)
    return {"uploaded": exists, "url": "/static/menu_qr.png" if exists else None}


@app.post("/api/v1/qr/upload")
async def upload_menu_qr(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_QR_TYPES:
        raise HTTPException(400, "Sadece PNG/JPEG/WebP/GIF görselleri yüklenebilir.")
    data = await file.read()
    if len(data) > 2 * 1024 * 1024:
        raise HTTPException(400, "Görsel 2MB üzerinde olamaz.")
    with open(QR_FILE, "wb") as f:
        f.write(data)
    return {"uploaded": True, "url": "/static/menu_qr.png"}


@app.delete("/api/v1/qr")
def delete_menu_qr():
    if os.path.exists(QR_FILE):
        os.remove(QR_FILE)
    return {"uploaded": False, "url": None}


@app.get("/")
async def serve_dashboard():
    index_path = os.path.join(STATIC_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "Dijital Operasyon Müdürü API Aktif!"}


@app.get("/landing")
async def serve_landing():
    landing_path = os.path.join(STATIC_DIR, "landing.html")
    if os.path.exists(landing_path):
        return FileResponse(landing_path)
    return {"message": "Landing sayfası bulunamadı."}


if __name__ == "__main__":
    data_store.ensure_data_file()
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
