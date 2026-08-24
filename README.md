# Dijital Operasyon Müdürü

Restoran operasyonlarını 4 otonom agent ile tarayan, AI sabah özeti üreten ve Telegram/panel üzerinden aksiyon onayı alan demo uygulaması.

## Hızlı Başlangıç

```bash
# 1. Sanal ortamı aktifleştirin
source venv/bin/activate

# 2. Bağımlılıkları yükleyin (ilk kurulumda)
pip install -r requirements.txt

# 3. Sunucuyu başlatın
python main.py
```

Tarayıcıda açın: **http://127.0.0.1:8000/**

## İlk Kullanım Adımları

Dashboard açıldığında karşılama ekranı sizi yönlendirir. Kısa özet:

1. **Veri Yönetimi** — Envanter, tüketim günlüğü, tedarikçi fiyatları, mutfak istasyonları ve müşteri geri bildirimlerini manuel girin veya Excel yükleyin
2. **Tüm Agentları Çalıştır** — 4 agent verilerinizi tarayıp bulgu üretir
3. **Bulgular** — 4 bulgu toplandığında AI otomatik sabah özeti oluşturur
4. **Aksiyonlar** — Önerilen sipariş/vardiya aksiyonlarını onaylayın veya reddedin

## Veri Giriş / Çıkış

| Yöntem | Açıklama |
|--------|----------|
| Manuel form | Veri Yönetimi sayfasından satır ekle/düzenle/sil |
| Stok Düşüşü | Stok Düşüşü sayfasında ürün ekle/çıkar, fire/kullanım için doğrudan stok düş |
| Manuel stok düş | Fire/kullanım için doğrudan miktar düş |
| Excel yükle | `.xlsx` dosyası içe aktar (Inventory, POS_Sales, Purchase_History sayfaları) |
| Excel indir | Mevcut veriyi Excel olarak dışa aktar |
| JSON indir | Mevcut veriyi JSON olarak dışa aktar |
| Demo veri | Tek tıkla varsayılan demo verileri yükler |

Veriler `data/operational_data.json` dosyasında saklanır.

## Kasiyer (Satış Ekranı)

Kasiyerin satış yaptığı ana ekran:

1. **Menü** — Veri Yönetimi > Ürünler'deki ürünler butonlu kart olarak görünür; kasiyer dokunarak **sepete** ekler (adet +/−). Kategori filtreleri vardır.
2. **🧪 Malzemeler** — her ürün kartının sağ üst köşesindeki buton, o ürünün hangi malzemelerden yapıldığını (reçeteyi) seçtirir; seçim ürün kaydına (`products.recipe`) yazılır. Sistem artık her ürünün malzemelerini bilir.
3. **⏱️ Ürün Servis Süresi** — aynı pencerede her ürünün hazırlama + servis/paketleme süresi (toplam otomatik hesaplanır), gerekli personel, bölüm/istasyon ve yoğunluk katsayısı düzenlenir. Değerler `service_times` bölümüne yazılır ve **Mutfak Agent personel ihtiyacı hesabında doğrudan kullanılır** (ürünü kasiyerden düzenlerken mutfağın iş yükü de güncellenir). Ürün silinirse ilişkili servis süresi kaydı da temizlenir.
4. **💳 Satışı Kaydet** — sepet tamamlanınca satış kaydedilir (`sales`) ve her ürünün reçetesindeki malzemeler stoktan **otomatik** düşülür (`inventory`); düşüm `pos_sales` tüketim günlüğüne işlenir (Stok Agent ortalama tüketimi buradan hesaplar). Reçetesiz ürün satılırsa uyarı verir, stok düşümü yapılmaz.
5. **Bugünkü Satışlar** — günün işlemleri ve toplam cirosu.
6. **Fire / Stok Düş** — satış dışı düşüm (fire/kullanım) bu panelden yapılır. Ürün ekle/çıkar kasiyer ekranında yoktur; **Stok Takip** sayfasından yapılır.

