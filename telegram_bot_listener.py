import requests
from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes

# 🔑 TELEGRAM TOKEN - ortam değişkeninden alınır
import os
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")

async def button_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    data = query.data  # approve_act-digest-raw-chick-01 veya reject_...
    
    if data.startswith("approve_"):
        action_id = data.replace("approve_", "")
        
        # FastAPI API'mize onay isteği gönderiyoruz
        response = requests.post("http://127.0.0.1:8000/api/v1/actions/approve", json={
            "action_id": action_id,
            "approved": True
        })
        
        await query.edit_message_text(
            text=query.message.text + "\n\n===========================\n✅ **SİPARİŞ VE VARDİYA GÜNCELLEMESİ ONAYLANDI!**\n• Ege Et Deposu'na 40 kg Tavuk Göğüs siparişi iletildi.\n• Izgara istasyonuna 1 personel kaydırıldı.",
            parse_mode="Markdown"
        )
        
    elif data.startswith("reject_"):
        action_id = data.replace("reject_", "")
        
        requests.post("http://127.0.0.1:8000/api/v1/actions/approve", json={
            "action_id": action_id,
            "approved": False
        })
        
        await query.edit_message_text(
            text=query.message.text + "\n\n===========================\n❌ **İŞLEM RESTORAN SAHİBİ TARAFINDAN İPTAL EDİLDİ.**",
            parse_mode="Markdown"
        )

if __name__ == "__main__":
    print("🤖 Telegram Bot Listener Başlatılıyor... (Buton Tıklamaları Dinleniyor)")
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CallbackQueryHandler(button_callback_handler))
    app.run_polling()