API: `POST /api/v1/cashier/checkout` (sepet — reçeteye göre otomatik düşüm), `POST /api/v1/stock/deduct` (satış dışı fire), ürün reçetesi `PUT /api/v1/data/products/{index}`, stok CRUD `GET/POST/PUT/DELETE /api/v1/data/inventory`

## Agent'lar

| Agent | Okuduğu Veri | Bulgu Koşulu |
|-------|-------------|--------------|
| Stok | inventory + pos_sales | Stok < kritik eşik |
| Finans | purchase_history + supplier_catalog | Alternatif/çevredeki satıcı daha ucuz |
| Mutfak | station_schedule + sales + customer_feedback | **Gerçek personel ihtiyacı** (aşağıda) |
| Müşteri | customer_feedback | Ortalama puan < 4.0 |

### Mutfak Agent — Ürün Bazlı Personel İhtiyacı

Eski sabit `assigned_staff < required_staff` karşılaştırması yerine **ürün servis süresi + saatlik sipariş + vardiya + verimlilik** üzerinden hesaplar:

1. **`service_times`** (Veri Yönetimi → Ürün Servis Süreleri) — her ürün için: `prep_time_min` (hazırlama) + `service_time_min` (servis/paketleme) = `total_time_min`, `required_staff` (kaç kişi), `station` (hangi istasyona düşer), `peak_factor` (yoğunluk katsayısı — yoğun saatte iş yükü 1/peak_factor ile çarpılır, < 1 sıkışmayı artırır).
2. **`hourly_orders`** (Veri Yönetimi → Saatlik Siparişler) — `date + hour + product_id + quantity`; her istasyon-gün için saat bazlı sipariş profilini verir (öğle/akşam zirveleri).
3. **`staffing_settings`** (Veri Yönetimi → Personel Ayarı) — tek satır: `efficiency` (verimlilik, varsayılan **0.85**), `target_service_min` (hedef servis süresi, varsayılan **15 dk**), `open_time`/`close_time` (günlük açılış/kapanış) + `closed_periods` (kapalı dönemler).
4. **İş yükü (dk)** = Σ(sipariş × `total_time_min` × `required_staff`); istasyonun en yoğun saatinde bu yük 1/`peak_factor` ile çarpılır.
5. **Kullanılabilir süre** = vardiya açık saati × 60 × `efficiency`; **gerekli personel** = `ceil(iş yükü ÷ kullanılabilir süre)`. Vardiya için en yoğun saatteki ihtiyaç da hesaba katılır (zirve personeli).
6. **Tahmini servis süresi** = ortalama ürün süresi × (en yoğun saat iş yükü ÷ planlı kapasite) — hedefi (`target_service_min`) aşıyorsa servis uyarısı eklenir.
7. **Veri eksikse tahmin yapılmaz** — `service_times`/`hourly_orders`/`staffing_settings` eksikse agent o istasyon-günü atlar ve **`GET /api/v1/staffing/health`** üzerinden Veri Yönetimi'nde uyarı banner'ı gösterilir.
8. **Öneri** — nötr ve kişi adı içermez: *"2026-08-08 tarihinde "Izgara İstasyonu" istasyonuna 1 destek personeli eklenebilir mi?"* (tarih + istasyon + ek personel sayısı).
9. Vardiya planı olmayan gün/istasyon **sessizce atlanır**; birden fazla eşik aşımı varsa **her biri için ayrı bulgu** üretilir.

Mock veride bazı istasyon-günler bilinçli eksik planlanır (örn. Pazar akşamı İzgara: 57 sipariş × 9,4 dk ort. × 2 kişi → 693 dk iş yükü ÷ (10 sa × 60 × %85) → gerekli 3, planlı 2); tam dolu günlerde bulgu üretilmez.

### Mutfak Personel Raporu (sol menü sayfası)

**Mutfak** sayfası, mutfak bulgularını canlı ve anlaşılır bir panelde gösterir: üstte toplam eksik personel / sıkışık gün / model güveni özeti; her istasyon-gün için **formül dökümü** (`iş yükü ÷ (açık saat × 60 × verimlilik) → gerekli personel`, adım adım sayılarla: ürün siparişleri × servis süreleri → iş yükü, saatlik yoğunluk, verimlilik), **personel çubuğu** (planlı vs gerekli), iş yükü + en yoğun saat + en yoğun ürün + servis süresi metrik kutuları, **vardiya bazlı karşılaştırma tablosu** (her vardiya için saat aralığı, açık saat, iş yükü, sipariş, planlı/gerekli/açık personel), en çok iş yükü üreten ürün dağılımı, **o gün vardiyada kimlerin çalıştığı** (Sabah/Akşam gruplu personel ve rol rozetleri) ve **önerilen aksiyon** kutusu. Mock verideki vardiya planı istasyon çizelgesiyle aynı pencereyi (son 10 gün) kapsar. Sayfa üzerinden **👨‍🍳 Agent'ı Çalıştır** butonu ile yalnızca mutfak taraması başlatılabilir; boş durumda Veri Girişi / Vardiya Planı'na yönlendirir; `service_times`/`hourly_orders`/`staffing_settings` eksikse üstte uyarı banner'ı gösterilir. Her karttaki **✏️ Düzenle** ile formül girdileri (`planned_staff`, `open_hours`) doğrudan karttan değiştirilip **💾 Kaydet ve Hesapla** ile anında yeniden hesaplanır (bulgu temizlenir → agent tekrar çalıştırılır → kart güncellenir); veriye dokunmadan da `PUT /api/v1/data/station_schedule/{index}` ile düzenlenebilir. Arka planda özet üretimi bulgu kaydını bloklamaz — `POST /api/v1/findings/submit` 6. bulguda özeti asenkron tetikler, yanıt hızlı döner. Mutfak bulgularını tek tek temizlemek için `DELETE /api/v1/findings/agent/mutfak_agent` kullanılır (diğer agent bulguları korunur).

## Ortam Değişkenleri (Opsiyonel)

```bash
export TELEGRAM_TOKEN="your-bot-token"
export TELEGRAM_CHAT_ID="your-chat-id"
export GEMINI_API_KEY="your-gemini-key"
export GOOGLE_MAPS_API_KEY="your-google-maps-key"
export OPENWEATHER_API_KEY="your-openweathermap-key"
export STAFF_ORDERS_PER_HOUR=12        # Mutfak Agent: yedek kapasite (sip./sa/personel) — product/hours verisi yoksa kullanılır
export SERVICE_TIME_TARGET_MINUTES=30  # Mutfak Agent: yedek servis hedefi (dk) — staffing_settings.target_service_min önceliklidir
```

Telegram/Gemini yapılandırılmazsa uygulama yine çalışır; sabah özeti panelde görünür, Telegram gönderimi atlanır veya varsayılan metin kullanılır.

`OPENWEATHER_API_KEY` tanımlıysa **Genel Bakış** sayfasındaki **🌤 Hava Durumu & Stok Önerileri** paneli, tarayıcı konumunuzdaki anlık hava ve 24 saatlik tahmini gösterir ve hava durumuna göre işletme özelinde **stok / satın alma önerileri** üretir. Anahtar tanımlı değilse panel, ücretsiz bir OpenWeatherMap anahtarı istediğini belirten zarif bir uyarı gösterir (varsayılan Kadıköy/İstanbul kullanımı sunar).

`GOOGLE_MAPS_API_KEY` tanımlıysa **Satıcı Araştırma** gerçek Google Maps Places API üzerinden yapılır; API hata verirse veya anahtar tanımlı değilse test edilebilir bir simülasyon kullanılır.

> **Not:** API anahtarının projesinde **Places API (New)** etkinleştirilmiş olmalıdır. Etkinleştirmek için: https://console.developers.google.com/apis/api/places.googleapis.com/overview → *Enable*.

## Satıcı Araştırması (Google Maps)

Finans Agent, her malzeme için çevredeki satıcıları (tavuk → tavukçuluk, sebze → manav vb.) Google Maps üzerinden araştırır:

1. **Satıcı Araştır** sayfasındaki **arama çubuğuna** istediği ürün/malzemeyi yazıp (Enter veya *Araştır & Kaydet*) veya listeden seçip → çevredeki satıcılar fiyat tahminiyle bulunur ve `supplier_catalog` bölümüne kaydedilir. Arama çubuğu yazarken envanterdeki malzemeleri ve menüdeki ürünleri önerir
2. İstenen malzeme envanterde yoksa serbest metin olarak aranır (örn. zeytinyağı, kırmızı mercimek); Maps araması bu adla yapılır, malzeme kaydedilirken envantere otomatik eklenir (`MAT-xxx` SKU)
3. Aday kartlarındaki ve katalog tablosundaki **☆ yıldıza** tıklayarak satıcı favorilere alınır; *Sadece Favoriler* filtresiyle listelenir. Favoriler yeniden araştırmada korunur
4. Her satıcıda **🗺 Konum** linki Google Maps'te adresini/koordinatlarını açar (koordinat yoksa adresle arama yapar)
5. Finans Agent, mevcut birim fiyatı katalogdaki satıcılarla karşılaştırır; daha ucuz satıcı varsa **Tedarikçi Fırsatı** bulgusu üretir
6. Fiyat tahmini, Google Maps fiyat döndürmediği için malzeme kategorisinin referans piyasa fiyatından türetilir (`supplier_research.py` → `BASE_UNIT_PRICES`; serbest metin için `guess_category`); gerçek fiyatlar katalogdan elle güncellenebilir

API: `POST /api/v1/suppliers/research` (`{"sku": "...", "save": true}`, `{"name": "zeytinyağı", "save": true}` veya tüm malzemeler için `{"save": true}`), `POST /api/v1/suppliers/catalog/{index}/favorite`

## Stok Takip (Excel Benzeri Tablo + Raporlar)

**Stok Takip** sayfası, tüm envanter ürünlerini Excel tarzı düzenlenebilir bir tabloda gösterir ve ay sonu ile günlük Z raporları üretir:

1. **KPI kartları**: Toplam ürün, **eldeki toplam değer** (₺), perakende satış değeri, kritik stok sayısı ve toplam miktar
2. **Düzenlenebilir tablo**: Her hücre (ad, kategori, stok+birim, gramaj, maliyet, satış fiyatı, kritik eşik, tedarikçi) doğrudan düzenlenir; satırdaki **💾** satırı, **Tümünü Kaydet** tüm değişiklikleri kaydeder; **＋ Ürün Ekle** yeni satır açar, **🗑** satırı siler
3. **Kritik stok eşiği**: `critical_threshold` değerinin altına düşen satırlar **🔴 Kritik** olarak vurgulanır (eşiğin 1.5 katının altı **🟠 Az**); "Sadece kritik stok" filtresi ve ürün/kategori araması vardır
4. **Son kullanma tarihi**: Her satırın "Son Kullanma" sütununda tarih düzenlenir ve otomatik hesaplanır:
   - **⏳ 3 gün veya daha az kalan** ürünler **turuncu** satır + "X gün kaldı" rozeti
   - **Süresi dolan** ürünler **koyu kırmızı** satır + "⚠️ X gün geçti" rozeti
   - "Sadece son kullanması yaklaşan" filtresi ve KPI kartları (Yaklaşıyor / Tarihi Geçti)
   - Bu bilgi kampanya motoruna beslenir (aşağıya bakın)
5. **Günlük Z Raporu**: Seçilen tarihte toplam hasılat, satılan adet, işlem sayısı, ürün bazlı satış detayı ve tüketilen malzemeler
6. **Ay Sonu Raporu**: Ay toplam hasılatı, tahmini kâr (hasılat − COGS), ay satın almaları, **eldeki ürün değeri**, kritik stok, en çok satan ürünler ve en çok tüketilen malzemeler

Envanter alanları: SKU, ad, kategori, mevcut stok, birim, gramaj, birim maliyet (₺), satış fiyatı (₺), tedarikçi, min. sipariş, tedarik süresi, kritik eşik, barkod, not.

API: `GET /api/v1/reports/stock`, `GET /api/v1/reports/z?date=YYYY-MM-DD`, `GET /api/v1/reports/monthly?month=YYYY-MM`, stok CRUD `GET/POST/PUT/DELETE /api/v1/data/inventory`.

## AI İşletme Müdürü (Günlük İşletme Raporu)

**İşletme Raporu** sayfası, seçilen günün **gerçek verisinden** (satış, stok, adisyon, vardiya) KPI'ları hesaplar ve yönetim raporu üretir:

1. **KPI kartları**: Satış, SMM, brüt kâr, brüt marj, net kâr (gider verisi yoksa "Veri yok")
2. **Stok**: 🔴 Kritik stoklar (eşik altı) ve tahmini stok günü (`current_stock ÷ günlük ortalama tüketim`), 3 gün içinde tükenmesi beklenenler 🟠
3. **Satış analizi**: En çok satan ürünler, en kârlı ürünler, ortalama sepet, önceki güne göre satış
4. **Maliyet artışları**: Son iki alım arasında ≥%5 artan tedarikçi fiyatları
5. **AI raporu**: AI açıkken Gemini (`gemini-3.6-flash`) hesaplanan KPI'ları emoji'li, aksiyon odaklı bir yönetim raporuna dönüştürür (sistem promptu işletme müdürü biçimini tanımlar); kapalıysa veya hata olursa kural tabanlı hazır rapor gösterilir

API: `GET /api/v1/business/report?date=YYYY-MM-DD&ai=true|false` — `kpis`, `critical_stock`, `upcoming_stock`, `top_products`, `most_profitable`, `cost_increases`, `personnel`, `ai_report`, `ai_used` alanlarını döner.

## Finans (Manuel Muhasebe ve Gider Veri Girişi)

İşletme sahibi finansal verilerini manuel girer; sistem kaydeder, ilgili dönemle ilişkilendirir ve AI İşletme Müdürü hesaplanan sonuçları sonraki analizlerde kullanır.

**Kategoriler** (Finans sayfası sekmeleri):
1. **Personel** — ad, pozisyon, net maaş, işverene toplam maliyet, SGK maliyeti, çalışma tipi, işe giriş, aktif/pasif. Pasif personel sonraki aylarda gider hesabına girmez
2. **Sabit Gider** — ad, kategori, tutar, periyot (aylık/3 aylık/6 aylık/yıllık/tek seferlik), başlangıç/bitiş tarihi; aylık tutar ilgili aylara otomatik dağıtılır
3. **Değişken Gider** — aya özel giderler (elektrik, su, reklam…)
4. **Diğer Gider** — kullanıcı kendi kategorisini seçer veya yeni kategori oluşturur (Bakım, Kargo, Komisyon…)
5. **Gelir** — POS dışı manuel gelir; POS satışıyla aynı güne denk gelirse mükerrer kayıt uyarısı gösterilir
6. **Borçlar** — tür, alacaklı/tedarikçi, tutar, vade, ödeme durumu; AI nakit akışı analizinde kullanır

**Hesaplamalar backend'de deterministik** (LLM matematiğe karışmaz, hesaplanan sonuçları yorumlar):
`Brüt Kâr = Net Satış − SMM` · `Brüt Marj = Brüt Kâr / Net Satış × 100` · `Faaliyet Giderleri = Personel + Sabit + Değişken` · `Faaliyet Kârı = Brüt Kâr − Faaliyet Giderleri` · `Net Kâr = Toplam Gelir − SMM − Toplam Gider` · `Net Marj = Net Kâr / Toplam Gelir × 100`

**Eksik veri tespiti**: ayda satış/personel/sabit/değişken/diğer gider kaydı yoksa eksik veri listelenir; eksik veriyle hesaplanan sonuç "kesin net kâr" olarak gösterilmez. AI ayrıca eksik veriyi fark eder ve ilgili form için buton önerir.

**Dashboard**: seçilen aya ait KPI kartları (satış, SMM, brüt kâr, personel, sabit, değişken, net kâr, net marj) ve önceki ayla yüzde karşılaştırması (▲/▼). AI açıkken Gemini dönem raporu üretir ("ne oldu → neden oldu → ne yapmalı").

**Veri doğrulama**: negatif tutar reddedilir, zorunlu alanlar kontrol edilir, geçersiz tarih reddedilir, anormal büyük tutarlar uyarılır, aynı kaydın mükerrer girişi engellenir. Her kayıtta `id`, `business_id`, `amount_try`, `category`, `date`, `created_at`, `updated_at` bulunur.

API: `GET /api/v1/finance/summary?month=YYYY-MM&ai=true|false` (tablo + önceki ay + AI/ kural raporu + tüm kayıtlar), `GET /api/v1/finance/categories`, `GET/POST/PUT/DELETE /api/v1/finance/{employees|fixed_expenses|variable_expenses|expenses|revenues|debts}[/{index}]`.

## Hava Durumu & Stok Önerileri (OpenWeatherMap)

**Genel Bakış** sayfasındaki 🌤 paneli, tarayıcı konumunuza göre anlık hava durumu + 24 saatlik tahmini gösterir ve hava durumuna göre **işletme özelinde stok / satın alma önerileri** üretir:

1. **Konum**: Tarayıcı konum izni istenir (izinsiz/hata durumunda Kadıköy/İstanbul varsayılanı sunulur)
2. **Hava**: Sıcaklık, hissedilen, nem, rüzgar ve önümüzdeki 24 saat (3 saatlik dilimler)
3. **Stok & satın alma önerileri** (deterministik, gerçek menü + envanter + tüketim verisinden):
   - **Sıcak** (≥26°) → soğuk içecek/salata/dondurma malzemeleri stoklanır, süt ürünleri az alınır, buz tedariki kontrol edilir
   - **Soğuk** (≤8°) → çorba/sıcak içecek/ısıtan yemek malzemeleri stoklanır
   - **Yağmur** → paket servis talebi artar; en çok satan ürünlerin malzemeleri + paketleme stoklanır
   - **Kar/Fırtına** → tedarik gecikmesi ve müşteri akışı uyarıları, güvenlik stoğu artışı
   - **Kritik stoklar** → hava koşulundan bağımsız olarak eşik altındaki kalemler için hemen sipariş listesi
   - Önerilen sipariş miktarı `min_reorder_qty` ve 7 günlük tahmini ihtiyaca göre hesaplanır

API: `GET /api/v1/weather?lat=…&lon=…` — `current`, `forecast`, `recommendations` alanlarını döner. `OPENWEATHER_API_KEY` tanımlı değilse zarif bir uyarı döner.

## Takvim — Tatiller, Notlar & Rezervasyonlar (Google Calendar)

**Genel Bakış** sayfasındaki 📅 paneli (hava durumunun hemen altında) şunları gösterir:

1. **Google Türkiye tatil takvimi** (kamuya açık ICS beslemesi): yıl boyunca tüm **resmi tatiller** (Yılbaşı, 23 Nisan, 19 Mayıs, Zafer, Cumhuriyet, Emek...) ve **dini bayramlar** (Ramazan Bayramı, Kurban Bayramı + arifeler) aylık aylık renkli rozetlerle görünür (🕌 Bayram, 🌙 Arife, 🏛 Resmi). 🗓 Gezinme (◀ ▶) ve "Bugün" butonu vardır
2. **Not düşme**: Bir güne tıklayın → "Notlar" bölümünden o güne takvim notu eklenir (başlık + detay + etiket: genel/satış/tedarik/personel/reklam); 🗑 ile silinir
3. **Rezervasyon**: Aynı gün detayından **🪑 Rezervasyon** eklenir (müşteri, saat, kişi sayısı, telefon, durum: bekliyor/onaylandı/iptal); 🗑 ile silinir
4. Notlar ve rezervasyonlar `data/operational_data.json` içinde `calendar_notes` ve `reservations` bölümlerinde saklanır; tatil takvimi `data/tr_holidays_cache.json` önbelleğinde 14 gün tutulur

API: `GET /api/v1/calendar?month=YYYY-MM` (`holidays`, `notes`, `reservations`), `POST /api/v1/calendar/note`, `DELETE /api/v1/calendar/note/{index}`, `POST /api/v1/calendar/reservation`, `DELETE /api/v1/calendar/reservation/{index}`, `POST /api/v1/calendar/refresh` (takvimi zorla yeniler).

```bash
export OPENWEATHER_API_KEY="your-openweathermap-key"   # hava durumu için
```

## Vardiya Planı (Mutfak Personeli)

Mutfak çalışanlarının tercihlerine göre dengeli vardiya çizelgesi üretir, günlük düzenlenebilir:
1. **Personel Vardiya Tercihleri** paneli: **Günlük** satırında her gün bir buton **nötr → ☀ Sabah → ☾ Akşam → ⛔ İzin** arasında döner (renkle gösterilir); **İstek** kutusuna serbest metin yazılır (örn. "Çarşamba sabah çalışmak istiyorum"). Karttaki **✏️** ile isim/görev düzenlenir, **🗑** ile silinir, **＋ Personel Ekle** ile yeni personel eklenir
2. **💾 Tercihleri Kaydet** → tercihler `staff` bölümüne yazılır
3. **⚡ Planı Oluştur** → **Sabah (12:00-20:00)** ve **Akşam (16:00-24:00)** vardiyaları önce günlük isteklere saygı göstererek, kalan herkes dengeli (yarı yarıya) şekilde dağıtılır; dengeleme takası günlük istekleri ihlal etmez. İstekler ve günlük tercihler özet kartlarında da görünür
4. **🗓 Günlük Vardiya Düzenle**: gün seçilir, her personel için **☀ Sabah / ☾ Akşam / ⛔ İzin** butonuyla o günkü durum anında güncellenir (kapsama uyarıları yeniden hesaplanır). Haftalık matriste hücreye tıklamak da aynı işi yapar
5. Vardiya başına minimum personel karşılanmıyorsa uyarı üretir

API: `POST /api/v1/shifts/generate`, `POST /api/v1/shifts/staff/preferences`, `POST /api/v1/shifts/staff/add|update|remove`, `POST /api/v1/shifts/plan/edit` (`{"date", "staff_id", "shift": "morning|evening|null"}`), `GET /api/v1/shifts/plan`, `GET /api/v1/shifts/staff`

## Kampanya Motoru (Veriye Dayalı Öneriler)

**Kampanyalar** sayfası, motorun ürettiği önerileri kartlar halinde gösterir. Her kart bünyesinde **önerilen uygulama tarih aralığını** (`start_date → end_date`, süre kampanya tipine göre) ve bir **▶ Başlat** / **⏹ Durdur** butonu taşır:

1. **Kampanya Üret** — motor; satış, stok, marj, takvim, hava ve reklam ekranı verisini analiz edip engel gözeten (kritik stok, düşük marj, yetersiz personel) kâr odaklı öneriler sıralar. Her öneri `start_date`/`end_date` ile doğar.
2. **▶ Başlat** — önerilen aralıkla (isteğe bağlı `start_date`/`end_date` override edilebilir) kampanya `data/active_campaigns.json`'a yazılır; **Reklamlar** banner'ı altında "yürürlükte" olarak görünür. ⏹ Durdur ile kaldırılır.
3. **Kasiyer görünürlüğü** — yürürlükteki kampanya, ilgili ürün kartlarında **rozet** (örn. `Stok Eritme %15 indirim`) olarak belirir; indirimli ürünlerde eski fiyat üstü çizili, **kampanya fiyatı** yeşil vurgulanır. Sepete eklenen ürünün fiyatı ve kasa toplamı kampanya fiyatını yansıtır (`checkout` satırı bazında `unit_price_try` kabul eder).
4. **Tarih durumu** — `active` (yürürlükte), `scheduled` (gelecekte), `ended` (süresi doldu) olarak hesaplanır; süresi dolanlar "süresi doldu" etiketiyle listede kalır.
5. **Son kullanma etkisi** — motor, son kullanmasına **3 gün veya daha az** kalan malzemeleri (veya süresi dolanları) **öncelikli eritme adayı** yapar: Stok Eritme kampanyası adı/≤gerekçesi tarihi belirtir ve skoruna `EXPIRY_URGENT_BONUS` eklenir. **Süresi dolmuş malzeme** bir ürünün darboğazıysa o ürüne kampanya **açılmaz** (`tarihi-geçti` engeli) — bayat ürün satışa itilmez. Analiz kapsamı `son_kullanma` kaynağını işler ve `expiring_materials` listesini döner.

API: `GET /api/v1/campaigns/recommend` (öneriler + `start_date`/`end_date`), `GET /api/v1/campaigns/history`, `GET /api/v1/campaigns/active` (durum hesaplı), `POST /api/v1/campaigns/{id}/start` (`{"start_date"?, "end_date"?}`), `POST /api/v1/campaigns/{id}/stop`.

## Reklam Ekranı (TV Yayını + AI Metin)

**Reklam Ekranı** sayfası, salon/TV ekranında dönen 16:9 yayını ve yayındaki reklam listesini gösterir:

1. **Yalnızca seçili kampanyalar yayınlanır** — playlist, `data/active_campaigns.json` içinde **yürürlükte (active)** olan kampanyalardan kurulur; başlatılmamış öneriler ekranda asla görünmez. Kampanyalar sayfasında bir kampanyayı **▶ Başlat**'ın → anında reklam olarak ekrana, **⏹ Durdur**'un → derhal ekrandan kalkar.
2. **Gösterim/Dönüş ölçümü** — her reklamın gösterim ve geri dönüş (kupon) sayısı `data/screen.json`'da saklanır; motor, geçmişte dönüş alan kampanya türüne güven artışı verir (`_ads_boost`).
3. **✨ AI ile Metni Parlat** — butonu, yayındaki her reklamın `headline/sub/cta/context_note` alanlarını Gemini'ye gönderir. Model; **müşteri beklenti sinyallerini** (son 7 gün ortalama puan, yorum/şikâyetler, en çok satan ürünler, hava/takvim bağlamı) okuyup aynı ürün/indirim/geçerlilik bilgilerini koruyarak ikna edici, kısa Türkçe metin üretir. Üretim:
   - `POST /api/v1/ads/ai-polish` — parlatılmamışları yazar; `?force=true` hepsini yeniden yazar.
   - Başarısız/sınırsız anahtar durumunda mevcut metinler korunur (reklam asla bozulmaz); `ai_polished` bayrağı kart/slaytta **✨ AI** rozeti olarak görünür.
   - AI metni `campaign_id`'ye bağlı kalır; **Reklamları Yenile** sonrası da kaybolmaz.
4. Yayın tasarımı: tür bazlı gradyan temaları, büyük indirim çağrısı (−%X), kalan gün sayacı, 5 sn'lik ilerleme çubuğu + canlı nokta.

API: `GET /api/v1/ads/screen`, `POST /api/v1/ads/refresh`, `POST /api/v1/ads/ai-polish` (`?force=true`), `POST /api/v1/ads/on-air`, `POST /api/v1/ads/{id}/impression` / `{id}/redeem`.

## API

- `GET /api/v1/stats` — Dashboard KPI'ları
- `GET/POST/PUT/DELETE /api/v1/data/{section}` — Veri CRUD
- `POST /api/v1/data/import/excel` — Excel içe aktarma
- `GET /api/v1/data/export/excel` — Excel dışa aktarma
- `POST /api/v1/agents/run` — Tüm agent'ları çalıştır

## Hızlı Test Senaryoları

Sol menüdeki **Test Senaryoları** sayfası, tek tıkla bulgu üreten veri setlerini kurar ve ilgili agent'ları çalıştırır. Her senaryo ilgili veri bölümünü test verisiyle değiştirir, mevcut bulguları temizler.

- `GET /api/v1/test/scenarios` — Senaryo listesi
- `POST /api/v1/test/scenario/{id}` — Senaryoyu uygula + agent'ları çalıştır

Senaryolar: `kritik_stok`, `tedarikci_firsati`, `mutfak_darbogazi`, `musteri_memnuniyet`, `tam_senaryo` (4 bulgu + sabah özeti).
