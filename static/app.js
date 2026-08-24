const API = '';
const PAGE_TITLES = {
  overview: ['Genel Bakış', 'Restoran operasyonlarınızın anlık durumu'],
  agents: ['Agentlar', '4 otonom agent ile operasyon taraması'],
  test: ['Test Senaryoları', 'Tek tıkla bulgu üreten test verileri'],
  cashier: ['Kasiyer', 'Menüden satış, sepetle ödeme, satışta manuel stok düş'],
  stock: ['Stok Takip', 'Excel tarzı stok tablosu, kritik eşik ve raporlar'],
  bm: ['İşletme Raporu', 'AI İşletme Müdürü günlük KPI ve yönetim raporu'],
  finance: ['Finans', 'Manuel muhasebe: personel, giderler, gelirler ve borçlar'],
  suppliers: ['Satıcı Araştır', 'Google Maps üzerinden çevredeki satıcıları bul'],
  shifts: ['Vardiya Planı', 'Mutfak çalışanları için dengeli vardiya çizelgesi'],
  findings: ['Bulgular', 'Agentlardan gelen kritik operasyon bulguları'],
  mutfak: ['Mutfak Personel Raporu', 'Sipariş yoğunluğu × kapasite hesabıyla gerçek personel ihtiyacı'],
  actions: ['Aksiyonlar', 'Onay bekleyen ve tamamlanan aksiyonlar'],
  digests: ['Sabah Özetleri', 'AI tarafından oluşturulan operasyon özetleri'],
  campaigns: ['Kampanyalar', 'Veriye dayalı, kâr odaklı kampanya önerileri'],
  ads: ['Reklam Ekranı', 'Kampanyalar yayında — hava ve takvimle beslenir'],
  data: ['Veri Yönetimi', 'Envanter, satış, tedarikçi ve müşteri verilerini yönetin'],
};

const CATEGORY_LABELS = {
  INVENTORY_CRITICAL: { label: 'Kritik Stok', color: '#f59e0b' },
  SUPPLIER_OPTIMIZATION: { label: 'Tedarikçi Optimizasyonu', color: '#14b8a6' },
  KITCHEN_BOTTLENECK: { label: 'Mutfak Darboğazı', color: '#f43f5e' },
  SATISFACTION_DROP: { label: 'Memnuniyet Düşüşü', color: '#8b5cf6' },
};

const AGENT_META_NAMES = {
  stok_agent: 'Stok',
  finans_agent: 'Finans',
  mutfak_agent: 'Mutfak',
  musteri_agent: 'Müşteri',
};

const DATA_SECTION_LABELS = {
  inventory: 'Envanter',
  pos_sales: 'Tüketim Günlüğü',
  purchase_history: 'Satın Alma Geçmişi',
  kitchen_stations: 'Mutfak İstasyonları',
  customer_feedback: 'Müşteri Geri Bildirimi',
  products: 'Ürünler',
  sales: 'Satışlar',
  supplier_catalog: 'Satıcı Kataloğu',
  staff: 'Personel',
  shift_plan: 'Vardiya Planı',
  station_schedule: 'İstasyon Günlük Vardiyası',
  service_times: 'Ürün Servis Süreleri',
  hourly_orders: 'Saatlik Siparişler',
  staffing_settings: 'Personel Planlama Ayarı',
};

const DATA_SECTION_HINTS = {
  inventory: 'Stok seviyeleri — Stok Agent bu veriyi okur. current_stock < critical_threshold ise bulgu üretilir. Satış yapıldıkça otomatik düşer.',
  pos_sales: 'Günlük tüketim günlüğü — manuel düşümler buraya otomatik işlenir. Stok Agent ortalama tüketimi buradan hesaplar.',
  purchase_history: 'Tedarikçi fiyatları — Finans Agent alternatif tedarikçi karşılaştırması yapar.',
  kitchen_stations: 'İstasyon personeli — assigned_staff < required_staff ise Mutfak Agent bulgu üretir.',
  customer_feedback: 'Müşteri puanları — Ortalama rating < 4.0 ise Müşteri Agent bulgu üretir.',
  products: 'Menü ürünleri ve satış fiyatları — Kasiyer sayfasındaki menüyü oluşturur. Reçete (hangi malzemelerden yapıldığı) Kasiyer sayfasında ürünün 🧪 butonundan düzenlenir; satışta bu malzemeler stoktan otomatik düşülür.',
  sales: 'Manuel satış kayıtları — Veri Yönetimi > Satışlar sekmesinden elle girilir.',
  supplier_catalog: 'Çevredeki satıcılar — Google Maps araştırması veya manuel kayıt. Finans Agent bu fiyatları mevcut fiyatla karşılaştırır.',
  staff: 'Mutfak personeli — İzin Günleri alanına 0-6 arası gün numaralarını virgülle yazın (0=Pazartesi, 6=Pazar). Vardiya Planı sayfası bu tercihlere göre çizelge üretir.',
  shift_plan: 'Oluşturulan vardiya çizelgesi — Vardiya Planı sayfasından üretilir; burada elle de düzeltebilirsiniz.',
  station_schedule: 'İstasyon × gün çizelgesi — her istasyonun o gün kaç saat açık olduğu ve planlanan personel sayısı. Mutfak Agent gerçek personel ihtiyacını (sipariş sayısı ÷ kapasite) bu veriyle hesaplar; eksik vardiya kaydı olmayan hariç bulgu üretir.',
  service_times: 'Ürün bazlı operasyon verisi — Mutfak Agent personel ihtiyacını bu sürelerden hesaplar. Toplam Süre = Hazırlama + Servis/Paketleme (boşsa otomatik toplanır). Gerekli Personel: ürünü aynı anda kaç kişinin hazırladığı. Yoğunluk Katsayısı < 1 ise yoğun saatlerde iş yükü 1/katsayı artar.',
  hourly_orders: 'Saatlik ürün sipariş adetleri — Mutfak Agent her saat için ayrı iş yükü hesaplar ve yoğun saatlerdeki personel açığını buradan yakalar. Boşsa saatlik yoğunluk analizi yapılamaz.',
  staffing_settings: 'Tek satırlık personel planlama ayarı: verimlilik katsayısı (mola/temizlik/hazırlık kayıpları, örn. 0.85), hedef maks. servis süresi (dk) ve açılış/kapanış saatleri (kapalı aralıklar buradan düşülür).',
};

const DATA_TEMPLATES = {
  inventory: { sku: '', name: '', category: '', current_stock: 0, unit: 'kg', grams_per_unit: 1000, unit_cost_try: 0, sale_price_try: 0, supplier: '', min_reorder_qty: 25, lead_time_days: 1, critical_threshold: 5, barcode: '', notes: '' },
  pos_sales: { date: todayLocal(), sku: '', consumed_qty: 0 },
  purchase_history: { date: todayLocal(), sku: '', supplier: '', unit_price_try: 0 },
  kitchen_stations: { station_id: '', name: '', peak_hours: '19:00 - 21:00', assigned_staff: 2, required_staff: 3 },
  customer_feedback: { date: todayLocal(), channel: 'Yemeksepeti', rating: 3.5, complaint: '', avg_delivery_time_min: 45 },
  products: { product_id: '', name: '', category: '', price_try: 0, recipe: '[{"sku": "", "qty": 0, "unit": "kg"}]' },
  sales: { sale_id: '', date: todayLocal(), product_id: '', product_name: '', quantity: 1, unit_price_try: 0, total_try: 0 },
  supplier_catalog: { supplier_id: '', name: '', sku: '', category: '', address: '', phone: '', rating: 4.5, lat: null, lng: null, unit_price_try: 0, unit: 'kg', distance_km: 1, source: 'manuel', favorite: 'hayır', research_date: todayLocal() },
  staff: { staff_id: '', name: '', role: 'Aşçı', preferred_off_days: '', day_preferences: '{}', requests: '' },
  shift_plan: { week_start: '', date: '', weekday: 0, day_name: '', shift: 'morning', shift_label: '', hours: '12:00 - 20:00', icon: '☀', staff_id: '', name: '', role: '', min_per_shift: 2 },
  station_schedule: { station_id: '', station_name: '', date: todayLocal(), day_name: '', open_hours: 8, planned_staff: 2, staff_capacity: 12 },
  service_times: { product_id: '', product_name: '', category: '', prep_time_min: 5, service_time_min: 2, total_time_min: 7, required_staff: 1, station: '', peak_factor: 1 },
  hourly_orders: { date: todayLocal(), hour: 12, product_id: '', product_name: '', quantity: 0 },
  staffing_settings: { id: 'set-plan-1', efficiency: 0.85, target_service_min: 15, open_time: '10:00', close_time: '22:00', closed_periods: '' },
};

const FIELD_LABELS = {
  sku: 'SKU', name: 'Ad', category: 'Kategori', current_stock: 'Mevcut Stok', unit: 'Birim',
  unit_cost_try: 'Birim Maliyet (₺)', supplier: 'Tedarikçi', min_reorder_qty: 'Min. Sipariş',
  lead_time_days: 'Tedarik (gün)', critical_threshold: 'Kritik Eşik', date: 'Tarih',
  grams_per_unit: 'Gramaj (g)', sale_price_try: 'Satış Fiyatı (₺)', barcode: 'Barkod', notes: 'Not',
  consumed_qty: 'Tüketim', unit_price_try: 'Birim Fiyat (₺)', station_id: 'İstasyon ID',
  peak_hours: 'Yoğun Saatler', assigned_staff: 'Atanan Personel', required_staff: 'Gerekli Personel',
  channel: 'Kanal', rating: 'Puan', complaint: 'Şikayet', avg_delivery_time_min: 'Teslimat (dk)',
  product_id: 'Ürün ID', price_try: 'Satış Fiyatı (₺)', recipe: 'Reçete', sale_id: 'Satış ID',
  product_name: 'Ürün Adı', quantity: 'Adet', total_try: 'Toplam (₺)', supplier_id: 'Satıcı ID',
  address: 'Adres', phone: 'Telefon', distance_km: 'Mesafe (km)', source: 'Kaynak', research_date: 'Araştırma Tarihi',
  staff_id: 'Personel ID', role: 'Görev', preferred_off_days: 'İzin Günleri', day_preferences: 'Günlük Vardiya İstekleri (JSON)', requests: 'İstek / Not', week_start: 'Hafta Başlangıcı',
  weekday: 'Hafta Günü', day_name: 'Gün', shift: 'Vardiya', shift_label: 'Vardiya Adı', hours: 'Saatler',
  icon: 'İkon', min_per_shift: 'Vardiya Başına Personel',
  station_name: 'İstasyon Adı', open_hours: 'Açık Olduğu Saat (günde)', planned_staff: 'Planlanan Personel', staff_capacity: 'Personel Kapasitesi (sip./saat)',
  prep_time_min: 'Hazırlama (dk)', service_time_min: 'Servis/Paketleme (dk)', total_time_min: 'Toplam Süre (dk)', peak_factor: 'Yoğunluk Katsayısı',
  hour: 'Saat', quantity: 'Adet', efficiency: 'Verimlilik Katsayısı', target_service_min: 'Hedef Maks. Servis (dk)', open_time: 'Açılış', close_time: 'Kapanış', closed_periods: 'Kapalı Aralıklar',
};

let state = { stats: null, findings: [], actions: [], digests: [], data: {}, currentDataSection: 'inventory', fieldSchemas: {}, scenarios: [], inventory: [], products: [], supplierResults: [], supplierCatalog: [], shiftPlan: null, shiftStaff: [], shiftEditDay: 0, shiftStaffEditIndex: null };
let dataEditIndex = null;

function escapeHtml(v) {
  return String(v ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
  }[c]));
}

function todayLocal(d = new Date()) {
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
}
let pollInterval = null;

/* ================= Kampanyalar (veriye dayalı) ================= */
let campaignData = null;
let activeCampaigns = [];

async function loadActiveCampaigns() {
  try {
    activeCampaigns = (await api('/api/v1/campaigns/active')).campaigns || [];
  } catch (e) { activeCampaigns = []; }
  return activeCampaigns;
}

function initCampaigns() {
  document.getElementById('btn-generate-campaigns')?.addEventListener('click', async () => {
    const btn = document.getElementById('btn-generate-campaigns');
    btn.disabled = true;
    btn.textContent = 'Üretiliyor…';
    try {
      campaignData = await api('/api/v1/campaigns/recommend');
      await loadActiveCampaigns();
      renderCampaigns();
    } catch (e) {
      renderCampaignError(e);
    } finally {
      btn.disabled = false;
      btn.textContent = 'Kampanya Üret';
    }
  });
}

async function toggleCampaign(id) {
  const isActive = activeCampaigns.some(c => c.id === id);
  const path = `/api/v1/campaigns/${encodeURIComponent(id)}/${isActive ? 'stop' : 'start'}`;
  try {
    const r = await api(path, { method: 'POST' });
    activeCampaigns = r.campaigns || [];
    renderCampaigns();
    refreshAdsFromServer();
    const c = campaignData?.campaigns?.find(x => x.id === id);
    showToast(isActive
      ? `"${c?.name || 'Kampanya'}" durduruldu — kasiyerde artık görünmez`
      : `"${c?.name || 'Kampanya'}" başlatıldı — kasiyer ürünlerinde görünür`, 'success');
  } catch (e) {
    showToast(e.message || e, 'error');
  }
}

function renderCampaignError(err) {
  const el = document.getElementById('campaigns-list');
  el.innerHTML = `<div class="panel" style="grid-column:1/-1"><p style="color:var(--rose)">Kampanya üretilemedi: ${escapeHtml(err.message || err)}</p></div>`;
}

function renderCoverage(analysis) {
  const cov = analysis?.coverage || {};  const used = cov.kullanilan || {};
  const missing = cov.eksik || {};
  const info = [
    ...Object.keys(used).map(k => ({ k, v: used[k], ok: true })),
    ...Object.keys(missing).map(k => ({ k, v: missing[k], ok: false })),
  ];
  const chips = info.map(i => `<span class="cov-chip ${i.ok ? 'ok' : 'exp'}" title="${escapeHtml(i.v)}">${escapeHtml(i.k)}${i.ok ? '' : ' ⚠'}</span>`).join('');
  const blocked = (analysis?.blocked_reasons || []).map(b => `<li>${escapeHtml(b)}</li>`).join('');
  const overstock = (analysis?.overstocked_materials || []).map(s => escapeHtml(s.name)).join(', ');
  const critical = (analysis?.critical_materials || []).map(s => escapeHtml(s.name)).join(', ');
  const w = analysis?.context?.weather;
  const cal = analysis?.context?.calendar || {};
  const kh = analysis?.context?.kitchen || {};
  const clim = w ? `<span class="cov-chip ctx" title="OpenWeather'den gerçek zamanlı">${clsIcon(w.class)} ${Math.round(w.temp_c)}°C ${escapeHtml(w.condition || '')}</span>` : '';
  const calBits = [];
  if (cal.today_is_holiday) calBits.push('🏛 Bugün resmi tatil');
  if (cal.weekend) calBits.push('📅 Hafta sonu');
  if (cal.payday_near) calBits.push('💰 Maaş dönemi');
  if ((cal.holidays_this_month || []).length) calBits.push(`📆 ${escapeHtml(cal.holidays_this_month.slice(0, 2).join(', '))}`);
  if ((cal.reservations_month || []).length) calBits.push(`📋 ${cal.reservations_month.length} rezervasyon`);
  const calStrip = calBits.map(b => `<span class="cov-chip ctx">${b}</span>`).join('');
  const staff = kh.understaffed ? `<span class="cov-chip warn">👥 Personel yetersiz</span>` : '';
  document.getElementById('campaign-coverage').innerHTML = `
    <div class="campaign-coverage-box">
      <div class="cov-title">Analiz kapsamı & engeller</div>
      ${(clim || calStrip || staff) ? `<div class="cov-context">${clim}${calStrip}${staff}</div>` : ''}
      <div class="cov-chips">${chips || '<span class="cov-chip exp">analiz boş</span>'}</div>
      ${overstock ? `<div class="cov-line">İtici stok: <b>${overstock}</b></div>` : ''}
      ${critical ? `<div class="cov-line warn">Kritik stok: <b>${critical}</b> — bu ürünlere kampanya AÇILMAZ</div>` : ''}
      ${blocked ? `<ul class="cov-blocked">${blocked}</ul>` : ''}
    </div>`;
}

function renderActiveCampaigns() {
  const el = document.getElementById('active-campaigns');
  if (!el) return;
  if (!activeCampaigns.length) { el.innerHTML = ''; el.style.display = 'none'; return; }
  el.style.display = '';
  el.innerHTML = activeCampaigns.map(c => {
    const st = c.status === 'active' ? '▶ yürürlükte' : (c.status === 'scheduled' ? '⏳ programlı' : '⌛ süresi doldu');
    return `
      <div class="active-banner">
        <span class="active-dot"></span>
        <span class="active-title">${escapeHtml(c.type)}</span>
        <b>${escapeHtml(c.name)}</b>
        <span class="active-range">📅 ${escapeHtml(c.start_date)} → ${escapeHtml(c.end_date)} · ${st}</span>
        ${c.status === 'ended'
          ? ''
          : `<button class="btn btn-sm btn-danger" onclick="toggleCampaign('${c.id}')">⏹ Durdur</button>`}
      </div>`;
  }).join('');
}

function renderCampaigns() {
  if (!campaignData) return;
  renderActiveCampaigns();
  renderCoverage(campaignData.analysis);
  const list = document.getElementById('campaigns-list');
  document.getElementById('campaigns-hint').textContent =
    `${campaignData.campaigns.length} öneri · ${campaignData.today}`;
  if (!campaignData.campaigns.length) {
    list.innerHTML = `<div class="empty-state" style="grid-column:1/-1">
      <span class="empty-icon">🔬</span>
      <p>Veri şu an güvenli kampanya üretmeye yetmiyor</p>
      <span class="empty-hint">Kritik stok, yetersiz marj veya düşük personel nedeniyle motor bilinçli olarak öneri üretmedi. Harekete geçmek için yukarıdaki engellere bakın.</span>
    </div>`;
    return;
  }
  list.innerHTML = campaignData.campaigns.map(c => {
    const active = activeCampaigns.some(a => a.id === c.id);
    const st = c.start_date, en = c.end_date;
    return `
    <article class="campaign-card">
      <div class="campaign-head">
        <span class="campaign-badge">${escapeHtml(c.type)}</span>
        ${active ? '<span class="campaign-badge is-active">▶ Yürürlükte</span>' : ''}
        <span class="campaign-score">puan ${c.score}</span>
      </div>
      <h3>${escapeHtml(c.name)}</h3>
      <div class="campaign-reason">
        ${(c.reason || []).map(r => `<div class="crow">${escapeHtml(r)}</div>`).join('')}
      </div>
      <div class="campaign-targets">
        ${(c.target_products || []).map(t => `
          <span class="target-pill" title="marj %${t.margin_pct}">${escapeHtml(t.name)} · ${escapeHtml(t.action)}</span>
        `).join('')}
      </div>
      <div class="campaign-metrics">
        <div><span>Satış</span><b>${c.expected.sales_pct ?? 0}%</b></div>
        <div><span>Ciro</span><b>${c.expected.revenue_pct ?? 0}%</b></div>
        <div><span>Kâr</span><b>${c.expected.profit_pct ?? 0}%</b></div>
        ${c.expected.stock_reduction_pct != null
          ? `<div><span>${escapeHtml(c.expected.stock_reduction_item || 'Stok')} ↓</span><b>${c.expected.stock_reduction_pct}%</b></div>`
          : `<div><span>Başarı</span><b>${c.success}%</b></div>`}
      </div>
      <div class="campaign-foot">
        <span>Başarı ${c.success}%</span><span>${c.duration_days} gün</span><span>${escapeHtml(c.audience)}</span>
      </div>
      <div class="campaign-date-row">
        <span title="Bu kampanya için önerilen uygulama aralığı">📅 ${escapeHtml(st)} → ${escapeHtml(en)}</span>
        <button class="btn btn-sm ${active ? 'btn-danger' : 'btn-primary'}"
                onclick="toggleCampaign('${c.id}')">${active ? '⏹ Durdur' : '▶ Başlat'}</button>
      </div>
      <div class="campaign-notes">
        ${(c.risks || []).length ? `<div class="cnote risk"><b>Riskler:</b> ${escapeHtml(c.risks.join(' · '))}</div>` : ''}
        ${c.alternative ? `<div class="cnote alt"><b>Alternatif:</b> ${escapeHtml(c.alternative)}</div>` : ''}
      </div>
    </article>`;
  }).join('');
}

function clsIcon(cls) {
  return { hot: '☀️', cold: '❄️', rain: '🌧️', storm: '⛈️', snow: '🌨️', fog: '🌫️', normal: '🌤️' }[cls] || '🌤️';
}

/* ================= Reklam Ekranı (TV yayını) ================= */
let adsData = null;
let adsPageLoaded = false;
let adIndex = 0;
let adTimer = null;

const TV_THEMES = {
  'Stok Eritme': 'stok', 'Ürün İndirimi': 'urun', 'Menü Kampanyası': 'menu',
  'İçecek Hediyesi': 'icecek', 'Tatlı Hediyesi': 'tatli', 'Happy Hour': 'happy',
  'Aile Menüsü': 'aile', '2 Al 1 Öde': 'ikial', 'Çapraz Satış': 'menu',
  'Sadakat Kampanyası': 'sadakat',
};

function initAds() {
  document.getElementById('btn-ai-ads')?.addEventListener('click', async () => {
    const btn = document.getElementById('btn-ai-ads');
    btn.disabled = true;
    const orig = btn.textContent;
    btn.textContent = '✨ Yazılıyor…';
    try {
      const r = await api('/api/v1/ads/ai-polish', { method: 'POST' });
      adsData = { ...(adsData || {}), ads: r.ads || [], stats: r.stats || (adsData?.stats || {}) };
      renderAds();
      showToast(r.detail || `AI ${r.polished ?? 0} reklamı yeniden yazdı`, r.status === 'success' ? 'success' : 'info');
    } catch (e) {
      showToast('AI metin üretilemedi: ' + (e.message || e), 'error');
    } finally {
      btn.disabled = false;
      btn.textContent = orig;
    }
  });
  document.getElementById('btn-refresh-ads')?.addEventListener('click', async () => {
    const btn = document.getElementById('btn-refresh-ads');
    btn.disabled = true;
    btn.textContent = 'Yenileniyor…';
    try {
      adsData = await api('/api/v1/ads/refresh', { method: 'POST' });
      renderAds();
    } catch (e) {
      document.getElementById('ads-list').innerHTML = `<div class="empty-state" style="grid-column:1/-1"><p>Reklam listesi güncellenemedi: ${escapeHtml(e.message || e)}</p></div>`;
    } finally {
      btn.disabled = false;
      btn.textContent = 'Reklamları Yenile';
    }
  });
}

async function loadAdsPage() {
  if (!adsPageLoaded) {
    adsPageLoaded = true;
    try { adsData = await api('/api/v1/ads/screen'); } catch (e) { /* yok */ }
  }
  renderAds();
}

async function refreshAdsFromServer() {
  try { adsData = await api('/api/v1/ads/screen'); renderAds(); } catch (e) { /* sessiz */ }
}

function renderAds() {
  const adEl = document.getElementById('ads-list');
  const sumEl = document.getElementById('ads-summary');
  const tvEl = document.getElementById('tv-screen');
  const dotsEl = document.getElementById('tv-dots');
  const ads = adsData?.ads || [];
  const stats = adsData?.stats || {};

  if (adTimer) { clearInterval(adTimer); adTimer = null; }

  sumEl.innerHTML = `
    <div class="ads-stat"><span>Yayında</span><b>${stats.on_air ?? 0}/${ads.length}</b></div>
    <div class="ads-stat"><span>✨ AI metin</span><b>${stats.ai_polished ?? 0}</b></div>
    <div class="ads-stat"><span>Gösterim</span><b>${stats.impressions ?? 0}</b></div>
    <div class="ads-stat"><span>Geri Dönüş</span><b>${stats.redeems ?? 0}</b></div>
    ${(adsData?.weather) ? `<div class="ads-stat wide"><span>Besleyen veri</span><b>☀️ ${clsIcon(adsData.weather.class)} ${Math.round(adsData.weather.temp_c)}°C ${escapeHtml((adsData.weather.condition || '').slice(0, 24))}</b></div>` : ''}
  `;

  if (!ads.length) {
    tvEl.innerHTML = `<div class="tv-empty"><span>📺</span><p>Yayında reklam yok</p>
      <span class="tv-hint">Ekran yalnızca seçili (başlatılmış) kampanyaları yayınlar. 'Kampanyalar → Kampanya Üret'ten öneri alıp bir kampanyayı ▶ Başlat'ın — burada otomatik yayına girer.</span></div>`;
    dotsEl.innerHTML = '';
    adEl.innerHTML = `<div class="empty-state" style="grid-column:1/-1"><span class="empty-icon">📺</span><p>Yayında kampanya yok</p>
      <span class="empty-hint">Motor, güvenli kampanya üretmese de bu sayfa boş kalır. Başlatılmış kampanyalar otomatik olarak bu ekranda görünür.</span></div>`;
    return;
  }

  const airs = ads.filter(a => a.on_air);
  const pool = airs.length ? airs : ads;

  const copyOf = (a) => {
    const cp = a.copy || {};
    if (!cp.ai_polished) return null;
    return {
      headline: cp.headline || a.headline,
      sub: cp.sub || a.sub,
      cta: cp.cta || a.cta,
      context_note: cp.context_note || a.context_note,
    };
  };

  const daysFor = (valid_until) => {
    if (!valid_until) return null;
    const end = new Date(String(valid_until).slice(0, 10) + 'T00:00:00');
    return Math.max(0, Math.ceil((end - new Date(todayLocal() + 'T00:00:00')) / 86400000));
  };

  const renderSlide = (i) => {
    const a = pool[((i % pool.length) + pool.length) % pool.length];
    const theme = TV_THEMES[a.type] || 'cikma';
    const disc = a.discount_pct != null ? a.discount_pct : null;
    const left = daysFor(a.valid_until);
    const cp = copyOf(a);
    const aiChip = cp ? `<span class="ai-chip" title="AI, müşteri beklentilerine göre yeniden yazdı">✨ AI</span>` : '';
    tvEl.innerHTML = `
      <div class="tv-slide-inner tv-theme-${theme}">
        <div class="tv-bigicon">${escapeHtml(a.icon)}</div>
        <div class="tv-main">
          <div class="tv-kicker">${aiChip}<span class="tv-live"></span>${escapeHtml(a.type)} · YAYINDA</div>
          <div class="tv-headline">${escapeHtml(cp ? cp.headline : a.headline)}</div>
          <div class="tv-sub">${escapeHtml(cp ? cp.sub : a.sub)}</div>
          <div class="tv-cta">${escapeHtml(cp ? cp.cta : a.cta)}</div>
          ${cp ? `<div class="tv-note">${escapeHtml(cp.context_note)}</div>` : (a.context_note ? `<div class="tv-note">${escapeHtml(a.context_note)}</div>` : '')}
        </div>
        <div class="tv-aside">
          <div class="tv-promo">
            <span class="tv-promo-label">FIRSAT</span>
            ${disc != null ? `<div class="tv-disc">−${disc}<em>%</em></div>` : `<div class="tv-disc tv-disc-plain">${escapeHtml(a.genuine.slice(0, 16))}</div>`}
          </div>
          ${left != null ? `<div class="tv-count"><b>${left}</b><span>gün<br>kaldı</span></div>` : ''}
        </div>
        <div class="tv-progress"><span class="tv-progress-fill"></span></div>
      </div>`;
    dotsEl.innerHTML = pool.map((_, j) => `<button class="tv-dot ${j === i % pool.length ? 'on' : ''}" onclick="todayAd(${j})"></button>`).join('');
  };

  renderSlide((adIndex % pool.length + pool.length) % pool.length);
  adTimer = setInterval(() => { adIndex += 1; renderSlide(adIndex); }, 5000);

  adEl.innerHTML = ads.map(a => {
    const st = stats.per_type?.[a.type] || {};
    const cp = a.copy || {};
    const ai = cp.ai_polished;
    return `
      <article class="ad-card ${a.on_air ? 'on' : ''}">
        <div class="ad-card-top">
          <span class="ad-icon">${escapeHtml(a.icon)}</span>
          <span class="ad-type">${escapeHtml(a.type)}${a.on_air ? '' : ' · pasif'}</span>
          ${ai ? '<span class="ai-chip" title="Müşteri beklentilerine göre yeniden yazıldı">✨ AI</span>' : ''}
          ${a.discount_pct != null ? `<span class="ad-disc">-${a.discount_pct}%</span>` : ''}
        </div>
        <h3>${escapeHtml(ai && cp.headline ? cp.headline : a.headline)}</h3>
        <p class="ad-grant">${escapeHtml(a.genuine)}</p>
        <div class="ad-meta">${escapeHtml(ai && cp.cta ? cp.cta : a.cta)} · son ${escapeHtml(a.valid_until || '')}</div>
        ${ai && cp.context_note ? `<div class="ad-note">${escapeHtml(cp.context_note)}</div>` : ''}
        <div class="ad-stats">
          <span>${st.impressions ?? 0} gösterim</span><span>${st.redeems ?? 0} geri dönüş</span>
        </div>
        <div class="ad-actions">
          <button class="btn btn-ghost btn-sm" onclick="toggleAd('${a.id}')">${a.on_air ? 'Yayını durdur' : 'Yayına al'}</button>
          <button class="btn btn-ghost btn-sm" onclick="bumpAd('${a.id}','impression')">+Gösterim</button>
          <button class="btn btn-ghost btn-sm" onclick="bumpAd('${a.id}','redeem')">+Geri dönüş</button>
        </div>
      </article>`;
  }).join('');
}

async function toggleAd(id) {
  const next = (adsData?.ads || []).map(a => a.id).filter(i => i !== id || (i === id && !(adsData.ads.find(x => x.id === id) || {}).on_air));
  try {
    adsData = await api('/api/v1/ads/on-air', { method: 'POST', body: JSON.stringify({ ids: next }) });
    renderAds();
  } catch (e) { /* sessiz */ }
}

async function bumpAd(id, kind) {
  try {
    adsData = await api(`/api/v1/ads/${id}/${kind}`, { method: 'POST' });
    renderAds();
  } catch (e) { /* sessiz */ }
}

function todayAd(i) {
  adIndex = i;
  if (adTimer) { clearInterval(adTimer); adTimer = null; }
  renderAds();
}

document.addEventListener('DOMContentLoaded', () => {
  initNavigation();
  initClock();
  initButtons();
  initOnboarding();
  initDataManagement();
  initScenarios();
  initCashier();
  initSuppliers();
  initShifts();
  initStock();
  initBM();
  initFinance();
  initCampaigns();
  initAds();
  initWeather();
  initCalendar();
  loadAll();
  pollInterval = setInterval(loadAll, 5000);
});

function initNavigation() {
  document.querySelectorAll('.nav-item').forEach(btn => {
    btn.addEventListener('click', () => {
      navigateTo(btn.dataset.page);
      document.querySelector('.sidebar')?.classList.remove('open');
    });
  });
  document.getElementById('btn-sidebar-collapse')?.addEventListener('click', toggleSidebarCollapse);
  const savedCollapsed = localStorage.getItem('sidebarCollapsed');
  if (savedCollapsed === '1') document.querySelector('.sidebar')?.classList.add('sidebar-collapsed');
  document.getElementById('btn-view-digests')?.addEventListener('click', () => navigateTo('digests'));
  document.getElementById('btn-menu')?.addEventListener('click', () => {
    document.querySelector('.sidebar')?.classList.toggle('open');
  });
}

function toggleSidebarCollapse() {
  const sb = document.querySelector('.sidebar');
  if (!sb) return;
  const collapsed = sb.classList.toggle('sidebar-collapsed');
  localStorage.setItem('sidebarCollapsed', collapsed ? '1' : '0');
  const btn = document.getElementById('btn-sidebar-collapse');
  if (btn) btn.setAttribute('aria-label', collapsed ? 'Menüyü genişlet' : 'Menüyü daralt');
}

function navigateTo(page) {
  document.querySelectorAll('.nav-item').forEach(b => b.classList.toggle('active', b.dataset.page === page));
  document.querySelectorAll('.page').forEach(p => p.classList.toggle('active', p.id === `page-${page}`));
  const [title, subtitle] = PAGE_TITLES[page] || ['', ''];
  document.getElementById('page-title').textContent = title;
  document.getElementById('page-subtitle').textContent = subtitle;
  if (page === 'data') loadDataSection(state.currentDataSection);
  if (page === 'cashier') loadCashierPage();
  if (page === 'suppliers') loadSuppliersPage();
  if (page === 'shifts') loadShiftsPage();
  if (page === 'stock') loadStockPage();
  if (page === 'bm') loadBMPage();
  if (page === 'finance') loadFinancePage();
  if (page === 'ads') loadAdsPage();
  if (page === 'mutfak') renderMutfak();
  if (page === 'campaigns') {
    loadActiveCampaigns().then(() => { if (campaignData) renderCampaigns(); });
  }
}

function initClock() {
  const update = () => {
    const now = new Date();
    document.getElementById('clock').textContent = now.toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
  };
  update();
  setInterval(update, 1000);
}

function initButtons() {
  document.getElementById('btn-refresh').addEventListener('click', loadAll);
  document.getElementById('btn-run-all').addEventListener('click', runAllAgents);
  document.getElementById('btn-clear-findings').addEventListener('click', clearFindings);
  document.getElementById('btn-clear-actions')?.addEventListener('click', clearActions);
  document.getElementById('btn-clear-digests')?.addEventListener('click', clearDigests);
  document.getElementById('btn-trigger-digest').addEventListener('click', triggerDigest);
  document.getElementById('btn-system-reset')?.addEventListener('click', resetTestEnvironment);
  document.getElementById('btn-run-mutfak')?.addEventListener('click', runMutfakAgent);
}

function initOnboarding() {
  const modal = document.getElementById('onboarding-modal');
  const seen = localStorage.getItem('onboarding_seen');

  if (!seen) {
    setTimeout(() => modal.classList.add('active'), 600);
  }

  document.getElementById('btn-skip-onboarding')?.addEventListener('click', () => dismissOnboarding());
  document.getElementById('btn-start-onboarding')?.addEventListener('click', () => {
    dismissOnboarding();
    navigateTo('data');
  });
  document.getElementById('btn-dismiss-onboarding')?.addEventListener('click', () => {
    document.getElementById('onboarding-checklist').style.display = 'none';
    localStorage.setItem('checklist_hidden', '1');
  });
}

function dismissOnboarding() {
  document.getElementById('onboarding-modal').classList.remove('active');
  localStorage.setItem('onboarding_seen', '1');
}

function initDataManagement() {
  document.querySelectorAll('.data-tab').forEach(tab => {
    tab.addEventListener('click', () => {
      document.querySelectorAll('.data-tab').forEach(t => t.classList.remove('active'));
      tab.classList.add('active');
      state.currentDataSection = tab.dataset.section;
      loadDataSection(tab.dataset.section);
    });
  });

  document.getElementById('btn-data-add')?.addEventListener('click', () => openDataEdit(null));
  document.getElementById('btn-data-reset')?.addEventListener('click', resetData);
  document.getElementById('file-import-excel')?.addEventListener('change', (e) => importFile(e, 'excel'));
  document.getElementById('file-import-json')?.addEventListener('change', (e) => importFile(e, 'json'));
  document.getElementById('file-import-csv')?.addEventListener('change', (e) => importFile(e, 'csv'));
  document.getElementById('btn-cancel-edit')?.addEventListener('click', closeDataEdit);
  document.getElementById('data-edit-form')?.addEventListener('submit', saveDataRow);

  document.getElementById('btn-mock-enable')?.addEventListener('click', async () => {
    try {
      const r = await api('/api/v1/mock/enable', { method: 'POST' });
      alert(`Demo verileri yüklendi (${Object.values(r.sections || {}).reduce((a, b) => a + b, 0)} satır). Kampanyalar ve reklam ekranı güncellendi.`);
      campaignData = null;
      adsPageLoaded = false;
      await Promise.all([loadDataSection(state.currentDataSection), refreshAdsFromServer()]);
      loadAll();
    } catch (e) {
      alert(`Mock veri yüklenemedi: ${e.message || e}`);
    }
  });
  document.getElementById('btn-mock-restore')?.addEventListener('click', async () => {
    try {
      const r = await api('/api/v1/mock/restore', { method: 'POST' });
      alert(r.note || 'Gerçek veri geri yüklendi.');
      campaignData = null;
      adsPageLoaded = false;
      await Promise.all([loadDataSection(state.currentDataSection), refreshAdsFromServer()]);
      loadAll();
    } catch (e) {
      alert(`Geri yükleme hatası: ${e.message || e}`);
    }
  });

  loadFieldSchemas();
}

async function loadFieldSchemas() {
  for (const section of Object.keys(DATA_SECTION_LABELS)) {
    try {
      const result = await api(`/api/v1/data/schema/${section}`);
      state.fieldSchemas[section] = result.fields;
    } catch {
      state.fieldSchemas[section] = null;
    }
  }
}

async function initScenarios() {
  try {
    const result = await api('/api/v1/test/scenarios');
    state.scenarios = result.scenarios || [];
  } catch {
    state.scenarios = [];
  }
  renderScenarios();
}

const WEATHER_CACHE_KEY = 'dom_weather_coords';
const WEATHER_FALLBACK = { lat: 40.9869, lon: 29.0271, label: 'Kadıköy, İstanbul' };
let weatherTimer = null;

function initWeather() {
  document.getElementById('btn-weather-refresh')?.addEventListener('click', () => loadWeather(true));
  loadWeather();
}

async function loadWeather(force = false) {
  const widget = document.getElementById('weather-widget');
  if (!widget) return;
  clearTimeout(weatherTimer);
  let coords = null;
  try {
    const cached = localStorage.getItem(WEATHER_CACHE_KEY);
    if (cached) coords = JSON.parse(cached);
  } catch { /* geçersiz önbellek */ }
  if (!coords || force) {
    coords = await getCoords();
    if (coords) {
      localStorage.setItem(WEATHER_CACHE_KEY, JSON.stringify(coords));
    } else {
      renderWeatherError('Konum izni verilmedi veya tarayıcı konumu desteklemiyor.');
      return;
    }
  }
  document.getElementById('weather-loc').textContent = coords.label || 'Konumunuz';
  widget.innerHTML = '<div class="weather-loading"><span class="empty-icon">⏳</span><p>Hava durumu getiriliyor…</p></div>';
  try {
    const result = await api(`/api/v1/weather?lat=${coords.lat}&lon=${coords.lon}`);
    renderWeather(result);
  } catch (e) {
    renderWeatherError(e.message);
  }
}

function getCoords() {
  return new Promise(resolve => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(
      pos => resolve({ lat: +pos.coords.latitude.toFixed(4), lon: +pos.coords.longitude.toFixed(4), label: 'Konumunuz' }),
      () => resolve(null),
      { timeout: 8000, maximumAge: 600000 }
    );
  });
}

function renderWeather(r) {
  const widget = document.getElementById('weather-widget');
  if (r.status !== 'ok' || !r.current) {
    renderWeatherError(r.error);
    return;
  }
  const c = r.current;
  const now = `
    <div class="weather-now">
      <img class="weather-icon" src="https://openweathermap.org/img/wn/${c.icon}@2x.png" alt="">
      <div class="weather-temp">${Math.round(c.temp)}°C</div>
      <div class="weather-desc">${escapeHtml(c.description)}</div>
      <div class="weather-meta">Hissedilen ${Math.round(c.feels_like)}° · Nem %${c.humidity} · Rüzgar ${c.wind_speed} m/s</div>
    </div>`;
  const forecast = (r.forecast || []).map(f => `
    <div class="weather-slot">
      <span class="weather-slot-time">${escapeHtml(f.time)}</span>
      <img src="https://openweathermap.org/img/wn/${f.icon}.png" alt="">
      <span class="weather-slot-temp">${Math.round(f.temp)}°</span>
      ${f.precipitation_mm > 0 ? `<span class="weather-slot-rain">💧 ${f.precipitation_mm}mm</span>` : ''}
    </div>`).join('');
  const recs = (r.recommendations || []).map(weatherRecCard).join('');
  widget.innerHTML = `
    <div class="weather-grid">
      ${now}
      ${forecast ? `<div class="weather-forecast">${forecast}</div>` : ''}
    </div>
    <div class="weather-recs">
      <h4>Stok &amp; Satın Alma Önerileri</h4>
      ${recs || '<p class="data-hint">Öneri yok.</p>'}
    </div>`;
  weatherTimer = setTimeout(() => loadWeather(), 10 * 60 * 1000);
}

function weatherRecCard(rec) {
  const items = (rec.items || []).map(it => `
    <div class="weather-rec-item">
      <span class="weather-rec-item-name">${escapeHtml(it.name)}</span>
      <span class="weather-rec-item-stock">Stok: ${it.current_stock} ${escapeHtml(it.unit)}</span>
      ${it.days_cover !== undefined ? `<span class="weather-rec-item-days">${it.days_cover} gün</span>` : ''}
      ${it.suggested_order_qty ? `<span class="weather-rec-item-order">+${it.suggested_order_qty} ${escapeHtml(it.unit)} sipariş</span>` : ''}
    </div>`).join('');
  return `
    <div class="weather-rec sev-${rec.severity}">
      <div class="weather-rec-head">
        <span class="weather-rec-type">${escapeHtml(rec.type)}</span>
        <strong>${escapeHtml(rec.title)}</strong>
      </div>
      <p class="weather-rec-detail">${escapeHtml(rec.detail)}</p>
      ${items ? `<div class="weather-rec-items">${items}</div>` : ''}
    </div>`;
}

function renderWeatherError(err) {
  const widget = document.getElementById('weather-widget');
  document.getElementById('weather-loc').textContent = 'Konum yok';
  widget.innerHTML = `
    <div class="weather-error">
      <span class="empty-icon">🌧</span>
      <p>Hava durumu yüklenemedi</p>
      <span class="weather-error-msg">${escapeHtml(err || 'Bilinmeyen hata')}</span>
      <button class="btn btn-sm btn-ghost" id="btn-weather-fallback">Kadıköy (İstanbul) kullan</button>
    </div>`;
  document.getElementById('btn-weather-fallback')?.addEventListener('click', () => {
    localStorage.setItem(WEATHER_CACHE_KEY, JSON.stringify(WEATHER_FALLBACK));
    loadWeather(true);
  });
}

const calendarState = { month: '', holidays: [], notes: [], reservations: [] };

function initCalendar() {
  document.getElementById('btn-cal-refresh')?.addEventListener('click', async () => {
    showToast('Google takvimi güncelleniyor…', 'info');
    try {
      await api('/api/v1/calendar/refresh', { method: 'POST' });
      showToast('Tatil takvimi güncellendi', 'success');
      await loadCalendar(true);
    } catch (e) {
      showToast(e.message, 'error');
    }
  });
  document.getElementById('calendar-day-modal')?.addEventListener('click', (e) => {
    if (e.target === e.currentTarget) closeCalendarDay();
  });
  loadCalendar();
}

async function loadCalendar(force = false) {
  const widget = document.getElementById('calendar-widget');
  if (!widget) return;
  if (!calendarState.month) calendarState.month = todayLocal().slice(0, 7);
  try {
    const result = await api(`/api/v1/calendar?month=${calendarState.month}`);
    calendarState.holidays = result.holidays || [];
    calendarState.notes = result.notes || [];
    calendarState.reservations = result.reservations || [];
    renderCalendar();
  } catch (e) {
    widget.innerHTML = `<div class="weather-error"><span class="empty-icon">📅</span><p>Takvim yüklenemedi</p><span class="weather-error-msg">${escapeHtml(e.message)}</span></div>`;
  }
}

function calendarMonthLabel(month) {
  const [y, m] = month.split('-').map(Number);
  const date = new Date(y, m - 1, 1);
  return date.toLocaleDateString('tr-TR', { month: 'long', year: 'numeric' });
}

function shiftCalendarMonth(delta) {
  const [y, m] = calendarState.month.split('-').map(Number);
  const date = new Date(y, m - 1 + delta, 1);
  calendarState.month = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}`;
  loadCalendar();
}

function renderCalendar() {
  const widget = document.getElementById('calendar-widget');
  const [y, m] = calendarState.month.split('-').map(Number);
  const firstDay = new Date(y, m - 1, 1);
  const daysInMonth = new Date(y, m, 0).getDate();
  const startOffset = (firstDay.getDay() + 6) % 7; // Pazartesi başlangıç
  const today = todayLocal();

  const holidaysByDate = {};
  (calendarState.holidays || []).forEach(h => { (holidaysByDate[h.date] = holidaysByDate[h.date] || []).push(h); });
  const notesByDate = {};
  (calendarState.notes || []).forEach(n => { (notesByDate[n.date] = notesByDate[n.date] || []).push(n); });
  const resByDate = {};
  (calendarState.reservations || []).forEach(r => { (resByDate[r.date] = resByDate[r.date] || []).push(r); });

  const weekdayNames = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Paz'];
  let cells = '';
  for (let i = 0; i < startOffset; i++) cells += '<div class="cal-cell cal-empty"></div>';
  for (let d = 1; d <= daysInMonth; d++) {
    const dateStr = `${calendarState.month}-${String(d).padStart(2, '0')}`;
    const hols = holidaysByDate[dateStr] || [];
    const notes = notesByDate[dateStr] || [];
    const res = resByDate[dateStr] || [];
    const isToday = dateStr === today;
    const isWeekend = (firstDay.getDay() + (d - 1)) % 7 >= 5;
    const holidayCls = hols.length ? `cal-holiday-${hols[0].type || 'resmi'}` : '';
    cells += `
      <div class="cal-cell ${isToday ? 'is-today' : ''} ${isWeekend ? 'is-weekend' : ''}" onclick="openCalendarDay('${dateStr}')">
        <span class="cal-day-num">${d}</span>
        ${hols.map(h => `<span class="cal-holiday-badge ${holidayCls}">${h.type === 'bayram' ? '🕌' : h.type === 'arife' ? '🌙' : '🏛'} ${escapeHtml(shortHolidayName(h.name))}</span>`).join('')}
        ${notes.length ? `<span class="cal-indicator cal-note-dot" title="${notes.length} not">💬 ${notes.length}</span>` : ''}
        ${res.length ? `<span class="cal-indicator cal-res-badge" title="Rezervasyon">🪑 ${res.length}</span>` : ''}
      </div>`;
  }

  widget.innerHTML = `
    <div class="cal-header">
      <button class="btn btn-ghost btn-sm" onclick="shiftCalendarMonth(-1)">◀</button>
      <strong class="cal-month-label">${calendarMonthLabel(calendarState.month)}</strong>
      <button class="btn btn-ghost btn-sm" onclick="shiftCalendarMonth(1)">▶</button>
      <span class="cal-today-btn"><button class="btn btn-ghost btn-sm" onclick="gotoCalendarToday()">Bugün</button></span>
    </div>
    <div class="cal-legend">
      <span><span class="cal-legend-dot lg-bayram">🕌</span> Bayram</span>
      <span><span class="cal-legend-dot lg-arife">🌙</span> Arife</span>
      <span><span class="cal-legend-dot lg-resmi">🏛</span> Resmi Tatil</span>
      <span><span class="cal-legend-dot">💬</span> Not</span>
      <span><span class="cal-legend-dot">🪑</span> Rezervasyon</span>
    </div>
    <div class="cal-grid">
      ${weekdayNames.map(w => `<div class="cal-weekday">${w}</div>`).join('')}
      ${cells}
    </div>
    <p class="data-hint">Bir güne tıklayarak not düşebilir ve rezervasyon yapabilirsiniz.</p>`;
}

function shortHolidayName(name) {
  return name.replace(/^Atatürk'ü Anma, Gençlik ve Spor Bayramı$/, 'Gençlik ve Spor Bayramı')
    .replace(/^Atatürk'ü Anma Günü$/, 'Atatürk’ü Anma')
    .replace(/^Ulusal Egemenlik ve Çocuk Bayramı$/, 'Ulusal Egemenlik')
    .replace(/^Cumhuriyet Bayramı Arifesi \(yarım gün\)$/, 'Cumhuriyet Arifesi')
    .replace(/^Emek ve Dayanışma Günü$/, 'İşçi Bayramı')
    .replace(/\(yarım gün\)$/, ' (½)');
}

function gotoCalendarToday() {
  calendarState.month = todayLocal().slice(0, 7);
  loadCalendar();
}

function openCalendarDay(dateStr) {
  const hols = (calendarState.holidays || []).filter(h => h.date === dateStr);
  const notes = (calendarState.notes || []).filter(n => n.date === dateStr);
  const res = (calendarState.reservations || []).filter(r => r.date === dateStr);
  const label = new Date(dateStr + 'T12:00:00').toLocaleDateString('tr-TR', { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  document.getElementById('calendar-day-title').textContent = `📅 ${label}`;
  document.getElementById('calendar-day-body').innerHTML = `
    <div class="cal-day-holidays">
      ${hols.length
        ? hols.map(h => `<span class="cal-holiday-badge cal-holiday-${h.type}">${h.type === 'bayram' ? '🕌' : h.type === 'arife' ? '🌙' : '🏛'} ${escapeHtml(h.name)}${h.half_day ? ' (yarım gün)' : ''}</span>`).join('')
        : '<span class="data-hint">Bu gün tatil değil.</span>'}
    </div>

    <h4 class="cal-section-title">💬 Notlar</h4>
    <form class="cal-add-form" onsubmit="event.preventDefault(); addCalendarNote('${dateStr}')">
      <input id="cal-note-title" class="stock-input" placeholder="Not başlığı" required>
      <input id="cal-note-text" class="stock-input" placeholder="Detay (opsiyonel)">
      <button class="btn btn-sm btn-primary">Ekle</button>
    </form>
    <div class="cal-list" id="cal-notes-list">
      ${notes.length
        ? notes.map(n => `
          <div class="cal-list-item">
            <span class="cal-tag tag-${escapeHtml(n.tag || 'genel')}">${escapeHtml(n.tag || 'genel')}</span>
            <strong>${escapeHtml(n.title)}</strong>
            <span class="cal-list-meta">${escapeHtml(n.text || '')}</span>
            <button class="btn btn-ghost btn-sm" onclick="deleteCalendarNote(${n.index})">🗑</button>
          </div>`).join('')
        : '<span class="data-hint">Not yok.</span>'}
    </div>

    <h4 class="cal-section-title">🪑 Rezervasyonlar</h4>
    <form class="cal-add-form" onsubmit="event.preventDefault(); addReservation('${dateStr}')">
      <input id="cal-res-customer" class="stock-input" placeholder="Müşteri adı" required>
      <input id="cal-res-time" class="stock-input" type="time" value="19:00">
      <input id="cal-res-guests" class="stock-input" type="number" min="1" value="2" style="width:70px">
      <input id="cal-res-phone" class="stock-input" placeholder="Telefon">
      <button class="btn btn-sm btn-primary">Rezervasyon</button>
    </form>
    <div class="cal-list" id="cal-res-list">
      ${res.length
        ? res.map(r => `
          <div class="cal-list-item">
            <span class="cal-tag ${r.status === 'onaylandı' ? 'tag-onaylandı' : r.status === 'iptal' ? 'tag-iptal' : 'tag-bekliyor'}">${escapeHtml(r.status)}</span>
            <strong>${escapeHtml(r.customer)}</strong>
            <span class="cal-list-meta">${escapeHtml(r.time)} · ${r.guests} kişi${r.phone ? ' · ☎ ' + escapeHtml(r.phone) : ''}</span>
            <span class="cal-list-meta">${escapeHtml(r.note || '')}</span>
            <button class="btn btn-ghost btn-sm" onclick="deleteReservation(${r.index})">🗑</button>
          </div>`).join('')
        : '<span class="data-hint">Rezervasyon yok.</span>'}
    </div>
    <div class="modal-actions">
      <button type="button" class="btn btn-ghost" onclick="closeCalendarDay()">Kapat</button>
    </div>`;
  document.getElementById('calendar-day-modal').classList.add('active');
}

function closeCalendarDay() {
  document.getElementById('calendar-day-modal').classList.remove('active');
}

async function addCalendarNote(dateStr) {
  const title = document.getElementById('cal-note-title').value.trim();
  const text = document.getElementById('cal-note-text').value.trim();
  if (!title) return showToast('Not başlığı girin', 'error');
  try {
    await api('/api/v1/calendar/note', { method: 'POST', body: JSON.stringify({ date: dateStr, title, text }) });
    showToast('Not eklendi', 'success');
    await loadCalendar();
    openCalendarDay(dateStr);
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function addReservation(dateStr) {
  const customer = document.getElementById('cal-res-customer').value.trim();
  const time = document.getElementById('cal-res-time').value || '19:00';
  const guests = parseInt(document.getElementById('cal-res-guests').value, 10) || 2;
  const phone = document.getElementById('cal-res-phone').value.trim();
  if (!customer) return showToast('Müşteri adı girin', 'error');
  try {
    await api('/api/v1/calendar/reservation', { method: 'POST', body: JSON.stringify({ date: dateStr, time, customer, guests, phone }) });
    showToast('Rezervasyon eklendi', 'success');
    await loadCalendar();
    openCalendarDay(dateStr);
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function deleteCalendarNote(index) {
  if (!confirm('Bu notu silmek istediğinize emin misiniz?')) return;
  try {
    await api(`/api/v1/calendar/note/${index}`, { method: 'DELETE' });
    showToast('Not silindi', 'success');
    await loadCalendar();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function deleteReservation(index) {
  if (!confirm('Bu rezervasyonu silmek istediğinize emin misiniz?')) return;
  try {
    await api(`/api/v1/calendar/reservation/${index}`, { method: 'DELETE' });
    showToast('Rezervasyon silindi', 'success');
    await loadCalendar();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

function renderScenarios() {
  const container = document.getElementById('scenarios-grid');
  if (!container) return;

  if (!state.scenarios.length) {
    container.innerHTML = `
      <div class="empty-state" style="grid-column: 1/-1">
        <span class="empty-icon">🧪</span>
        <p>Senaryo yüklenemedi</p>
        <span class="empty-hint">python main.py çalışır durumda mı kontrol edin</span>
      </div>`;
    return;
  }

  container.innerHTML = state.scenarios.map(s => {
    const agentNames = s.agents.map(a => (AGENT_META_NAMES[a] || a)).join(', ');
    return `
      <div class="scenario-card" style="--sc-color: ${s.color}">
        <div class="scenario-icon" style="background: ${s.color}22">${s.icon}</div>
        <div class="scenario-body">
          <h3>${s.title}</h3>
          <p>${s.desc}</p>
          <div class="scenario-meta">
            <span class="scenario-badge">${s.agent_count} agent</span>
            <span class="scenario-badge">${agentNames}</span>
          </div>
        </div>
        <button class="btn btn-primary btn-sm" onclick="runScenario('${s.id}')">▶ Çalıştır</button>
      </div>`;
  }).join('');
}

async function runScenario(scenarioId) {
  showLoading('Senaryo çalıştırılıyor...');
  try {
    const result = await api(`/api/v1/test/scenario/${scenarioId}`, { method: 'POST' });
    showToast(result.message || 'Senaryo tamamlandı', 'success');
    await loadAll();
    if (result.digests_count > 0) {
      navigateTo('digests');
    } else if (result.findings_count > 0) {
      navigateTo('findings');
    }
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

let cashierCart = [];
let cashierProducts = [];
let cashierFilter = 'all';
let cashierSalesRows = [];
let cashierServiceTimes = [];
let cashierStations = [];

function initCashier() {
  const dateInput = document.getElementById('stockops-deduct-date');
  if (dateInput && !dateInput.value) dateInput.value = todayLocal();
  document.getElementById('btn-cashier-checkout')?.addEventListener('click', confirmSale);
  document.getElementById('btn-cashier-sales-toggle')?.addEventListener('click', toggleCashierSales);
  document.getElementById('btn-new-product')?.addEventListener('click', openNewProductModal);
  document.getElementById('btn-recipe-save')?.addEventListener('click', saveProductRecipe);
  document.getElementById('btn-recipe-cancel')?.addEventListener('click', closeRecipeModal);
  document.getElementById('btn-recipe-delete')?.addEventListener('click', deleteProduct);
  document.getElementById('recipe-edit-modal')?.addEventListener('click', (e) => {
    if (e.target === e.currentTarget) closeRecipeModal();
  });
  ['st-prep-time', 'st-service-time'].forEach(id => {
    document.getElementById(id)?.addEventListener('input', updateServiceTotal);
  });
  document.getElementById('btn-stockops-deduct')?.addEventListener('click', saveManualDeduct);
  document.getElementById('stockops-deduct-sku')?.addEventListener('change', (e) => {
    const item = state.inventory.find(i => i.sku === e.target.value);
    if (item) {
      document.getElementById('stockops-deduct-qty').placeholder = `mevcut: ${item.current_stock} ${item.unit}`;
    }
  });
  document.getElementById('btn-qr-upload')?.addEventListener('click', () => document.getElementById('qr-file-input')?.click());
  document.getElementById('qr-file-input')?.addEventListener('change', onMenuQrFile);
  document.getElementById('btn-qr-remove')?.addEventListener('click', removeMenuQr);
  document.getElementById('btn-qr-fullscreen')?.addEventListener('click', openQrFullscreen);
  document.getElementById('btn-qr-close')?.addEventListener('click', closeQrFullscreen);
  document.getElementById('qr-fullscreen')?.addEventListener('click', (e) => {
    if (e.target === e.currentTarget) closeQrFullscreen();
  });
  loadMenuQr();
}

async function loadCashierPage() {
  try {
    const [products, sales, inventory, activeCamp, serviceTimes, stations] = await Promise.all([
      api('/api/v1/data/products'),
      api('/api/v1/data/sales'),
      api('/api/v1/data/inventory'),
      api('/api/v1/campaigns/active').catch(() => ({ campaigns: [] })),
      api('/api/v1/data/service_times'),
      api('/api/v1/data/kitchen_stations').catch(() => ({ rows: [] })),
    ]);
    cashierProducts = (products.rows || []).filter(p => p.product_id && p.name);
    state.inventory = inventory.rows || [];
    cashierSalesRows = sales.rows || [];
    cashierServiceTimes = serviceTimes.rows || [];
    cashierStations = stations.rows || [];
    activeCampaigns = (activeCamp && activeCamp.campaigns) ? activeCamp.campaigns.filter(c => (c.status || 'active') === 'active') : [];
    renderCashierMenu();
    renderCashierSales(cashierSalesRows);
    renderCashierFire();
  } catch (e) {
    showToast('Kasiyer verileri yüklenemedi: ' + e.message, 'error');
  }
}

function campaignsForProduct(productId) {
  return (activeCampaigns || []).filter(c =>
    (c.target_products || []).some(t => t.id === productId) &&
    String(c.product_id || '') !== productId);
}

function campaignDiscountPct(productId) {
  let disc = null;
  campaignsForProduct(productId).forEach(c => {
    (c.target_products || []).forEach(t => {
      if (t.id === productId && t.discount_pct != null) {
        disc = disc == null ? Number(t.discount_pct) : Math.min(disc, Number(t.discount_pct));
      }
    });
  });
  return disc;
}

function campaignPricePct(productId, basePrice) {
  const disc = campaignDiscountPct(productId);
  if (disc == null) return null;
  return Math.round(basePrice * (1 + disc / 100) * 100) / 100;
}

async function loadMenuQr() {
  try {
    const res = await api('/api/v1/qr');
    const has = res.uploaded && res.url;
    document.getElementById('qr-show').style.display = has ? '' : 'none';
    document.getElementById('qr-empty').style.display = has ? 'none' : '';
    document.getElementById('btn-qr-remove').style.display = has ? '' : 'none';
    document.getElementById('btn-qr-fullscreen').style.display = has ? '' : 'none';
    if (has) {
      const src = `${res.url}?t=${Date.now()}`;
      document.getElementById('qr-image').src = src;
      document.getElementById('qr-image-full').src = src;
    }
  } catch (e) {
    showToast('QR durumu yüklenemedi: ' + e.message, 'error');
  }
}

async function onMenuQrFile(e) {
  const file = e.target.files && e.target.files[0];
  if (!file) return;
  if (!file.type.startsWith('image/')) {
    showToast('Lütfen bir görsel seçin.', 'error');
    return;
  }
  if (file.size > 2 * 1024 * 1024) {
    showToast('Görsel 2MB üzerinde olamaz.', 'error');
    return;
  }
  const fd = new FormData();
  fd.append('file', file);
  setFeedback('qr-feedback', 'Yükleniyor...', 'info');
  try {
    const res = await fetch(`${API}/api/v1/qr/upload`, { method: 'POST', body: fd });
    if (!res.ok) {
      const err = await res.json().catch(() => ({}));
      throw new Error(err.detail || 'Yükleme başarısız');
    }
    await res.json();
    e.target.value = '';
    await loadMenuQr();
    setFeedback('qr-feedback', '✅ Menü QR kodu yüklendi.', 'success');
  } catch (err) {
    setFeedback('qr-feedback', 'Yüklenemedi: ' + err.message, 'error');
  }
}

async function removeMenuQr() {
  try {
    await fetch(`${API}/api/v1/qr`, { method: 'DELETE' });
    await loadMenuQr();
    setFeedback('qr-feedback', 'QR kodu kaldırıldı.', 'success');
  } catch (err) {
    setFeedback('qr-feedback', 'Kaldırılamadı: ' + err.message, 'error');
  }
}

function openQrFullscreen() {
  document.getElementById('qr-fullscreen').classList.add('active');
}

function closeQrFullscreen() {
  document.getElementById('qr-fullscreen').classList.remove('active');
}

function setFeedback(id, message, type = 'info') {
  const el = document.getElementById(id);
  if (!el) return;
  const className = type === 'error' ? 'pos-feedback-box pos-warn'
    : type === 'success' ? 'pos-feedback-box'
    : 'pos-feedback-box';
  el.innerHTML = `<div class="${className}">${message}</div>`;
}

function renderCashierFire() {
  const skuSelect = document.getElementById('stockops-deduct-sku');
  if (!skuSelect) return;
  skuSelect.innerHTML = state.inventory.length
    ? state.inventory.map(i => `<option value="${i.sku}">${i.name} — ${i.current_stock} ${i.unit}</option>`).join('')
    : '<option value="">Envanter boş</option>';
}

function renderCashierMenu() {
  document.getElementById('cashier-products-tag').textContent = `${cashierProducts.length} ürün`;

  const cats = ['all', ...new Set(cashierProducts.map(p => p.category).filter(Boolean))];
  document.getElementById('cashier-cats').innerHTML = cats.map(c => {
    const label = c === 'all' ? 'Tümü' : c;
    return `<button class="cashier-cat ${cashierFilter === c ? 'active' : ''}" onclick="setCashierFilter('${c}')">${escapeHtml(label)}</button>`;
  }).join('');

  const shown = cashierFilter === 'all' ? cashierProducts : cashierProducts.filter(p => p.category === cashierFilter);
  document.getElementById('cashier-menu').innerHTML = shown.length
    ? shown.map((p, idx) => {
        const inCart = cashierCart.find(i => i.product_id === p.product_id)?.quantity || 0;
        const recipeCount = (() => { try { return (JSON.parse(p.recipe || '[]') || []).length; } catch (e) { return 0; } })();
        const base = parseFloat(p.price_try || 0);
        const campaigns = campaignsForProduct(p.product_id);
        const disc = campaignDiscountPct(p.product_id);
        const segPrice = campaignPricePct(p.product_id, base);
        const badge = campaigns.map(c => {
          const t = (c.target_products || []).find(x => x.id === p.product_id) || {};
          const tag = t.discount_pct != null ? `%${Math.abs(Number(t.discount_pct))} indirim` : 'kampanya';
          return `<span class="cashier-camp-badge" title="${escapeHtml(`${c.type} — ${c.start_date} → ${c.end_date}`)}">${escapeHtml(c.type)} ${tag}</span>`;
        }).join('');
        return `
        <div class="cashier-item ${inCart ? 'in-cart' : ''}">
          ${badge ? `<div class="cashier-camp-row">${badge}</div>` : ''}
          <button class="cashier-recipe-btn" onclick="openRecipeEditor(${idx})" title="Malzemeleri düzenle">🧪</button>
          <button class="cashier-item-main" onclick="addToCart('${p.product_id}')">
            <span class="cashier-item-name">${escapeHtml(p.name)}</span>
            <span class="cashier-item-price">
              ${segPrice != null
                ? `<s>₺${base.toFixed(2)}</s> <b class="camp-price">₺${segPrice.toFixed(2)}</b>`
                : `₺${base.toFixed(2)}`}
            </span>
            <span class="cashier-item-recipe ${recipeCount ? '' : 'missing'}">${recipeCount ? `🧪 ${recipeCount} malzeme` : '＋ Malzeme tanımla'}</span>
          </button>
          ${inCart ? `<span class="cashier-item-count">×${inCart}</span>` : ''}
        </div>`;
      }).join('')
    : '<div class="empty-state"><p>Ürün yok</p><span class="empty-hint">"＋ Yeni Ürün" butonuyla menü ürünü ekleyin — malzemelerini seçtiğinizde satışta stoktan otomatik düşülür</span></div>';
  renderCashierCart();
}

function setCashierFilter(cat) {
  cashierFilter = cat;
  renderCashierMenu();
}

function addToCart(productId) {
  const p = cashierProducts.find(x => x.product_id === productId);
  if (!p) return;
  const base = parseFloat(p.price_try || 0);
  const campPrice = campaignPricePct(productId, base);
  const line = cashierCart.find(i => i.product_id === productId);
  if (line) line.quantity += 1;
  else cashierCart.push({ product_id: productId, name: p.name, price_try: campPrice != null ? campPrice : base, quantity: 1 });
  renderCashierMenu();
}

function changeCartQty(index, delta) {
  const line = cashierCart[index];
  if (!line) return;
  line.quantity += delta;
  if (line.quantity <= 0) cashierCart.splice(index, 1);
  renderCashierMenu();
}

function renderCashierCart() {
  document.getElementById('cashier-cart-tag').textContent = `${cashierCart.length} kalem`;
  const total = cashierCart.reduce((s, i) => s + i.price_try * i.quantity, 0);
  document.getElementById('cashier-total').textContent = `₺${total.toFixed(2)}`;
  document.getElementById('cashier-cart').innerHTML = cashierCart.length
    ? cashierCart.map((i, idx) => `
      <div class="cashier-cart-row">
        <div class="cashier-cart-info">
          <strong>${escapeHtml(i.name)}</strong>
          <span>₺${i.price_try.toFixed(2)}</span>
        </div>
        <div class="cashier-cart-qty">
          <button class="btn btn-sm btn-ghost" onclick="changeCartQty(${idx}, -1)">−</button>
          <span>${i.quantity}</span>
          <button class="btn btn-sm btn-ghost" onclick="changeCartQty(${idx}, 1)">＋</button>
        </div>
        <span class="cashier-cart-line">₺${(i.price_try * i.quantity).toFixed(2)}</span>
      </div>`).join('')
    : '<div class="empty-state"><p>Sepet boş</p><span class="empty-hint">Soldan ürünlere dokunarak ekleyin</span></div>';
}

let recipeEditIndex = null;

function renderRecipeMaterials(existing = {}) {
  document.getElementById('recipe-edit-list').innerHTML = state.inventory.length
    ? state.inventory.map(i => {
        const qty = existing[i.sku] ?? 0;
        return `
        <div class="cashier-deduct-row">
          <span class="cashier-deduct-name">${escapeHtml(i.name)} <small>${i.current_stock} ${escapeHtml(i.unit || 'kg')} stokta</small></span>
          <input class="stock-input recipe-qty" type="number" min="0" step="0.1" value="${qty}" data-sku="${i.sku}" data-unit="${i.unit || 'kg'}">
        </div>`;
      }).join('')
    : '<div class="empty-state"><p>Envanter boş — önce Stok Takip sayfasından malzeme ekleyin</p></div>';
}

function renderServiceTimeOptions(existing = {}) {
  const stSelect = document.getElementById('st-station');
  const names = [...new Set(cashierStations.map(s => (s.name || s.station_id || '').trim()).filter(Boolean))];
  stSelect.innerHTML = names.length
    ? names.map(n => `<option value="${escapeHtml(n)}" ${existing.station === n ? 'selected' : ''}>${escapeHtml(n)}</option>`).join('')
    : '<option value="">— istasyon tanımlı değil —</option>';
  if (names.length && existing.station && !names.includes(existing.station)) {
    stSelect.insertAdjacentHTML('afterbegin', `<option value="${escapeHtml(existing.station)}" selected>${escapeHtml(existing.station)}</option>`);
  }
}

function fillServiceTimeFields(productId) {
  const st = (cashierServiceTimes || []).find(r => r.product_id === productId);
  const prep = st ? parseFloat(st.prep_time_min) : null;
  const serv = st ? parseFloat(st.service_time_min) : null;
  const total = st ? parseFloat(st.total_time_min) : null;
  const prepVal = prep != null && !isNaN(prep) ? prep : (total != null && !isNaN(total) && serv != null && !isNaN(serv) ? Math.max(0, total - serv) : (total != null && !isNaN(total) ? total : ''));
  document.getElementById('st-prep-time').value = prepVal != null ? prepVal : '';
  document.getElementById('st-service-time').value = serv != null && !isNaN(serv) ? serv : '';
  document.getElementById('st-required-staff').value = st && st.required_staff != null ? st.required_staff : 1;
  document.getElementById('st-peak-factor').value = st && st.peak_factor != null ? st.peak_factor : 1;
  renderServiceTimeOptions({ station: st && st.station ? st.station : '' });
  updateServiceTotal();
}

function updateServiceTotal() {
  const prep = parseFloat(document.getElementById('st-prep-time').value) || 0;
  const serv = parseFloat(document.getElementById('st-service-time').value) || 0;
  const totalEl = document.getElementById('st-total-time');
  if (totalEl) totalEl.value = (prep + serv).toFixed(1);
}

function resetServiceTimeFields() {
  document.getElementById('st-prep-time').value = '';
  document.getElementById('st-service-time').value = '';
  document.getElementById('st-required-staff').value = 1;
  document.getElementById('st-peak-factor').value = 1;
  renderServiceTimeOptions({});
  updateServiceTotal();
}

function openNewProductModal() {
  recipeEditIndex = null;
  document.getElementById('recipe-edit-title').textContent = '＋ Yeni Ürün';
  document.getElementById('recipe-name').value = '';
  document.getElementById('recipe-name').disabled = false;
  document.getElementById('recipe-category').value = '';
  document.getElementById('recipe-price').value = '';
  document.getElementById('btn-recipe-delete').hidden = true;
  renderRecipeMaterials();
  resetServiceTimeFields();
  document.getElementById('recipe-edit-modal').classList.add('active');
  document.getElementById('recipe-name').focus();
}

function openRecipeEditor(productIndex) {
  const p = cashierProducts[productIndex];
  if (!p) return;
  recipeEditIndex = productIndex;
  document.getElementById('recipe-edit-title').textContent = `🧪 Malzemeler — ${p.name}`;
  document.getElementById('recipe-name').value = p.name || '';
  document.getElementById('recipe-name').disabled = true;
  document.getElementById('recipe-category').value = p.category || '';
  document.getElementById('recipe-price').value = p.price_try || '';
  document.getElementById('btn-recipe-delete').hidden = false;
  const existing = {};
  try {
    JSON.parse(p.recipe || '[]').forEach(r => { existing[r.sku] = parseFloat(r.qty) || 0; });
  } catch (e) { /* bozuk reçete yok sayılır */ }
  renderRecipeMaterials(existing);
  fillServiceTimeFields(p.product_id);
  document.getElementById('recipe-edit-modal').classList.add('active');
}

function closeRecipeModal() {
  document.getElementById('recipe-edit-modal').classList.remove('active');
  recipeEditIndex = null;
}

async function deleteProduct() {
  if (recipeEditIndex === null) return;
  const p = cashierProducts[recipeEditIndex];
  if (!p) return;
  if (!confirm(`"${p.name}" menüden silinsin mi? (Satış geçmişi korunur)`)) return;
  showLoading('Ürün siliniyor...');
  try {
    await api(`/api/v1/data/products/${recipeEditIndex}`, { method: 'DELETE' });
    const stIndex = cashierServiceTimes.findIndex(r => r.product_id === p.product_id);
    if (stIndex >= 0) {
      await api(`/api/v1/data/service_times/${stIndex}`, { method: 'DELETE' });
    }
    showToast(`Ürün silindi: ${p.name}`, 'success');
    closeRecipeModal();
    await loadCashierPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

function makeProductId(name) {
  const norm = String(name).toUpperCase()
    .replace(/Ç/g, 'C').replace(/Ğ/g, 'G').replace(/İ/g, 'I').replace(/Ö/g, 'O').replace(/Ş/g, 'S').replace(/Ü/g, 'U')
    .replace(/[^A-Z0-9]/g, '');
  const clean = norm || 'URUN';
  const used = new Set(cashierProducts.map(p => p.product_id));
  let id = 'PRD-' + clean;
  let n = 2;
  while (used.has(id)) id = `PRD-${clean}-${n++}`;
  return id;
}

async function saveProductRecipe() {
  const name = document.getElementById('recipe-name').value.trim();
  const price = parseFloat(document.getElementById('recipe-price').value);
  if (!name) return showToast('Ürün adı girin', 'error');
  if (!price || price <= 0) return showToast('Geçerli satış fiyatı girin', 'error');

  const recipe = [];
  document.querySelectorAll('#recipe-edit-list .recipe-qty').forEach(input => {
    const qty = parseFloat(input.value) || 0;
    if (qty > 0) recipe.push({ sku: input.dataset.sku, qty, unit: input.dataset.unit });
  });

  const isNew = recipeEditIndex === null;
  const row = {
    name,
    category: document.getElementById('recipe-category').value.trim(),
    price_try: price,
    recipe: JSON.stringify(recipe),
  };
  row.product_id = isNew ? makeProductId(name) : cashierProducts[recipeEditIndex].product_id;

  const prepMin = parseFloat(document.getElementById('st-prep-time').value);
  const servMin = parseFloat(document.getElementById('st-service-time').value);
  const stStaff = parseInt(document.getElementById('st-required-staff').value, 10);
  const stStation = document.getElementById('st-station').value;
  const stPeak = parseFloat(document.getElementById('st-peak-factor').value);
  const stTotal = (prepMin || 0) + (servMin || 0);
  const serviceRow = {
    product_id: row.product_id,
    product_name: name,
    category: row.category,
    prep_time_min: prepMin || 0,
    service_time_min: servMin || 0,
    total_time_min: stTotal,
    required_staff: stStaff || 1,
    station: stStation,
    peak_factor: stPeak || 1,
  };

  showLoading(isNew ? 'Ürün ekleniyor...' : 'Reçete kaydediliyor...');
  try {
    if (isNew) {
      await api('/api/v1/data/products', { method: 'POST', body: JSON.stringify({ row }) });
      showToast(`Ürün eklendi: ${name} (${recipe.length} malzeme)`, 'success');
    } else {
      await api(`/api/v1/data/products/${recipeEditIndex}`, { method: 'PUT', body: JSON.stringify({ row }) });
      showToast(`Ürün güncellendi: ${name} (${recipe.length} malzeme)`, 'success');
    }
    const stIndex = cashierServiceTimes.findIndex(r => r.product_id === row.product_id);
    if (stIndex >= 0) {
      await api(`/api/v1/data/service_times/${stIndex}`, { method: 'PUT', body: JSON.stringify({ row: serviceRow }) });
    } else {
      await api('/api/v1/data/service_times', { method: 'POST', body: JSON.stringify({ row: serviceRow }) });
    }
    closeRecipeModal();
    await loadCashierPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function confirmSale() {
  if (!cashierCart.length) return showToast('Sepet boş — önce ürün ekleyin', 'error');
  const items = cashierCart.map(i => ({ product_id: i.product_id, quantity: i.quantity, unit_price_try: i.price_try }));

  showLoading('Satış kaydediliyor...');
  try {
    const result = await api('/api/v1/cashier/checkout', {
      method: 'POST',
      body: JSON.stringify({ items }),
    });
    const updates = result.stock_updates.map(u => `${u.name}: -${u.deducted} ${u.unit}`).join(' · ');
    const warns = result.warnings?.length ? `<span class="pos-warn">⚠ ${result.warnings.join(' ⚠ ')}</span>` : '';
    document.getElementById('cashier-feedback').innerHTML =
      `<div class="pos-feedback-box">💳 ₺${result.total_try} — ${updates || 'reçeteli stok düşümü yok'}${warns}</div>`;
    showToast(`Satış kaydedildi: ₺${result.total_try}`, 'success');
    cashierCart = [];
    await loadCashierPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

function renderCashierSales(rows) {
  const today = todayLocal();
  const todays = (rows || []).filter(s => s.date === today);
  const total = todays.reduce((s, r) => s + parseFloat(r.total_try || 0), 0);
  document.getElementById('cashier-sales-tag').textContent = `${todays.length} işlem · ₺${total.toFixed(2)}`;
  const recent = [...todays].sort((a, b) => (b.date || '').localeCompare(a.date || '')).slice(0, 20);
  document.getElementById('cashier-sales').innerHTML = recent.length
    ? recent.map(s => `
      <div class="pos-sale-row">
        <span class="pos-sale-date">${s.date}</span>
        <strong>${escapeHtml(s.product_name)}</strong>
        <span class="pos-sale-qty">×${s.quantity}</span>
        <span class="pos-sale-total">₺${s.total_try}</span>
        <button class="btn btn-danger btn-sm" onclick="reverseSale('${s.sale_id}')">↩ Geri Al</button>
      </div>`).join('')
    : '<div class="empty-state"><p>Bugün henüz satış yok</p></div>';
}

async function reverseSale(saleId) {
  const sale = (cashierSalesRows || []).find(s => s.sale_id === saleId);
  const label = sale ? `${sale.product_name} (₺${sale.total_try})` : 'bu satışı';
  if (!confirm(`${label} geri alınsın mı? Stok malzemeleri geri eklenecek.`)) return;
  showLoading('Satış geri alınıyor...');
  try {
    const result = await api('/api/v1/cashier/reverse', { method: 'POST', body: JSON.stringify({ sale_id: saleId }) });
    const restored = result.restored.map(r => `${r.name}: +${r.added} ${r.unit}`).join(' · ');
    showToast(`Satış geri alındı: ${result.product_name} (${restored || 'stok değişmedi'})`, 'success');
    await loadCashierPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

function toggleCashierSales() {
  const panel = document.getElementById('cashier-sales-panel');
  const btn = document.getElementById('btn-cashier-sales-toggle');
  const open = panel.hidden;
  panel.hidden = !open;
  btn.textContent = open ? '🧾 Bugünkü Satışları Gizle' : '🧾 Bugünkü Satışları Göster';
  if (open) {
    renderCashierSales(cashierSalesRows);
    panel.scrollIntoView({ behavior: 'smooth' });
  }
}

async function saveManualDeduct() {
  const sku = document.getElementById('stockops-deduct-sku').value;
  const qty = parseFloat(document.getElementById('stockops-deduct-qty').value);
  const date = document.getElementById('stockops-deduct-date').value || undefined;
  if (!sku) return showToast('Malzeme seçin', 'error');
  if (!qty || qty <= 0) return showToast('Geçerli miktar girin', 'error');

  showLoading('Stok düşülüyor...');
  try {
    const result = await api('/api/v1/stock/deduct', {
      method: 'POST',
      body: JSON.stringify({ sku, quantity: qty, date }),
    });
    document.getElementById('stockops-deduct-feedback').innerHTML =
      `<div class="pos-feedback-box">⬇ ${result.name}: -${result.deducted} ${result.unit} (${result.current} kaldı)</div>`;
    showToast(`Stok düşüldü: ${result.name}`, 'success');
    await loadCashierPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

function initSuppliers() {
  document.getElementById('btn-supplier-research')?.addEventListener('click', researchSelectedSupplier);
  document.getElementById('btn-supplier-research-all')?.addEventListener('click', researchAllSuppliers);
  document.getElementById('supplier-material-custom')?.addEventListener('keydown', e => {
    if (e.key === 'Enter') {
      e.preventDefault();
      researchSelectedSupplier();
    }
  });
  document.getElementById('supplier-fav-only')?.addEventListener('change', () => renderSupplierCatalog());
}

async function loadSuppliersPage() {
  try {
    const [catalog, inventory, products] = await Promise.all([
      api('/api/v1/data/supplier_catalog'),
      api('/api/v1/data/inventory'),
      api('/api/v1/data/products'),
    ]);
    state.supplierCatalog = catalog.rows || [];
    state.inventory = inventory.rows || [];
    state.products = products.rows || [];
    renderSuppliersPage();
  } catch (e) {
    showToast('Satıcı verileri yüklenemedi: ' + e.message, 'error');
  }
}

function renderSuppliersPage() {
  const select = document.getElementById('supplier-material-select');
  select.innerHTML = state.inventory.length
    ? state.inventory.map(i => `<option value="${i.sku}">${i.name} (${i.sku})</option>`).join('')
    : '<option value="">Envanter boş</option>';

  const datalist = document.getElementById('material-name-list');
  if (datalist) {
    const names = new Set();
    state.inventory.forEach(i => names.add(i.name));
    (state.products || []).forEach(p => { if (p.name) names.add(p.name); });
    datalist.innerHTML = [...names].map(n => `<option value="${n}">`).join('');
  }

  const mapsConfigured = state.stats?.integrations?.maps_configured;
  const lastSource = state.supplierResults[0]?.candidates?.[0]?.source;
  const tag = lastSource === 'google_maps' ? 'Google Maps (gerçek)'
    : lastSource === 'simulation' ? (mapsConfigured ? 'Simülasyon (Google Maps API etkinleştirilmemiş)' : 'Simülasyon (API anahtarı yok)')
    : mapsConfigured ? 'Google Maps (gerçek)' : 'Simülasyon (API anahtarı yok)';
  document.getElementById('suppliers-mode-tag').textContent = tag;

  renderSupplierCandidates();
  renderSupplierCatalog();
}

function renderSupplierCandidates() {
  const container = document.getElementById('supplier-candidates');
  if (!state.supplierResults.length) {
    container.innerHTML = `
      <div class="empty-state" style="margin-top:16px">
        <span class="empty-icon">🔍</span>
        <p>Henüz araştırma yapılmadı</p>
        <span class="empty-hint">Bir malzeme seçip "Araştır & Kaydet"e tıklayın</span>
      </div>`;
    return;
  }

  container.innerHTML = state.supplierResults.map(r => `
    <div class="supplier-result">
      <div class="supplier-result-head">
        <h3>${r.name}</h3>
        <span class="supplier-current">Mevcut: ₺${r.current_price}/${r.unit}</span>
      </div>
      <div class="supplier-cand-grid">
        ${r.candidates.length ? r.candidates.map(c => {
          const cheaper = c.unit_price_try < r.current_price;
          const catIndex = state.supplierCatalog.findIndex(x => x.name === c.name && x.sku === c.sku);
          const isFav = catIndex >= 0 && state.supplierCatalog[catIndex].favorite === 'evet';
          const mapsUrl = supplierMapsUrl(c);
          return `
          <div class="supplier-cand ${cheaper ? 'cheap' : ''}">
            <div class="supplier-cand-head">
              <div class="supplier-cand-name">${c.name}</div>
              ${catIndex >= 0
                ? `<button class="fav-btn ${isFav ? 'active' : ''}" onclick="toggleSupplierFavorite(${catIndex})" title="${isFav ? 'Favorilerden çıkar' : 'Favorilere ekle'}">${isFav ? '★' : '☆'}</button>`
                : ''}
            </div>
            <div class="supplier-cand-meta">
              ${c.rating ? `<span>⭐ ${c.rating}</span>` : ''}
              <span>📍 ${c.distance_km} km</span>
            </div>
            <div class="supplier-cand-addr">${c.address || ''}</div>
            ${c.phone ? `<a class="supplier-cand-phone" href="tel:${c.phone}">📞 ${c.phone}</a>` : ''}
            ${mapsUrl ? `<a class="supplier-map-link" href="${mapsUrl}" target="_blank" rel="noopener" title="Google Maps adresinde aç">🗺 Konum</a>` : ''}
            <div class="supplier-cand-price">
              <span>₺${c.unit_price_try}/${c.unit}</span>
              <span class="supplier-est">tahmini</span>
              ${cheaper ? `<span class="supplier-save">-%${Math.round((1 - c.unit_price_try / r.current_price) * 100)}</span>` : ''}
            </div>
          </div>`;
        }).join('') : '<p class="supplier-none">Satıcı bulunamadı</p>'}
      </div>
    </div>`).join('');
}

function renderSupplierCatalog() {
  const favOnly = document.getElementById('supplier-fav-only')?.checked;
  const favCount = state.supplierCatalog.filter(r => r.favorite === 'evet').length;
  document.getElementById('supplier-catalog-tag').textContent = `${state.supplierCatalog.length} satıcı · ⭐ ${favCount} favori`;

  const head = document.getElementById('supplier-catalog-head');
  const body = document.getElementById('supplier-catalog-body');
  if (!state.supplierCatalog.length) {
    head.innerHTML = '';
    body.innerHTML = `<tr><td colspan="99" class="empty-cell">Katalog boş — "Araştır & Kaydet" ile veya Veri Yönetimi'nden satıcı ekleyin</td></tr>`;
    return;
  }

  const rows = favOnly ? state.supplierCatalog.filter(r => r.favorite === 'evet') : state.supplierCatalog;
  head.innerHTML = `<tr><th></th><th>Satıcı</th><th>Malzeme</th><th>Fiyat</th><th>Adres</th><th>Telefon</th><th>Puan</th><th>Konum</th><th>İşlem</th></tr>`;
  body.innerHTML = rows.length ? rows.map((row, i) => {
    const realIndex = state.supplierCatalog.indexOf(row);
    const fav = row.favorite === 'evet';
    const mapsUrl = supplierMapsUrl(row);
    const price = row.unit_price_try != null && row.unit_price_try !== '' ? `₺${row.unit_price_try}/${row.unit || ''}` : '—';
    const rating = row.rating != null && row.rating !== '' ? `⭐ ${row.rating}` : '';
    const distance = row.distance_km != null && row.distance_km !== '' ? `· ${row.distance_km} km` : '';
    const source = row.source ? `<span class="supplier-source" title="Kaynak: ${row.source}">${String(row.source).includes('google') ? '🌐' : '📝'}</span>` : '';
    return `
    <tr class="${fav ? 'fav-row' : ''}">
      <td><button class="fav-btn ${fav ? 'active' : ''}" onclick="toggleSupplierFavorite(${realIndex})" title="${fav ? 'Favorilerden çıkar' : 'Favorilere ekle'}">${fav ? '★' : '☆'}</button></td>
      <td class="supplier-cell-name">${source}${escapeHtml(row.name ?? '')}</td>
      <td class="supplier-cell-sku" title="${escapeHtml(row.category ?? '')}">${escapeHtml(row.material_name || row.sku || '')}</td>
      <td class="supplier-cell-price">${price}</td>
      <td class="supplier-cell-trunc" title="${escapeHtml(row.address ?? '')}">${escapeHtml(row.address ?? '')}</td>
      <td class="supplier-cell-trunc" title="${escapeHtml(row.phone ?? '')}">${escapeHtml(row.phone ?? '')}</td>
      <td>${rating} ${distance}</td>
      <td>${mapsUrl ? `<a class="supplier-map-link" href="${mapsUrl}" target="_blank" rel="noopener" title="Google Maps adresinde aç">🗺</a>` : ''}</td>
      <td class="row-actions">
        <button class="btn btn-ghost btn-sm" onclick="openCatalogEdit(${realIndex})">Düzenle</button>
        <button class="btn btn-danger btn-sm" onclick="deleteCatalogRow(${realIndex})">Sil</button>
      </td>
    </tr>`;
  }).join('') : `<tr><td colspan="99" class="empty-cell">Favori satıcı yok</td></tr>`;
}

function supplierMapsUrl(row) {
  const lat = parseFloat(row.lat);
  const lng = parseFloat(row.lng);
  if (lat && lng && !isNaN(lat) && !isNaN(lng)) {
    return `https://www.google.com/maps/search/?api=1&query=${lat},${lng}`;
  }
  const q = encodeURIComponent(row.address || row.name || '');
  return q ? `https://www.google.com/maps/search/?api=1&query=${q}` : null;
}

async function toggleSupplierFavorite(index) {
  try {
    const result = await api(`/api/v1/suppliers/catalog/${index}/favorite`, { method: 'POST' });
    showToast(`${result.name} ${result.favorite === 'evet' ? 'favorilere eklendi' : 'favorilerden çıkarıldı'}`, 'info');
    await loadSuppliersPage();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function researchSelectedSupplier() {
  const custom = document.getElementById('supplier-material-custom')?.value?.trim();
  if (custom) {
    await researchSuppliers(null, custom);
    return;
  }
  const sku = document.getElementById('supplier-material-select').value;
  if (!sku) return showToast('Malzeme seçin veya malzeme adı yazın', 'error');
  await researchSuppliers(sku);
}

async function researchAllSuppliers() {
  await researchSuppliers(null);
}

async function researchSuppliers(sku, name) {
  showLoading('Çevredeki satıcılar araştırılıyor...');
  try {
    const result = await api('/api/v1/suppliers/research', {
      method: 'POST',
      body: JSON.stringify({ sku, name, save: true }),
    });
    state.supplierResults = result.results || [];
    const count = state.supplierResults.reduce((n, r) => n + r.candidates.length, 0);
    showToast(`Araştırma tamamlandı: ${count} satıcı bulundu (${result.source})`, 'success');
    await loadSuppliersPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function openCatalogEdit(index) {
  state.currentDataSection = 'supplier_catalog';
  dataEditIndex = index;
  const section = 'supplier_catalog';
  const template = state.supplierCatalog[index];
  const schema = state.fieldSchemas[section];

  document.getElementById('data-edit-title').textContent = 'Satıcı — Düzenle';
  document.getElementById('data-edit-form').innerHTML = schema
    .map(field => buildFormField(field, template[field.key]))
    .join('');
  document.getElementById('data-edit-modal').classList.add('active');
}

async function deleteCatalogRow(index) {
  if (!confirm('Bu satıcıyı silmek istediğinize emin misiniz?')) return;
  try {
    await api(`/api/v1/data/supplier_catalog/${index}`, { method: 'DELETE' });
    showToast('Satıcı silindi', 'info');
    await loadSuppliersPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

function defaultWeekStart() {
  const now = new Date();
  const diff = (now.getDay() === 0 ? 1 : 8 - now.getDay());
  const d = new Date(now.getFullYear(), now.getMonth(), now.getDate() + diff);
  return todayLocal(d);
}

function fmtDate(iso) {
  const [y, m, d] = iso.split('-');
  return `${d}.${m}.${y}`;
}

function parseDayPrefs(raw) {
  if (!raw) return {};
  if (typeof raw === 'object' && !Array.isArray(raw)) return raw;
  try { return JSON.parse(raw) || {}; } catch { return {}; }
}

function parseOffDays(raw) {
  if (!raw) return [];
  return String(raw).split(',').map(s => parseInt(s.trim(), 10)).filter(n => !isNaN(n));
}

const DAY_NAMES_SHORT = ['Pzt', 'Sal', 'Çar', 'Per', 'Cum', 'Cmt', 'Pzr'];

function initShifts() {
  const input = document.getElementById('shift-week-start');
  if (input && !input.value) input.value = defaultWeekStart();
  document.getElementById('btn-shifts-generate')?.addEventListener('click', generateShiftPlan);
  document.getElementById('btn-shifts-save-prefs')?.addEventListener('click', saveShiftPrefs);
  document.getElementById('btn-shifts-add-staff')?.addEventListener('click', () => openShiftStaffModal(null));
  document.getElementById('btn-shift-staff-cancel')?.addEventListener('click', () => document.getElementById('shift-staff-modal').classList.remove('active'));
  document.getElementById('shift-staff-form')?.addEventListener('submit', saveShiftStaff);
}

async function loadShiftsPage() {
  try {
    const [staff, plan] = await Promise.all([
      api('/api/v1/data/staff'),
      api('/api/v1/shifts/plan'),
    ]);
    state.shiftStaff = staff.rows || [];
    state.shiftPlan = plan;
    renderShiftPrefs();
    renderShiftPlan();
  } catch (e) {
    showToast('Vardiya sayfası yüklenemedi: ' + e.message, 'error');
  }
}

function renderShiftPrefs() {
  const el = document.getElementById('shift-pref-grid');
  if (!el) return;
  document.getElementById('shift-staff-tag').textContent = `${state.shiftStaff.length} personel`;
  if (!state.shiftStaff.length) {
    el.innerHTML = `<p class="supplier-none">Personel yok — Veri Yönetimi > Personel sekmesinden ekleyin.</p>`;
    return;
  }
  el.innerHTML = state.shiftStaff.map((s, idx) => {
    const off = parseOffDays(s.preferred_off_days);
    const dayPrefs = parseDayPrefs(s.day_preferences);
    const dayPrefBtns = DAY_NAMES_SHORT.map((dn, d) => {
      const state = off.includes(d) ? 'off' : (dayPrefs[d] || '');
      return `<button class="daypref-btn ${state}" data-day="${d}" data-idx="${idx}"
        title="Tıkla: nötr → ☀ Sabah → ☾ Akşam → ⛔ İzin → nötr">${dn}</button>`;
    }).join('');
    return `
    <div class="shift-pref-card" data-idx="${idx}">
      <div class="shift-pref-head">
        <strong>${s.name}</strong>
        <div class="shift-pref-head-actions">
          <span class="muted">${s.role || ''}</span>
          <button class="btn btn-ghost btn-sm" onclick="openShiftStaffModal(${idx})" title="İsim / görev düzenle">✏️</button>
          <button class="btn btn-danger btn-sm" onclick="removeShiftStaff('${s.staff_id}')" title="Personeli sil">🗑</button>
        </div>
      </div>
      <div class="shift-pref-row">
        <span class="shift-pref-label">Günlük</span>
        <div class="shift-pref-opt">${dayPrefBtns}</div>
      </div>
      <div class="shift-pref-row">
        <span class="shift-pref-label">İstek</span>
        <textarea class="shift-pref-request" data-idx="${idx}" rows="2"
          placeholder="örn: Çarşamba sabah çalışmak istiyorum">${s.requests || ''}</textarea>
      </div>
    </div>`;
  }).join('');

  el.querySelectorAll('.daypref-btn').forEach(b => b.addEventListener('click', () => {
    const next = b.classList.contains('morning') ? 'evening'
      : b.classList.contains('evening') ? 'off'
      : b.classList.contains('off') ? '' : 'morning';
    b.classList.remove('morning', 'evening', 'off');
    if (next) b.classList.add(next);
  }));
}

function openShiftStaffModal(index) {
  state.shiftStaffEditIndex = index;
  const s = index !== null ? state.shiftStaff[index] : { name: '', role: '' };
  document.getElementById('shift-staff-modal-title').textContent = index !== null ? 'Personel Düzenle' : 'Personel Ekle';
  document.getElementById('shift-staff-form').name.value = s.name || '';
  document.getElementById('shift-staff-form').role.value = s.role || '';
  document.getElementById('shift-staff-modal').classList.add('active');
}

async function saveShiftStaff(e) {
  e.preventDefault();
  const form = e.target;
  const name = form.name.value.trim();
  if (!name) return showToast('Ad Soyad zorunludur', 'error');
  try {
    if (state.shiftStaffEditIndex !== null) {
      const s = state.shiftStaff[state.shiftStaffEditIndex];
      await api('/api/v1/shifts/staff/update', {
        method: 'POST',
        body: JSON.stringify({ staff_id: s.staff_id, name, role: form.role.value }),
      });
    } else {
      await api('/api/v1/shifts/staff/add', {
        method: 'POST',
        body: JSON.stringify({ name, role: form.role.value }),
      });
    }
    document.getElementById('shift-staff-modal').classList.remove('active');
    showToast('Personel kaydedildi', 'success');
    await loadShiftsPage();
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function removeShiftStaff(staffId) {
  const s = state.shiftStaff.find(x => x.staff_id === staffId);
  if (!confirm(`"${s?.name || staffId}" personelini silmek istediğinize emin misiniz? Plan kayıtları da kaldırılır.`)) return;
  try {
    const result = await api('/api/v1/shifts/staff/remove', {
      method: 'POST',
      body: JSON.stringify({ staff_id: staffId }),
    });
    showToast(result.message, 'success');
    await loadShiftsPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function saveShiftPrefs() {
  const cards = [...document.querySelectorAll('.shift-pref-card')];
  if (!cards.length) return showToast('Personel yok', 'error');
  const preferences = cards.map(card => {
    const s = state.shiftStaff[+card.dataset.idx];
    const dayPrefs = {};
    const offDays = [];
    card.querySelectorAll('.daypref-btn').forEach(b => {
      const v = b.classList.contains('morning') ? 'morning'
        : b.classList.contains('evening') ? 'evening'
        : b.classList.contains('off') ? 'off' : '';
      if (v === 'off') offDays.push(+b.dataset.day);
      else if (v) dayPrefs[b.dataset.day] = v;
    });
    const requests = card.querySelector('.shift-pref-request')?.value?.trim() || '';
    return {
      staff_id: s.staff_id,
      preferred_off_days: offDays.join(','),
      day_preferences: JSON.stringify(dayPrefs),
      requests,
    };
  });
  try {
    const result = await api('/api/v1/shifts/staff/preferences', {
      method: 'POST',
      body: JSON.stringify({ preferences }),
    });
    showToast(result.message, 'success');
    await loadShiftsPage();
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function generateShiftPlan() {
  const week_start = document.getElementById('shift-week-start').value || null;
  const min_per_shift = parseInt(document.getElementById('shift-min-per-shift').value || '2', 10);
  showLoading('Vardiya planı hesaplanıyor...');
  try {
    const result = await api('/api/v1/shifts/generate', {
      method: 'POST',
      body: JSON.stringify({ week_start, min_per_shift }),
    });
    state.shiftPlan = result;
    renderShiftPlan();
    showToast('Vardiya planı oluşturuldu', 'success');
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function cycleShiftCell(staffId, date, shift) {
  const next = shift === 'morning' ? 'evening' : shift === 'evening' ? null : 'morning';
  try {
    const result = await api('/api/v1/shifts/plan/edit', {
      method: 'POST',
      body: JSON.stringify({ date, staff_id: staffId, shift: next }),
    });
    state.shiftPlan = result;
    renderShiftPlan();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

function renderShiftPlan() {
  const plan = state.shiftPlan;
  const empty = `
    <div class="empty-state" style="margin-top:16px">
      <span class="empty-icon">🗓</span>
      <p>Henüz vardiya planı yok</p>
      <span class="empty-hint">Tercihleri kaydedip "Planı Oluştur"a tıklayın</span>
    </div>`;

  document.getElementById('shifts-week-tag').textContent = plan && plan.days && plan.days.length ? `${fmtDate(plan.week_start)} – ${fmtDate(plan.week_end)}` : '';
  document.getElementById('shifts-matrix-tag').textContent = '';
  document.getElementById('shifts-summary-tag').textContent = '';

  if (!plan || !plan.days || !plan.days.length) {
    document.getElementById('shift-warnings').innerHTML = empty;
    document.getElementById('shifts-matrix-head').innerHTML = '';
    document.getElementById('shifts-matrix-body').innerHTML = '';
    document.getElementById('shift-summary').innerHTML = '';
    document.getElementById('shift-day-tabs').innerHTML = '';
    document.getElementById('shift-day-edit-list').innerHTML = '';
    document.getElementById('shift-day-edit-tag').textContent = '';
    return;
  }

  document.getElementById('shifts-matrix-tag').textContent = `${plan.summary.length} personel · ${plan.plan.length} vardiya · tıklayarak düzenleyin`;
  document.getElementById('shift-warnings').innerHTML = plan.warnings.length
    ? `<div class="shift-warning"><strong>⚠️ Yetersiz personel:</strong><ul>${plan.warnings.map(w => `<li>${w}</li>`).join('')}</ul></div>`
    : `<div class="shift-ok">✅ Tüm vardiyalar minimum personel ile karşılanıyor</div>`;

  renderShiftMatrix(plan);
  renderShiftSummary(plan);
  renderShiftDayEditor(plan);
}

function renderShiftMatrix(plan) {
  const head = document.getElementById('shifts-matrix-head');
  const body = document.getElementById('shifts-matrix-body');
  head.innerHTML = `<tr><th>Personel</th>${plan.days.map(d =>
    `<th>${d.day_name}<br><small class="muted">${fmtDate(d.date)}</small></th>`).join('')}<th>☀ Sabah</th><th>☾ Akşam</th></tr>`;

  const lookup = {};
  plan.plan.forEach(p => { lookup[`${p.staff_id}_${p.weekday}`] = p; });

  body.innerHTML = plan.summary.map(s => {
    const cells = plan.days.map(d => {
      const entry = lookup[`${s.staff_id}_${d.weekday}`];
      const off = s.off_days.includes(d.day_name);
      if (!entry) {
        return `<td class="shift-cell"><button class="shift-cell-btn off" onclick="cycleShiftCell('${s.staff_id}','${d.date}',null)" title="Tıkla: Sabah ata">${off ? 'İzin' : '+'}</button></td>`;
      }
      const isMorning = entry.shift === 'morning';
      return `<td class="shift-cell"><button class="shift-cell-btn ${entry.shift}" onclick="cycleShiftCell('${s.staff_id}','${d.date}','${entry.shift}')" title="Tıkla: ${isMorning ? 'Akşam yap' : 'İzin ver'}">${entry.icon} ${isMorning ? 'Sabah' : 'Akşam'}</button></td>`;
    }).join('');
    return `<tr>
      <td><strong>${s.name}</strong><br><small class="muted">${s.role || ''}</small></td>
      ${cells}
      <td class="shift-count">☀ ${s.morning}</td>
      <td class="shift-count">☾ ${s.evening}</td>
    </tr>`;
  }).join('');
}

function renderShiftSummary(plan) {
  const el = document.getElementById('shift-summary');
  const totalImb = plan.summary.reduce((n, s) => n + s.imbalance, 0);
  document.getElementById('shifts-summary-tag').textContent = `${plan.summary.length} personel · toplam dengesizlik ${totalImb}`;
  el.innerHTML = plan.summary.map(s => {
    let badge;
    let badgeCls = 'ok';
    if (s.imbalance <= 1) badge = '⚖ Dengeli';
    else { badge = `Dengesizlik: ${s.imbalance}`; badgeCls = 'warn'; }
    const pctM = s.working_days ? Math.round(s.morning / s.working_days * 100) : 0;
    const pctE = s.working_days ? Math.round(s.evening / s.working_days * 100) : 0;
    const dayPrefs = s.day_preferences || {};
    const dayPrefText = Object.entries(dayPrefs)
      .map(([d, v]) => `${DAY_NAMES_SHORT[d]} ${v === 'morning' ? '☀' : '☾'}`).join(', ');
    return `
    <div class="shift-person">
      <div class="shift-person-head">
        <strong>${s.name}</strong>
        <span class="shift-person-role">${s.role || ''}</span>
      </div>
      <div class="shift-person-meta">${s.working_days} gün · İzin: ${s.off_days.length ? s.off_days.join(', ') : 'yok'}${dayPrefText ? ` · İstek: ${dayPrefText}` : ''}</div>
      <div class="shift-person-bar">
        <span class="seg-morning" style="width:${pctM}%"></span>
        <span class="seg-evening" style="width:${pctE}%"></span>
      </div>
      <div class="shift-person-bottom">
        <span>☀ ${s.morning} sabah · ☾ ${s.evening} akşam</span>
        <span class="shift-badge ${badgeCls}">${badge}</span>
      </div>
      ${s.requests ? `<div class="shift-person-note">📝 ${s.requests}</div>` : ''}
    </div>`;
  }).join('');
}

function renderShiftDayEditor(plan) {
  const tabsEl = document.getElementById('shift-day-tabs');
  const listEl = document.getElementById('shift-day-edit-list');
  if (!tabsEl || !listEl) return;

  const min = plan.min_per_shift;
  if (state.shiftEditDay >= plan.days.length) state.shiftEditDay = 0;

  tabsEl.innerHTML = plan.days.map((d, i) => {
    const entries = plan.plan.filter(p => p.weekday === i);
    const under = ['morning', 'evening'].some(k => entries.filter(p => p.shift === k).length < min);
    return `<button class="shift-day-tab ${state.shiftEditDay === i ? 'active' : ''}" data-day="${i}">
      ${d.day_name} <small>${fmtDate(d.date)}</small>${under ? ' <span class="dot-warn">⚠</span>' : ''}
    </button>`;
  }).join('');
  tabsEl.querySelectorAll('.shift-day-tab').forEach(b => b.addEventListener('click', () => {
    state.shiftEditDay = +b.dataset.day;
    renderShiftDayEditor(plan);
  }));

  const d = plan.days[state.shiftEditDay];
  const entries = plan.plan.filter(p => p.weekday === state.shiftEditDay);
  const lookup = {};
  entries.forEach(p => { lookup[p.staff_id] = p; });
  const morning = entries.filter(p => p.shift === 'morning').length;
  const evening = entries.filter(p => p.shift === 'evening').length;
  document.getElementById('shift-day-edit-tag').textContent =
    `${d.day_name} · ☀ Sabah ${morning}/${min} · ☾ Akşam ${evening}/${min}`;

  listEl.innerHTML = plan.summary.map(s => {
    const entry = lookup[s.staff_id];
    const cur = entry ? entry.shift : null;
    const stateBtn = (val, label, cls) => {
      const active = cur === val ? 'active' : (val === null && cur === null ? 'active' : '');
      const arg = val === null ? 'null' : `'${val}'`;
      return `<button class="shift-state-btn ${cls} ${active}" onclick="setDayShift('${s.staff_id}', ${arg})">${label}</button>`;
    };
    return `
    <div class="shift-day-edit-row">
      <div class="shift-day-edit-name"><strong>${s.name}</strong> <span class="muted">${s.role || ''}</span></div>
      <div class="shift-day-edit-btns">
        ${stateBtn('morning', '☀ Sabah', 'morning')}
        ${stateBtn('evening', '☾ Akşam', 'evening')}
        ${stateBtn(null, '⛔ İzin', 'off')}
      </div>
    </div>`;
  }).join('');
}

async function setDayShift(staffId, shift) {
  const plan = state.shiftPlan;
  if (!plan || !plan.days) return;
  const date = plan.days[state.shiftEditDay].date;
  try {
    const result = await api('/api/v1/shifts/plan/edit', {
      method: 'POST',
      body: JSON.stringify({ date, staff_id: staffId, shift }),
    });
    state.shiftPlan = result;
    renderShiftPlan();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function api(path, options = {}) {
  const res = await fetch(`${API}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || 'API hatası');
  }
  return res.json();
}

async function loadAll() {
  try {
    const [stats, findings, actions, digests] = await Promise.all([
      api('/api/v1/stats'),
      api('/api/v1/findings'),
      api('/api/v1/actions'),
      api('/api/v1/digests'),
    ]);
    state = { ...state, stats, findings: findings.findings, actions: actions.actions, digests: digests.digests };
    renderAll();
  } catch (e) {
    document.getElementById('system-status').innerHTML = '<span class="status-dot"></span><span>Bağlantı Hatası — python main.py çalıştırın</span>';
  }
}

function renderAll() {
  renderKPIs();
  renderChecklist();
  renderAgentMini();
  renderAgentGrid();
  renderFindings();
  renderMutfak();
  renderActions();
  renderDigests();
  renderDigestPreview();
  renderActivity();
  updateBadges();
}

function renderChecklist() {
  const panel = document.getElementById('onboarding-checklist');
  if (localStorage.getItem('checklist_hidden') === '1') {
    panel.style.display = 'none';
    return;
  }

  const s = state.stats;
  if (!s) return;

  const steps = [
    { id: 'data', done: s.data?.has_data, label: 'Operasyon verilerini girin', action: 'Veri Yönetimi', page: 'data' },
    { id: 'agents', done: s.findings_count > 0 || s.digests_total > 0, label: 'Agent\'ları çalıştırın', action: 'Agentları Çalıştır', page: 'agents' },
    { id: 'findings', done: s.findings_count >= 6 || s.digests_total > 0, label: '6 bulgu toplayın', action: 'Bulgular', page: 'findings' },
    { id: 'digest', done: s.digests_total > 0, label: 'Sabah özetini inceleyin', action: 'Özetler', page: 'digests' },
    { id: 'action', done: s.actions_approved > 0, label: 'Aksiyonları onaylayın', action: 'Aksiyonlar', page: 'actions' },
  ];

  const allDone = steps.every(st => st.done);
  if (allDone) {
    panel.style.display = 'none';
    return;
  }

  document.getElementById('checklist-steps').innerHTML = steps.map(st => `
    <div class="checklist-item ${st.done ? 'done' : ''}">
      <span class="checklist-check">${st.done ? '✓' : '○'}</span>
      <span class="checklist-label">${st.label}</span>
      ${!st.done ? `<button class="btn btn-sm btn-ghost checklist-btn" onclick="navigateTo('${st.page}')">${st.action} →</button>` : ''}
    </div>
  `).join('');
}

function renderKPIs() {
  const s = state.stats;
  if (!s) return;
  document.getElementById('kpi-findings').textContent = `${s.findings_count}/6`;
  document.getElementById('kpi-pending').textContent = s.actions_pending;
  document.getElementById('kpi-digests').textContent = s.digests_total;
  document.getElementById('kpi-savings').textContent = s.total_savings_pct ? `%${s.total_savings_pct}` : '%0';
  document.getElementById('findings-progress').style.width = `${(s.findings_count / 4) * 100}%`;

  const triggerBtn = document.getElementById('btn-trigger-digest');
  triggerBtn.disabled = s.findings_count < 4;
  document.getElementById('findings-count-label').textContent = `${s.findings_count} bulgu`;
  document.getElementById('findings-needed-label').textContent =
    s.findings_needed > 0 ? `${s.findings_needed} bulguya daha ihtiyaç var` : 'Özet oluşturmaya hazır!';
}

function renderAgentMini() {
  const container = document.getElementById('agent-cards-mini');
  const agents = state.stats?.agents || {};
  container.innerHTML = Object.entries(agents).map(([id, a]) => `
    <div class="agent-mini ${a.active ? 'active' : ''}">
      <div class="agent-mini-icon" style="background: ${a.color}22">${a.icon}</div>
      <div class="agent-mini-info">
        <h4>${a.name}</h4>
        <span>${a.findings_count} bulgu</span>
      </div>
      <div class="agent-mini-status ${a.active ? 'active' : ''}"></div>
    </div>
  `).join('');
}

function renderAgentGrid() {
  const container = document.getElementById('agents-grid');
  const agents = state.stats?.agents || {};
  container.innerHTML = Object.entries(agents).map(([id, a]) => `
    <div class="agent-card" style="--agent-color: ${a.color}">
      <div class="agent-card-header">
        <div class="agent-card-icon" style="background: ${a.color}22">${a.icon}</div>
        <div class="agent-card-status ${a.active ? 'active' : 'idle'}">
          ${a.active ? '● Aktif' : '○ Beklemede'}
        </div>
      </div>
      <h3>${a.name}</h3>
      <p>${a.desc}</p>
      <div class="agent-card-stats">
        <div class="agent-stat">
          <span class="agent-stat-value">${a.findings_count}</span>
          <span class="agent-stat-label">Bulgu</span>
        </div>
        <div class="agent-stat">
          <span class="agent-stat-value">${a.last_scan ? formatTime(a.last_scan) : '—'}</span>
          <span class="agent-stat-label">Son Tarama</span>
        </div>
      </div>
      <button class="btn btn-ghost" onclick="runAgent('${id}')">
        <span class="btn-icon">${a.icon}</span> Agent'ı Çalıştır
      </button>
    </div>
  `).join('');
}

const FINDING_WEEKDAYS = ['Pazar', 'Pazartesi', 'Salı', 'Çarşamba', 'Perşembe', 'Cuma', 'Cumartesi'];

function findingEvidence(f, evKey) {
  return (f.evidence || []).find(e => e.field === evKey);
}

function renderKitchenFindings(list, rosters) {
  const totalGap = list.reduce((s, f) => s + (f.estimated_impact?.value || 0), 0);
  const riskDays = [...new Set(list.map(f => f.payload?.date || f.recommended_actions?.[0]?.date))].length;

  const header = `
    <div class="kf-summary">
      <div class="kf-summary-block">
        <span class="kf-summary-big destek">${totalGap}</span>
        <span class="kf-summary-label">toplam eksik personel</span>
      </div>
      <div class="kf-summary-block">
        <span class="kf-summary-big">${riskDays}</span>
        <span class="kf-summary-label">sıkışık gün</span>
      </div>
      <div class="kf-summary-block">
        <span class="kf-summary-big">${'%' + Math.round(list[0].confidence * 100)}</span>
        <span class="kf-summary-label">model güveni</span>
      </div>
      <div class="kf-summary-note">Akış: <strong>ürün siparişleri × ürün servis süreleri → toplam iş yükü → saatlik yoğunluk → verimlilik → gerekli personel</strong>. Planlanan personel yoğun saatteki gerekli sayının altında kalıyorsa bulgu üretilir; tahmini servis süresi hedefi aşıyorsa servis uyarısı eklenir. Ürün servis süreleri ve verimlilik/ayarlar <em>Veri Yönetimi</em>'nden düzenlenebilir.</div>
    </div>`;

  const cards = list.map(f => {
    const p = f.payload || {};
    const date = p.date || f.recommended_actions?.[0]?.date || '';
    const dt = date ? new Date(date + 'T12:00:00') : null;
    const weekday = dt ? FINDING_WEEKDAYS[dt.getDay()] : '';
    const [datePart] = date.split('T');

    const ev = key => findingEvidence(f, key);
    const planned = p.planned_staff ?? ev('Planlanan personel')?.value ?? 0;
    const needed = p.needed_staff ?? ev('Gerekli personel')?.value ?? 0;
    const gap = p.staffing_gap ?? (needed - planned);
    const openHours = p.open_hours ?? ev('Açık saat')?.value;
    const workload = p.total_workload_min ?? ev('İş yükü (ürün bazlı)')?.value;
    const busiestHour = p.busiest_hour ?? (ev('En yoğun saat')?.value || '').replace(':00', '');
    const busiestProduct = p.busiest_product ?? ev('En yoğun ürün')?.value;
    const estService = p.estimated_service_min ?? ev('Tahmini servis')?.value;
    const targetService = p.target_service_min ?? ev('Hedef servis')?.value;
    const efficiency = p.efficiency ?? ev('Verimlilik')?.value;
    const totalOrders = p.total_orders;
    const avgTotal = p.avg_total_time_min;
    const shifts = p.shifts || [];
    const effPct = efficiency != null ? Math.round(efficiency * 100) : null;

    const statusKey = p.status || (gap >= 1 ? 'PERSONEL_YETERSIZ' : gap < 0 ? 'FAZLA_KADRO' : 'YETERLI');
    const statusChip = statusKey === 'PERSONEL_YETERSIZ'
      ? '<span class="kf-risk bad">🔴 Yetersiz</span>'
      : statusKey === 'FAZLA_KADRO'
        ? '<span class="kf-risk mid">🟡 Fazla kadro</span>'
        : '<span class="kf-risk ok">🟢 Yeterli</span>';
    const serviceOk = !(estService != null && targetService != null && estService > targetService);

    const staffPct = needed > 0 ? Math.min(100, Math.round((planned / needed) * 100)) : 100;
    const action = f.recommended_actions?.[0];

    const effHours = (p.shift_hours || `${p.open_time} - ${p.close_time}`).replace('  ', ' ');

    const formulaRaw = workload != null && effPct ? workload / (openHours * 60 * (efficiency || 1)) : null;
    const formulaText = formulaRaw != null ? formulaRaw.toFixed(2).replace('.', ',') : '—';
    const avgText = avgTotal != null ? avgTotal.toFixed(1).replace('.', ',') : '—';
    const productText = (p.product_load || []).map(x => `${x.name} ${x.quantity ?? '—'} adet · ${x.workload_min != null ? x.workload_min.toFixed(0) : '—'} dk`).join(' · ');

    const roster = rosters && rosters[datePart];
    const rosterTotal = roster ? roster.morning.length + roster.evening.length : 0;
    const chip = w => `<span class="kf-chip"><span class="kf-chip-name">${w.name}</span><em>${w.role || ''}</em></span>`;
    const rosterBox = roster
      ? `
        <div class="kf-roster">
          <div class="kf-roster-head">
            <span class="kf-roster-title">👥 O gün vardiyada kimler var</span>
            <span class="kf-roster-count">${rosterTotal} kişi planlı</span>
          </div>
          <div class="kf-roster-groups">
            <div class="kf-roster-group">
              <span class="kf-roster-shift morning">☀ Sabah</span>
              <div class="kf-roster-chips">${roster.morning.length ? roster.morning.map(chip).join('') : '<span class="kf-roster-empty">—</span>'}</div>
            </div>
            <div class="kf-roster-group">
              <span class="kf-roster-shift evening">☾ Akşam</span>
              <div class="kf-roster-chips">${roster.evening.length ? roster.evening.map(chip).join('') : '<span class="kf-roster-empty">—</span>'}</div>
            </div>
          </div>
        </div>`
      : `
        <div class="kf-roster kf-roster-emptybox">
          <span class="kf-roster-title">👥 O gün için vardiya kaydı yok</span>
          <span class="kf-roster-empty">Vardiya Planı sayfasından oluşturabilirsiniz →</span>
          <button class="btn btn-ghost btn-sm" onclick="navigateTo('shifts')">Vardiya Planına Git</button>
        </div>`;

    const shiftRows = shifts.length ? shifts.map(sh => {
      const sg = sh.needed - sh.planned;
      const cls = sg >= 1 ? 'bad' : sg < 0 ? 'mid' : 'ok';
      const lbl = sg >= 1 ? `🔴 ${sg} eksik` : sg < 0 ? `🟡 ${-sg} fazla` : '🟢 yeterli';
      const act = sh.shift === p.shift ? ' class="kf-shift-line-active"' : '';
      return `<div class="kf-shift-line ${cls}"${act}>
        <span class="kf-shift-name">${sh.label}</span>
        <span class="kf-shift-hours">${sh.hours_text}</span>
        <span class="kf-shift-wl">${sh.workload_min} dk</span>
        <span class="kf-shift-staff">${sh.planned} planlı / ${sh.needed} gerekli</span>
        <span class="kf-shift-gap">${lbl}</span>
      </div>`;
    }).join('') : `
      <div class="kf-shift-line bad">
        <span class="kf-shift-name">${p.shift_label || 'Gün geneli'}</span>
        <span class="kf-shift-hours">${effHours}</span>
        <span class="kf-shift-wl">${workload != null ? workload + ' dk' : '—'}</span>
        <span class="kf-shift-staff">${planned} planlı / ${needed} gerekli</span>
        <span class="kf-shift-gap">${gap >= 1 ? `🔴 ${gap} eksik` : gap < 0 ? `🟡 ${-gap} fazla` : '🟢 yeterli'}</span>
      </div>`;

    return `
      <div class="kf-card" data-station="${f.root_entity?.id || ''}" data-date="${datePart}" data-planned="${planned ?? ''}" data-hours="${openHours ?? ''}">
        <div class="kf-head">
          <div class="kf-station">
            <span class="kf-icon">👨‍🍳</span>
            <div class="kf-station-meta">
              <h3>${f.root_entity?.name || 'İstasyon'}</h3>
              <span class="kf-datechip">📅 ${datePart}${weekday ? ' · ' + weekday : ''}</span>
            </div>
          </div>
          <div class="kf-head-actions">
            ${statusChip}
            <div class="kf-conf">%${Math.round(f.confidence * 100)}</div>
            <button class="btn btn-ghost btn-sm kf-edit-btn" title="Formül girdilerini düzenle" onclick="startKitchenEdit(this)">✏️ Düzenle</button>
            <button class="btn btn-ghost btn-sm kf-close-edit" title="Düzenlemeyi kapat" onclick="cancelKitchenEdit()" hidden>✕</button>
          </div>
        </div>

        <div class="kf-shift-head">
          <span class="kf-shift-label">${p.shift_label || 'Vardiya'}</span>
          <span class="kf-shift-range">${effHours}</span>
          <span class="kf-shift-open">açık ${openHours ?? '—'} sa</span>
        </div>

        <div class="kf-formula">
          <span class="kf-formula-title">🧮 İş yüküyle personel hesabı</span>
          <div class="kf-formula-line">
            <span class="kf-formula-step">${totalOrders ?? '—'} ürün siparişi · ${avgText} dk ort. süre → ${workload != null ? workload.toFixed(0).replace('.', ',') : '—'} dk iş yükü</span>
          </div>
          <div class="kf-formula-line">
            <span class="kf-formula-step">${workload != null ? workload.toFixed(0).replace('.', ',') : '—'} dk ÷ (${openHours ?? '—'} sa × 60 × %${effPct ?? '—'})</span>
            <span class="kf-formula-op">=</span>
            <span class="kf-formula-mid">${formulaText} personel gerekir</span>
            <span class="kf-formula-op">→ yuvarlayınca</span>
            <span class="kf-formula-out ${gap > 0 ? 'short' : 'ok'}">${needed ?? '—'} kişi</span>
          </div>
          <div class="kf-formula-line">
            <span class="kf-formula-step">En yoğun saat <strong>${busiestHour != null ? busiestHour + ':00' : '—'}</strong> (${busiestProduct || '—'}) darboğazı</span>
            <span class="kf-formula-op">→</span>
            <span class="kf-formula-out ${gap > 0 ? 'short' : 'ok'}">${gap > 0 ? `${gap} kişi eksik` : 'yeterli'}</span>
          </div>
          ${productText ? `<div class="kf-formula-note">İş yükü dağılımı: ${productText} …</div>` : ''}
        </div>

        <div class="kf-gapbox ${gap > 0 ? 'short' : 'ok'}">
          <div class="kf-gap-num">${gap > 0 ? `${gap} personel eksik` : 'Personel tam'}</div>
          <div class="kf-gap-sub">${gap > 0 ? 'yoğun saatteki darboğaz planın üzerinde' : 'planda yeterli kişi var'} · ${planned} planlı, ${needed} gerekli</div>
          <div class="kf-bar">
            <div class="kf-bar-fill ${gap > 0 ? 'short' : 'ok'}" style="width:${staffPct}%"></div>
          </div>
          <div class="kf-bar-scale"><span>${planned} planlı</span><span>${needed} gerekli</span></div>
        </div>

        <div class="kf-metrics">
          <div class="kf-metric"><span class="kf-metric-v">${totalOrders ?? '—'}</span><span class="kf-metric-l">ürün siparişi</span></div>
          <div class="kf-metric"><span class="kf-metric-v">${workload != null ? workload.toFixed(0).replace('.', ',') : '—'} dk</span><span class="kf-metric-l">iş yükü</span></div>
          <div class="kf-metric"><span class="kf-metric-v">${busiestHour != null ? busiestHour + ':00' : '—'}</span><span class="kf-metric-l">en yoğun saat</span></div>
          <div class="kf-metric"><span class="kf-metric-v">${busiestProduct || '—'}</span><span class="kf-metric-l">en yoğun ürün</span></div>
          <div class="kf-metric"><span class="kf-metric-v">%${effPct ?? '—'}</span><span class="kf-metric-l">verimlilik</span></div>
          <div class="kf-metric ${!serviceOk ? 'warn' : ''}"><span class="kf-metric-v">⏱ ${estService ?? '—'} dk</span><span class="kf-metric-l">tahmini servis · hedef ${targetService ?? '—'} dk</span></div>
        </div>

        ${shifts.length || !p.shift ? `<div class="kf-shifts"><span class="kf-shift-title">Vardiya bazlı karşılaştırma</span>${shiftRows}</div>` : ''}

        ${rosterBox}

        ${action ? `
        <div class="kf-action">
          <span class="kf-action-icon">✅</span>
          <div class="kf-action-body">
            <span class="kf-action-title">Önerilen aksiyon</span>
            <span class="kf-action-text">${action.text || ''}</span>
          </div>
          <span class="kf-action-chip">🧑‍🍳 +${action.add_staff ?? ''} destek personeli</span>
        </div>` : ''}
      </div>`;
  }).join('');

  return header + cards;
}

function renderFindings() {
  const container = document.getElementById('findings-grid');
  if (!state.findings.length) {
    container.innerHTML = `
      <div class="empty-state" style="grid-column: 1/-1">
        <span class="empty-icon">◉</span>
        <p>Henüz bulgu yok</p>
        <span class="empty-hint">Önce Veri Yönetimi'nden veri girin, ardından agent'ları çalıştırın</span>
        <button class="btn btn-primary btn-sm" style="margin-top:12px" onclick="navigateTo('data')">Veri Yönetimine Git</button>
      </div>`;
    return;
  }

  container.innerHTML = state.findings.map(f => {
    const cat = CATEGORY_LABELS[f.category] || { label: f.category, color: '#64748b' };
    const evidence = (f.evidence || []).map(e => {
      const key = Object.keys(e).find(k => !['value', 'unit', 'currency'].includes(k)) || 'field';
      const label = e[key] || e.field || key;
      const val = e.value !== undefined ? `${e.value}${e.unit ? ' ' + e.unit : ''}${e.currency ? ' ' + e.currency : ''}` : JSON.stringify(e);
      return `<div class="evidence-row"><span>${label}</span><span>${val}</span></div>`;
    }).join('');

    const impact = f.estimated_impact;
    const impactText = impact ? `${impact.metric?.replace(/_/g, ' ') || 'Etki'}: ${impact.value}${impact.unit ? ' ' + impact.unit : ''}${impact.currency ? ' ' + impact.currency : ''}` : '';

    return `
      <div class="finding-card">
        <div class="finding-header">
          <div class="finding-agent-icon" style="background: ${f.agent_color}22">${f.agent_icon}</div>
          <div class="finding-meta">
            <h3>${f.agent_name}</h3>
            <span>${formatDate(f.created_at)}</span>
          </div>
          <div class="finding-confidence">${Math.round(f.confidence * 100)}%</div>
        </div>
        <div class="finding-category" style="background: ${cat.color}22; color: ${cat.color}">${cat.label}</div>
        <div class="finding-entity">${f.root_entity?.name || f.root_entity?.id || '—'}</div>
        <div class="finding-evidence">${evidence}</div>
        ${impactText ? `<div class="finding-impact">⚠ ${impactText}</div>` : ''}
      </div>`;
  }).join('');
}

async function startKitchenEdit(btn) {
  const card = btn.closest('.kf-card');
  const formula = card.querySelector('.kf-formula');
  if (!formula || formula.classList.contains('kf-formula-edit')) return;
  const planned = card.dataset.planned, hours = card.dataset.hours;
  formula.classList.add('kf-formula-edit');
  formula.innerHTML = `
    <span class="kf-formula-title">✏️ Personel planını düzenle</span>
    <div class="kf-edit-grid">
      <label class="form-field">
        <span>Planlanan personel (gün)</span>
        <input type="number" step="1" min="0" value="${planned}" data-k="planned_staff">
      </label>
      <label class="form-field">
        <span>Açık saat (günde)</span>
        <input type="number" step="0.5" min="0.5" value="${hours}" data-k="open_hours">
      </label>
    </div>
    <div class="kf-edit-actions">
      <button class="btn btn-primary btn-sm" onclick="saveKitchenEdit(this.closest('.kf-card'))">💾 Kaydet ve Hesapla</button>
      <button class="btn btn-ghost btn-sm" onclick="cancelKitchenEdit()">İptal</button>
    </div>`;
  btn.disabled = true;
  const closeBtn = card.querySelector('.kf-close-edit');
  if (closeBtn) closeBtn.hidden = false;
}

function cancelKitchenEdit() {
  renderMutfak(true);
}

document.addEventListener('keydown', function (e) {
  if (e.key === 'Escape' && document.querySelector('.kf-formula-edit')) {
    cancelKitchenEdit();
  }
});

async function saveKitchenEdit(card) {
  const stationId = card.dataset.station;
  const date = card.dataset.date;
  const updates = {};
  card.querySelectorAll('[data-k]').forEach(inp => {
    const v = parseFloat(inp.value);
    if (!isNaN(v) && v >= 0) updates[inp.dataset.k] = v;
  });
  try {
    showLoading('Kaydediliyor ve yeniden hesaplanıyor...');
    const res = await api('/api/v1/data/station_schedule');
    const rows = res.rows || [];
    const idx = rows.findIndex(r => r.station_id === stationId && String(r.date).split('T')[0] === date);
    if (idx === -1) throw new Error('Bu istasyon-gün kaydı bulunamadı');
    const row = { ...rows[idx], ...updates };
    await api(`/api/v1/data/station_schedule/${idx}`, { method: 'PUT', body: JSON.stringify({ row }) });
    await api('/api/v1/findings/agent/mutfak_agent', { method: 'DELETE' });
    await api('/api/v1/agents/run/mutfak_agent', { method: 'POST' });
    await loadAll();
    await renderMutfak(true);
    showToast('Girdiler kaydedildi ve bulgular yeniden hesaplandı', 'success');
  } catch (e) {
    showToast('Kaydedilemedi: ' + e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function renderMutfak(force) {
  const container = document.getElementById('kitchen-grid');
  const list = state.findings.filter(f => f.source_agent === 'mutfak_agent');
  const countLabel = document.getElementById('mutfak-count-label');
  const badge = document.getElementById('mutfak-badge');
  const bannerEl = document.getElementById('kf-data-warning');

  if (badge) badge.textContent = list.length;
  if (countLabel) {
    const gap = list.reduce((s, f) => s + (f.estimated_impact?.value || 0), 0);
    countLabel.textContent = list.length ? `${list.length} riskli gün · ${gap} eksik personel` : '0 riskli gün';
  }

  if (!force && document.querySelector('.kf-formula-edit')) return;

  let health = { warnings: [] };
  try {
    health = await api('/api/v1/staffing/health');
  } catch (e) { /* yok say */ }

  if (bannerEl) {
    bannerEl.innerHTML = health.warnings && health.warnings.length
      ? `<div class="kf-warn-banner">⚠️ ${health.warnings.map(w => `<span>${w}</span>`).join('')}</div>`
      : '';
  }

  if (!list.length) {
    container.innerHTML = `
      <div class="empty-state" style="grid-column: 1/-1">
        <span class="empty-icon">👨‍🍳</span>
        <p>Henüz mutfak bulgusu yok</p>
        <span class="empty-hint">Ürün servis süreleri, saatlik siparişler ve planlanan personel ile iş yükü hesaplanır; yoğun saatteki darboğaz personel planının altında kalıyorsa bulgu üretilir — şu an planda eksik yok. "Agent'ı Çalıştır" butonu taranmayı başlatır.</span>
        <button class="btn btn-primary btn-sm" style="margin-top:12px" onclick="runMutfakAgent()">👨‍🍳 Agent'ı Çalıştır</button>
      </div>`;
    return;
  }

  let rosters = {};
  try {
    const plan = await api('/api/v1/shifts/plan');
    (plan.plan || []).forEach(r => {
      const d = String(r.date || '').split('T')[0];
      if (!d) return;
      rosters[d] = rosters[d] || { morning: [], evening: [] };
      const key = r.shift === 'morning' ? 'morning' : 'evening';
      rosters[d][key].push({ name: r.name, role: r.role });
    });
  } catch (e) {
    rosters = {};
  }

  container.innerHTML = renderKitchenFindings(list, rosters);
}

async function runMutfakAgent() {
  showLoading('Mutfak Agent çalışıyor...');
  try {
    const result = await api('/api/v1/agents/run/mutfak_agent', { method: 'POST' });
    showToast(result.message, 'success');
    await loadAll();
    renderMutfak();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

function renderActions() {
  const container = document.getElementById('actions-list');
  document.getElementById('actions-count-label').textContent = `${state.actions.length} aksiyon`;
  if (!state.actions.length) {
    container.innerHTML = `
      <div class="empty-state">
        <span class="empty-icon">▣</span>
        <p>Henüz aksiyon yok</p>
        <span class="empty-hint">6 bulgu toplandığında sabah özeti ve aksiyonlar otomatik oluşturulur</span>
      </div>`;
    return;
  }

  container.innerHTML = state.actions.map(a => {
    const statusClass = a.status === 'BEKLEMEDE' ? 'pending' : a.status === 'ONAYLANDI' ? 'approved' : 'rejected';
    const statusLabel = a.status === 'BEKLEMEDE' ? 'Bekliyor' : a.status === 'ONAYLANDI' ? 'Onaylandı' : 'Reddedildi';
    const icon = a.status === 'BEKLEMEDE' ? '⏳' : a.status === 'ONAYLANDI' ? '✅' : '❌';

    const buttons = a.status === 'BEKLEMEDE' ? `
      <div class="action-buttons">
        <button class="btn btn-success btn-sm" onclick="approveAction('${a.action_id}', true)">Onayla</button>
        <button class="btn btn-danger btn-sm" onclick="approveAction('${a.action_id}', false)">Reddet</button>
      </div>` : '';

    return `
      <div class="action-card ${statusClass}">
        <div class="action-icon">${icon}</div>
        <div class="action-content">
          <h3>${a.action_id}</h3>
          <p>${a.description}</p>
        </div>
        <div class="action-status ${statusClass}">${statusLabel}</div>
        ${buttons}
      </div>`;
  }).join('');
}

function renderDigests() {
  const listContainer = document.getElementById('digests-list');
  document.getElementById('digests-count-label').textContent = `${state.digests.length} özet`;
  if (!state.digests.length) {
    listContainer.innerHTML = `<div class="empty-state"><p>Henüz özet yok</p></div>`;
    return;
  }

  listContainer.innerHTML = state.digests.map((d, i) => `
    <div class="digest-item ${i === 0 ? 'selected' : ''}" onclick="selectDigest('${d.digest_id}', this)">
      <h4>☀ Sabah Özeti</h4>
      <span>${formatDate(d.created_at)} · ${d.findings_count} bulgu</span>
    </div>
  `).join('');

  if (state.digests.length) selectDigest(state.digests[0].digest_id);
}

async function selectDigest(digestId, el) {
  document.querySelectorAll('.digest-item').forEach(d => d.classList.remove('selected'));
  if (el) el.classList.add('selected');

  try {
    const digest = await api(`/api/v1/digests/${digestId}`);
    document.getElementById('digest-detail').innerHTML = `
      <div class="digest-detail-header">
        <h2>☀ Sabah Operasyon Özeti</h2>
        <span>${formatDate(digest.created_at)} · Aksiyon: ${digest.action_id}</span>
      </div>
      <div class="digest-detail-content">${digest.content}</div>`;
  } catch (e) {
    showToast('Özet yüklenemedi', 'error');
  }
}

function renderDigestPreview() {
  const container = document.getElementById('digest-preview');
  if (!state.digests.length) return;

  const latest = state.digests[0];
  container.innerHTML = `<div class="digest-text">${latest.content.substring(0, 400)}${latest.content.length > 400 ? '...' : ''}</div>`;
}

function renderActivity() {
  const container = document.getElementById('activity-feed');
  const items = [];

  state.findings.forEach(f => {
    items.push({ type: 'finding', icon: f.agent_icon, text: `${f.agent_name}: ${f.root_entity?.name || f.category}`, time: f.received_at, sort: f.received_at });
  });
  state.actions.forEach(a => {
    items.push({ type: 'action', icon: '▣', text: `Aksiyon ${a.status.toLowerCase()}: ${a.description?.substring(0, 50)}...`, time: a.created_at, sort: a.created_at });
  });
  state.digests.forEach(d => {
    items.push({ type: 'digest', icon: '☀', text: 'Sabah özeti oluşturuldu', time: d.created_at, sort: d.created_at });
  });

  items.sort((a, b) => new Date(b.sort) - new Date(a.sort));

  if (!items.length) {
    container.innerHTML = `<div class="empty-state"><p>Henüz aktivite yok — agent'ları çalıştırarak başlayın</p></div>`;
    return;
  }

  container.innerHTML = items.slice(0, 8).map(item => `
    <div class="activity-item ${item.type}">
      <span class="activity-icon">${item.icon}</span>
      <div class="activity-content">
        <p>${item.text}</p>
      </div>
      <span class="activity-time">${formatTime(item.time)}</span>
    </div>
  `).join('');
}

function updateBadges() {
  document.getElementById('findings-badge').textContent = state.stats?.findings_count || 0;
  document.getElementById('actions-badge').textContent = state.stats?.actions_pending || 0;
}

// ---------- Stok Takip ----------
let stockRows = [];
let stockDirty = new Set();

function initStock() {
  document.getElementById('btn-stock-add')?.addEventListener('click', () => {
    stockRows.push(makeEmptyStockRow());
    stockDirty.add(stockRows.length - 1);
    renderStockTable();
    document.querySelector('.stock-table-wrap').scrollTo({ left: 0 });
  });
  document.getElementById('btn-stock-reload')?.addEventListener('click', loadStockPage);
  document.getElementById('btn-stock-save-all')?.addEventListener('click', saveAllStockRows);
  document.getElementById('stock-search')?.addEventListener('input', renderStockTable);
  document.getElementById('stock-category-filter')?.addEventListener('change', renderStockTable);
  document.getElementById('stock-critical-only')?.addEventListener('change', renderStockTable);
  document.getElementById('stock-expiry-only')?.addEventListener('change', renderStockTable);
  document.getElementById('btn-report-run')?.addEventListener('click', runReport);
  document.getElementById('report-date')?.addEventListener('change', () => switchReportTab('z'));
  document.getElementById('report-month')?.addEventListener('change', () => switchReportTab('monthly'));
  document.querySelectorAll('.report-tab').forEach(tab => {
    tab.addEventListener('click', () => switchReportTab(tab.dataset.report));
  });
}

function switchReportTab(report) {
  document.querySelectorAll('.report-tab').forEach(t => t.classList.toggle('active', t.dataset.report === report));
  const showZ = report === 'z';
  document.getElementById('report-date').closest('.form-field').style.display = showZ ? '' : 'none';
  document.getElementById('report-month').closest('.form-field').style.display = showZ ? 'none' : '';
  if (showZ && document.getElementById('report-output').dataset.report === 'monthly') {
    document.getElementById('report-output').innerHTML = '';
  }
  if (!showZ && document.getElementById('report-output').dataset.report === 'z') {
    document.getElementById('report-output').innerHTML = '';
  }
}

function makeEmptyStockRow() {
  return { ...DATA_TEMPLATES.inventory, _isNew: true };
}

function stockVal(row, key) {
  const v = row[key];
  return (v === null || v === undefined) ? '' : v;
}

async function loadStockPage() {
  try {
    const report = await api('/api/v1/reports/stock');
    stockRows = report.rows.map(r => ({ ...r, _isNew: false, _origSku: r.sku }));
    stockDirty = new Set();
    state.inventory = report.rows;
    renderStockKpis(report.summary);
    renderStockFilters();
    renderStockTable();
    const today = todayLocal();
    document.getElementById('report-date').value = today;
    document.getElementById('report-month').value = today.slice(0, 7);
    if (!document.getElementById('report-output').dataset.report) {
      switchReportTab('z');
      runReport();
    }
  } catch (e) {
    document.getElementById('stock-save-msg').textContent = 'Stok verisi yüklenemedi: ' + e.message;
  }
}

function initBM() {
  const today = todayLocal();
  document.getElementById('bm-date').value = today;
  document.getElementById('bm-fetch').addEventListener('click', runBMReport);
  document.getElementById('bm-ai').addEventListener('change', () => {
    document.getElementById('bm-mode-tag').textContent =
      document.getElementById('bm-ai').checked ? 'AI aktif' : 'Kural tabanlı';
  });
}

function loadBMPage() {
  const ai = document.getElementById('bm-ai');
  if (ai) document.getElementById('bm-mode-tag').textContent = ai.checked ? 'AI aktif' : 'Kural tabanlı';
}

async function runBMReport() {
  const date = document.getElementById('bm-date').value || todayLocal();
  const ai = document.getElementById('bm-ai').checked ? 'true' : 'false';
  const out = document.getElementById('bm-output');
  out.innerHTML = '<p class="bm-loading">Rapor hazırlanıyor...</p>';
  try {
    const d = await api(`/api/v1/business/report?date=${date}&ai=${ai}`);
    document.getElementById('bm-mode-tag').textContent = d.ai_used ? 'AI aktif' : 'Kural tabanlı';
    renderBMReport(out, d);
  } catch (e) {
    out.innerHTML = `<div class="report-error">Rapor alınamadı: ${escapeHtml(e.message)}</div>`;
  }
}

function renderBMReport(out, d) {
  const fmt = n => (n === null || n === undefined) ? 'Veri yok' : Number(n).toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  const k = d.kpis || {};
  const critical = (d.critical_stock || []).map(c =>
    `<li><strong>${escapeHtml(c.name)}</strong>: ${fmt(c.current)} ${c.unit || ''} kaldı (kritik eşik ${fmt(c.threshold)}${c.stock_days != null ? `, tahmini ${fmt(c.stock_days)} gün dayanır` : ''})</li>`).join('');
  const upcoming = (d.upcoming_stock || []).map(u =>
    `<li><strong>${escapeHtml(u.name)}</strong>: ${fmt(u.stock_days)} gün içinde tükenebilir</li>`).join('');
  const costInc = (d.cost_increases || []).map(c =>
    `<li><strong>${escapeHtml(c.name)}</strong>: maliyet %${fmt(c.pct)} arttı</li>`).join('');
  const topProducts = (d.top_products || []).map(t =>
    `<tr><td>${escapeHtml(t.name)}</td><td>${fmt(t.qty)}</td><td>₺${fmt(t.revenue)}</td><td>₺${fmt(t.profit)}</td><td>%${fmt(t.margin)}</td></tr>`).join('');
  const mostProfitable = (d.most_profitable || []).map(t =>
    `<tr><td>${escapeHtml(t.name)}</td><td>₺${fmt(t.revenue)}</td><td>₺${fmt(t.profit)}</td><td>%${fmt(t.margin)}</td></tr>`).join('');

  const html = `
    <div class="report-kpis">
      <div class="report-kpi teal"><div class="report-kpi-value">₺${fmt(k.sales_total)}</div><div class="report-kpi-label">Satış (${d.date})</div></div>
      <div class="report-kpi"><div class="report-kpi-value">₺${fmt(k.cogs)}</div><div class="report-kpi-label">SMM (Maliyet)</div></div>
      <div class="report-kpi"><div class="report-kpi-value">₺${fmt(k.gross_profit)}</div><div class="report-kpi-label">Brüt Kâr</div></div>
      <div class="report-kpi"><div class="report-kpi-value">%${fmt(k.gross_margin)}</div><div class="report-kpi-label">Brüt Marj</div></div>
      <div class="report-kpi rose"><div class="report-kpi-value">₺${fmt(k.net_profit)}</div><div class="report-kpi-label">Net Kâr</div></div>
    </div>
    <div class="report-cols">
      <div>
        <h3>📦 Kritik Stok</h3>
        <ul class="report-list">${critical || '<li class="report-ok">Kritik stok yok</li>'}</ul>
        <h3>🟠 Yaklaşan Stok Sorunları</h3>
        <ul class="report-list">${upcoming || '<li class="report-ok">3 gün içinde tükenme beklenmiyor</li>'}</ul>
        <h3>📈 Maliyet Artışları</h3>
        <ul class="report-list">${costInc || '<li class="report-ok">Belirgin maliyet artışı yok</li>'}</ul>
      </div>
      <div>
        <h3>🏆 En Çok Satan Ürünler</h3>
        <table class="report-table"><thead><tr><th>Ürün</th><th>Adet</th><th>Satış</th><th>Brüt Kâr</th><th>Marj</th></tr></thead>
        <tbody>${topProducts || '<tr><td colspan="5">Bugün satış yok</td></tr>'}</tbody></table>
        <h3>💎 En Kârlı Ürünler</h3>
        <table class="report-table"><thead><tr><th>Ürün</th><th>Satış</th><th>Brüt Kâr</th><th>Marj</th></tr></thead>
        <tbody>${mostProfitable || '<tr><td colspan="4">Bugün satış yok</td></tr>'}</tbody></table>
      </div>
    </div>
    <h3 style="margin-top:18px">${d.ai_used ? '🤖 AI İşletme Müdürü Raporu' : '📊 Kural Tabanlı Rapor'}</h3>
    <div class="bm-report">${escapeHtml(d.ai_report)}</div>`;
  out.innerHTML = html;
}

/* ============ FİNANS (Manuel Muhasebe) ============ */

const FINANCE_SECTIONS = ['employees', 'fixed_expenses', 'variable_expenses', 'expenses', 'revenues', 'debts'];

const FINANCE_META = {
  employees: { title: '👥 Personel', hint: 'Aylık işveren toplam maliyeti otomatik hesaplanır. Pasif personel sonraki aylarda gider hesabına dahil edilmez.' },
  fixed_expenses: { title: '🏢 Sabit Gider', hint: 'Aylık/3 aylık/yıllık periyottaki giderler ilgili aylara otomatik dağıtılır. Bitiş tarihi girilmezse açık uçlu sayılır.' },
  variable_expenses: { title: '⚡ Değişken Gider', hint: 'Belirli bir aya ait değişken giderler (elektrik, su, reklam vb.).' },
  expenses: { title: '📄 Diğer Gider', hint: 'Kendi kategorinizi seçebilir veya yeni kategori oluşturabilirsiniz (Bakım, Kargo, Komisyon...).' },
  revenues: { title: '💵 Gelirler', hint: 'Kasiyer satışı dışındaki manuel gelirler. Kasiyerden gelen satışla çakışırsa sistem sizi uyarır (mükerrer kayıt önlenir).' },
  debts: { title: '🧾 Borçlar', hint: 'Borç ve gelecek ödemeler. AI bu veriyi nakit akışı analizinde kullanır.' },
};

const FINANCE_FIELDS = {
  employees: [
    { key: 'name', label: 'Personel Adı', type: 'text', required: true },
    { key: 'position', label: 'Pozisyon', type: 'select', options: 'positions' },
    { key: 'net_salary_try', label: 'Net Maaş (₺)', type: 'number' },
    { key: 'employer_cost_try', label: 'İşveren Toplam Maliyet (₺)', type: 'number', required: true },
    { key: 'sgk_employer_cost_try', label: 'SGK / İşveren Maliyeti (₺)', type: 'number' },
    { key: 'work_type', label: 'Çalışma Tipi', type: 'select', options: 'work_types' },
    { key: 'hire_date', label: 'İşe Giriş Tarihi', type: 'date', required: true },
    { key: 'active', label: 'Durum', type: 'select', options: ['evet', 'hayır'] },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
  fixed_expenses: [
    { key: 'name', label: 'Gider Adı', type: 'text', required: true },
    { key: 'category', label: 'Kategori', type: 'select_custom', options: 'fixed' },
    { key: 'amount_try', label: 'Tutar (₺)', type: 'number', required: true },
    { key: 'period', label: 'Periyot', type: 'select', options: 'periods' },
    { key: 'start_date', label: 'Başlangıç Tarihi', type: 'date' },
    { key: 'end_date', label: 'Bitiş Tarihi', type: 'date' },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
  variable_expenses: [
    { key: 'name', label: 'Gider Adı', type: 'text', required: true },
    { key: 'category', label: 'Kategori', type: 'select_custom', options: 'variable' },
    { key: 'amount_try', label: 'Tutar (₺)', type: 'number', required: true },
    { key: 'date', label: 'Tarih', type: 'date', required: true },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
  expenses: [
    { key: 'name', label: 'Gider Adı', type: 'text', required: true },
    { key: 'category', label: 'Kategori', type: 'select_custom', options: 'other' },
    { key: 'amount_try', label: 'Tutar (₺)', type: 'number', required: true },
    { key: 'date', label: 'Tarih', type: 'date', required: true },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
  revenues: [
    { key: 'revenue_type', label: 'Gelir Türü', type: 'select', options: 'revenue_types' },
    { key: 'amount_try', label: 'Tutar (₺)', type: 'number', required: true },
    { key: 'date', label: 'Tarih', type: 'date', required: true },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
  debts: [
    { key: 'debt_type', label: 'Borç Türü', type: 'select', options: 'debt_types' },
    { key: 'creditor', label: 'Alacaklı / Tedarikçi', type: 'text', required: true },
    { key: 'amount_try', label: 'Tutar (₺)', type: 'number', required: true },
    { key: 'due_date', label: 'Vade Tarihi', type: 'date', required: true },
    { key: 'status', label: 'Ödeme Durumu', type: 'select', options: 'debt_statuses' },
    { key: 'description', label: 'Açıklama', type: 'textarea' },
  ],
};

const FINANCE_TABLE_HEADERS = {
  employees: ['Ad', 'Pozisyon', 'Net Maaş ₺', 'İşveren Maliyeti ₺', 'SGK ₺', 'Tip', 'Giriş', 'Durum', ''],
  fixed_expenses: ['Gider', 'Kategori', 'Tutar ₺', 'Periyot', 'Başlangıç', 'Bitiş', 'Aylık Tutar ₺', ''],
  variable_expenses: ['Gider', 'Kategori', 'Tutar ₺', 'Tarih', ''],
  expenses: ['Gider', 'Kategori', 'Tutar ₺', 'Tarih', ''],
  revenues: ['Tür', 'Tutar ₺', 'Tarih', 'Açıklama', ''],
  debts: ['Tür', 'Alacaklı', 'Tutar ₺', 'Vade', 'Durum', ''],
};

let financeState = { section: 'employees', rows: [], current: null, categories: {} };

function initFinance() {
  const today = todayLocal().slice(0, 7);
  document.getElementById('fin-month').value = today;
  document.getElementById('fin-fetch').addEventListener('click', runFinanceSummary);
  document.getElementById('fin-ai').addEventListener('change', () => {
    updateFinanceModeTag();
    if (document.getElementById('fin-kpis').dataset.loaded === '1') runFinanceSummary();
  });
  document.getElementById('fin-add').addEventListener('click', () => openFinanceEdit(null));
  document.getElementById('btn-finance-cancel').addEventListener('click', closeFinanceEdit);
  document.getElementById('finance-edit-form').addEventListener('submit', saveFinanceRow);
  document.querySelectorAll('.fin-tab').forEach(tab => {
    tab.addEventListener('click', () => switchFinanceSection(tab.dataset.finsection));
  });
  document.getElementById('fin-month').addEventListener('change', runFinanceSummary);
}

function updateFinanceModeTag() {
  document.getElementById('fin-mode-tag').textContent =
    document.getElementById('fin-ai').checked ? '🤖 AI açık' : 'Kural tabanlı';
}

function loadFinancePage() {
  updateFinanceModeTag();
  if (document.getElementById('fin-kpis').dataset.loaded !== '1') {
    runFinanceSummary();
  }
}

function switchFinanceSection(section) {
  financeState.section = section;
  document.querySelectorAll('.fin-tab').forEach(t => t.classList.toggle('active', t.dataset.finsection === section));
  renderFinanceTable();
}

function monthTotalsText(current, section) {
  const fmt = n => '₺' + Number(n || 0).toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  const m = current || {};
  switch (section) {
    case 'employees':
      return `Bu ay toplam personel maliyeti: ${fmt(m.personnel_expense)} (${m.employees_active || 0} aktif personel)`;
    case 'fixed_expenses':
      return `Bu ay toplam sabit gider: ${fmt(m.fixed_expenses)}`;
    case 'variable_expenses':
      return `Bu ay toplam değişken gider: ${fmt(m.variable_expenses)}`;
    case 'expenses':
      return `Bu ay toplam diğer gider: ${fmt(m.other_expenses)}`;
    case 'revenues':
      return `Bu ay toplam manuel gelir: ${fmt(m.other_revenue)}`;
    case 'debts':
      return `Ödenmemiş borç: ${fmt(m.unpaid_debts_total)} (${m.unpaid_debts_count || 0} kayıt)`;
    default:
      return '';
  }
}

async function runFinanceSummary() {
  const month = document.getElementById('fin-month').value || todayLocal().slice(0, 7);
  const ai = document.getElementById('fin-ai').checked ? 'true' : 'false';
  const kpis = document.getElementById('fin-kpis');
  kpis.innerHTML = '<p class="bm-loading">Finansal veriler hesaplanıyor...</p>';
  try {
    const d = await api(`/api/v1/finance/summary?month=${month}&ai=${ai}`);
    kpis.dataset.loaded = '1';
    financeState.current = d.current;
    financeState.categories = d.categories || {};
    financeState.rows = d.rows || {};
    renderFinanceDashboard(d);
    renderFinanceTable();
  } catch (e) {
    kpis.innerHTML = `<div class="report-error">Finans verisi alınamadı: ${escapeHtml(e.message)}</div>`;
  }
}

function finDelta(pct, suffix = '') {
  if (pct === null || pct === undefined) return '<span class="fin-kpi-delta fin-delta-flat">önceki ay verisi yok</span>';
  const up = pct > 0;
  const flat = pct === 0;
  const icon = up ? '▲' : '▼';
  const cls = up ? 'fin-delta-up' : 'fin-delta-down';
  const dir = up ? '↑' : '↓';
  if (flat) return `<span class="fin-kpi-delta fin-delta-flat">— değişim yok</span>`;
  return `<span class="fin-kpi-delta ${cls}">${dir} %${Math.abs(pct).toLocaleString('tr-TR', { maximumFractionDigits: 1 })}${suffix}</span>`;
}

function finKpiCard(icon, cls, label, value, sub) {
  return `<div class="kpi-card"><div class="kpi-icon ${cls}">${icon}</div><div class="kpi-content">
    <span class="kpi-value">${value}</span><span class="kpi-label">${label}</span>${sub ? `<span style="margin-top:4px">${sub}</span>` : ''}</div></div>`;
}

function renderFinanceDashboard(d) {
  const cur = d.current || {};
  const cmp = d.comparison || {};
  const fmt = n => (n === null || n === undefined) ? 'Veri yok' : '₺' + Number(n).toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  const fmtPct = n => (n === null || n === undefined) ? 'Veri yok' : '%' + Number(n).toLocaleString('tr-TR', { maximumFractionDigits: 1 });

  document.getElementById('fin-kpis').innerHTML = [
    finKpiCard('💵', 'teal', 'Net Satış', fmt(cur.net_sales), finDelta(cmp.sales)),
    finKpiCard('🧾', 'amber', 'SMM', fmt(cur.cogs), finDelta(cmp.cogs)),
    finKpiCard('📈', 'teal', 'Brüt Kâr', fmt(cur.gross_profit), finDelta(cmp.gross_profit)),
    finKpiCard('👥', 'violet', 'Personel', fmt(cur.personnel_expense), finDelta(cmp.personnel)),
    finKpiCard('🏢', 'amber', 'Sabit Gider', fmt(cur.fixed_expenses), finDelta(cmp.fixed)),
    finKpiCard('⚡', 'violet', 'Değişken Gider', fmt(cur.variable_expenses), finDelta(cmp.variable)),
    finKpiCard('🏦', cur.definitive ? 'teal' : 'rose', 'Net Kâr', fmt(cur.net_profit), finDelta(cmp.net_profit)),
    finKpiCard('🎯', 'rose', 'Net Kâr Marjı', fmtPct(cur.net_margin), cur.definitive ? 'kesin' : 'eksik veri'),
  ].join('');

  const missing = cur.missing_data || [];
  const missEl = document.getElementById('fin-missing');
  if (missing.length) {
    const go = (sec, label) => `<button class="btn btn-primary btn-sm" onclick="switchFinanceSection('${sec}')">${label}</button>`;
    const secFor = {
      'Personel giderleri': ['employees', '＋ Personel Ekle'],
      'Sabit giderler': ['fixed_expenses', '＋ Sabit Gider Ekle'],
      'Değişken giderler': ['variable_expenses', '＋ Değişken Gider Ekle'],
      'Diğer giderler': ['expenses', '＋ Gider Ekle'],
      'Satış verisi': ['', ''],
    };
    const actions = missing.map(m => secFor[m] && secFor[m][1] ? go(secFor[m][0], secFor[m][1]) : '').join('');
    missEl.innerHTML = `
      <div class="fin-missing">
        <strong>🟡 Net kârınızı kesin olarak hesaplayamıyoruz.</strong><br>
        Eksik finansal bilgiler: <strong>${escapeHtml(missing.join(', '))}</strong><br>
        Bu bilgileri <strong>Finans</strong> bölümünden ekleyebilirsiniz.
        ${actions ? `<div class="fin-missing-actions">${actions}</div>` : ''}
      </div>`;
  } else {
    missEl.innerHTML = '';
  }

  const aiPanel = document.getElementById('fin-ai-panel');
  if (d.ai_report) {
    aiPanel.style.display = '';
    document.getElementById('fin-ai-title').textContent = `${d.ai_used ? '🤖' : '📊'} Finansal Rapor — ${cur.period}`;
    document.getElementById('fin-ai-tag').textContent = d.ai_used ? 'AI aktif' : 'Kural tabanlı';
    document.getElementById('fin-ai-report').textContent = d.ai_report;
  } else {
    aiPanel.style.display = 'none';
  }
}

function finCell(row, key) {
  const v = row[key];
  return (v === null || v === undefined) ? '' : v;
}

function renderFinanceTable() {
  const section = financeState.section;
  const meta = FINANCE_META[section];
  const rows = financeState.rows[section] || [];
  const fmt = n => (n === null || n === undefined) ? '—' : '₺' + Number(n).toLocaleString('tr-TR', { maximumFractionDigits: 2 });

  document.getElementById('fin-section-title').textContent = meta.title;
  document.getElementById('fin-section-total').textContent = monthTotalsText(financeState.current, section);
  document.getElementById('fin-section-hint').textContent = meta.hint;

  const headers = FINANCE_TABLE_HEADERS[section] || [];
  document.getElementById('fin-thead').innerHTML = `<tr>${headers.map(h => `<th>${h}</th>`).join('')}</tr>`;

  if (!rows.length) {
    document.getElementById('fin-tbody').innerHTML = `<tr><td colspan="${headers.length || 1}" class="stock-empty">Kayıt yok — "＋ Ekle" ile ekleyin.</td></tr>`;
    return;
  }

  const cells = rows.map((r, i) => {
    switch (section) {
      case 'employees':
        return `<td><strong>${escapeHtml(finCell(r, 'name'))}</strong></td>
          <td>${escapeHtml(finCell(r, 'position'))}</td>
          <td>${fmt(r.net_salary_try)}</td>
          <td>${fmt(r.employer_cost_try)}</td>
          <td>${fmt(r.sgk_employer_cost_try)}</td>
          <td>${escapeHtml(finCell(r, 'work_type'))}</td>
          <td>${escapeHtml(finCell(r, 'hire_date'))}</td>
          <td><span class="fin-badge ${r.active === 'hayır' ? 'hayır' : 'evet'}">${r.active === 'hayır' ? 'Pasif' : 'Aktif'}</span></td>
          ${rowActions(i)}`;
      case 'fixed_expenses': {
        const mAmount = r.period === 'tek seferlik' ? (r.amount_try || 0) : (r.amount_try || 0) / ({ '3 aylık': 3, '6 aylık': 6, yıllık: 12 }[r.period] || 1);
        return `<td><strong>${escapeHtml(finCell(r, 'name'))}</strong></td>
          <td>${escapeHtml(finCell(r, 'category'))}</td>
          <td>${fmt(r.amount_try)}</td>
          <td>${escapeHtml(finCell(r, 'period'))}</td>
          <td>${escapeHtml(finCell(r, 'start_date'))}</td>
          <td>${escapeHtml(finCell(r, 'end_date'))}</td>
          <td>${fmt(mAmount)}</td>
          ${rowActions(i)}`;
      }
      case 'variable_expenses':
      case 'expenses':
        return `<td><strong>${escapeHtml(finCell(r, 'name'))}</strong></td>
          <td>${escapeHtml(finCell(r, 'category'))}</td>
          <td>${fmt(r.amount_try)}</td>
          <td>${escapeHtml(finCell(r, 'date'))}</td>
          ${rowActions(i)}`;
      case 'revenues':
        return `<td>${escapeHtml(finCell(r, 'revenue_type'))}</td>
          <td><strong>${fmt(r.amount_try)}</strong></td>
          <td>${escapeHtml(finCell(r, 'date'))}</td>
          <td class="fin-desc">${escapeHtml(finCell(r, 'description'))}</td>
          ${rowActions(i)}`;
      case 'debts': {
        const paid = r.status === 'Ödendi';
        return `<td>${escapeHtml(finCell(r, 'debt_type'))}</td>
          <td><strong>${escapeHtml(finCell(r, 'creditor'))}</strong></td>
          <td>${fmt(r.amount_try)}</td>
          <td>${escapeHtml(finCell(r, 'due_date'))}</td>
          <td><span class="${paid ? 'fin-status-odendi' : 'fin-status-odenmedi'}">${escapeHtml(r.status || 'Ödenmedi')}</span></td>
          ${rowActions(i)}`;
      }
      default:
        return `<td>${escapeHtml(JSON.stringify(r))}</td>`;
    }
  });

  document.getElementById('fin-tbody').innerHTML = rows.map((r, i) => `<tr>${cells[i]}</tr>`).join('');
}

function rowActions(i) {
  return `<td class="stock-actions">
    <button class="stock-action" title="Düzenle" onclick="openFinanceEdit(${i})">✏️</button>
    <button class="stock-action" title="Sil" onclick="deleteFinanceRow(${i})">🗑</button>
  </td>`;
}

function finOptions(list, selected) {
  return (list || []).map(o => {
    const sel = String(selected ?? '') === String(o) ? ' selected' : '';
    return `<option value="${o}"${sel}>${o}</option>`;
  }).join('');
}

function buildFinanceField(field, value) {
  const val = value ?? '';
  const label = field.label;
  const req = field.required ? 'required' : '';

  if (field.type === 'select') {
    const opts = Array.isArray(field.options)
      ? field.options
      : (financeState.categories[field.options] || []);
    return `<label class="form-field"><span>${label}${field.required ? ' *' : ''}</span>
      <select name="${field.key}" ${req}>${finOptions(opts, val)}</select></label>`;
  }

  if (field.type === 'select_custom') {
    const opts = financeState.categories[field.options] || [];
    return `<label class="form-field"><span>${label}${field.required ? ' *' : ''}</span>
      <input name="${field.key}" value="${escapeHtml(val)}" list="fin-cat-${field.options}" placeholder="Seç veya yeni kategori yaz" ${req}>
      <datalist id="fin-cat-${field.options}">${finOptions(opts)}</datalist></label>`;
  }

  if (field.type === 'textarea') {
    return `<label class="form-field"><span>${label}</span>
      <textarea name="${field.key}" rows="2" ${req}>${escapeHtml(val)}</textarea></label>`;
  }

  const type = field.type === 'date' ? 'date' : 'number';
  return `<label class="form-field"><span>${label}${field.required ? ' *' : ''}</span>
    <input name="${field.key}" value="${escapeHtml(val)}" type="${type}" ${type === 'number' ? 'min="0" step="0.01"' : ''} ${req}></label>`;
}

function openFinanceEdit(index) {
  const section = financeState.section;
  financeState.editIndex = index;
  const isEdit = index !== null;
  const row = isEdit ? (financeState.rows[section] || [])[index] : {};

  document.getElementById('finance-edit-title').textContent =
    `${FINANCE_META[section].title} — ${isEdit ? 'Düzenle' : 'Yeni Kayıt'}`;

  document.getElementById('finance-edit-form').innerHTML = (FINANCE_FIELDS[section] || [])
    .map(f => buildFinanceField(f, row[f.key]))
    .join('');

  document.getElementById('finance-edit-modal').classList.add('active');
}

function closeFinanceEdit() {
  document.getElementById('finance-edit-modal').classList.remove('active');
  financeState.editIndex = null;
}

async function saveFinanceRow(e) {
  e.preventDefault();
  const section = financeState.section;
  const form = document.getElementById('finance-edit-form');
  const row = {};
  new FormData(form).forEach((val, key) => {
    if (typeof val === 'string' && val.trim() === '') { row[key] = null; return; }
    row[key] = key.endsWith('_try') ? parseFloat(String(val)) : val;
  });
  const msg = document.getElementById('fin-msg');
  msg.textContent = 'Kaydediliyor...';
  try {
    const index = financeState.editIndex;
    const d = index !== null
      ? await api(`/api/v1/finance/${section}/${index}`, { method: 'PUT', body: JSON.stringify({ row }) })
      : await api(`/api/v1/finance/${section}`, { method: 'POST', body: JSON.stringify({ row }) });
    const warnings = d.warnings || [];
    msg.textContent = warnings.length ? warnings.join(' ') : '✅ Kayıt kaydedildi';
    closeFinanceEdit();
    await runFinanceSummary();
  } catch (e) {
    msg.textContent = '❌ ' + e.message;
  }
}

async function deleteFinanceRow(index) {
  const section = financeState.section;
  if (!confirm('Bu kaydı silmek istediğinize emin misiniz?')) return;
  try {
    await api(`/api/v1/finance/${section}/${index}`, { method: 'DELETE' });
    document.getElementById('fin-msg').textContent = '✅ Kayıt silindi';
    await runFinanceSummary();
  } catch (e) {
    document.getElementById('fin-msg').textContent = '❌ ' + e.message;
  }
}

window.switchFinanceSection = switchFinanceSection;
window.openFinanceEdit = openFinanceEdit;
window.deleteFinanceRow = deleteFinanceRow;

function renderStockKpis(summary) {
  const fmt = n => Number(n || 0).toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  document.getElementById('stock-kpis').innerHTML = `
    <div class="kpi-card"><div class="kpi-icon teal">📦</div><div class="kpi-content">
      <span class="kpi-value">${summary.total_items}</span><span class="kpi-label">Toplam Ürün</span></div></div>
    <div class="kpi-card"><div class="kpi-icon rose">💰</div><div class="kpi-content">
      <span class="kpi-value">₺${fmt(summary.total_stock_value_try)}</span><span class="kpi-label">Eldeki Toplam Değer</span></div></div>
    <div class="kpi-card"><div class="kpi-icon amber">🏷</div><div class="kpi-content">
      <span class="kpi-value">₺${fmt(summary.total_sale_value_try)}</span><span class="kpi-label">Satış Değeri (Perakende)</span></div></div>
    <div class="kpi-card"><div class="kpi-icon amber">⚠</div><div class="kpi-content">
      <span class="kpi-value">${summary.critical_count}</span><span class="kpi-label">Kritik Stok</span></div></div>
    <div class="kpi-card"><div class="kpi-icon rose">⏳</div><div class="kpi-content">
      <span class="kpi-value">${summary.expiring_count || 0}</span><span class="kpi-label">Son Kullanma Yaklaşıyor</span></div></div>
    <div class="kpi-card"><div class="kpi-icon rose">🚫</div><div class="kpi-content">
      <span class="kpi-value">${summary.expired_count || 0}</span><span class="kpi-label">Tarihi Geçti</span></div></div>
    <div class="kpi-card"><div class="kpi-icon violet">⚖</div><div class="kpi-content">
      <span class="kpi-value">${fmt(summary.total_quantity)}</span><span class="kpi-label">Toplam Miktar</span></div></div>`;
}

function renderStockFilters() {
  const cats = [...new Set(stockRows.map(r => r.category).filter(Boolean))].sort();
  const sel = document.getElementById('stock-category-filter');
  const current = sel.value;
  sel.innerHTML = '<option value="">Tüm Kategoriler</option>' +
    cats.map(c => `<option value="${c}">${c}</option>`).join('');
  sel.value = current;
}

function stockStatusMeta(status) {
  if (status === 'kritik') return ['kritik', '🔴 Kritik'];
  if (status === 'az') return ['az', '🟠 Az'];
  return ['yeterli', '🟢 Yeterli'];
}

function expiryMeta(row) {
  if (!row.expiry_date) return null;
  const exp = new Date(String(row.expiry_date).slice(0, 10) + 'T00:00:00');
  const t = new Date(todayLocal() + 'T00:00:00');
  const days = Math.round((exp - t) / 86400000);
  const status = days < 0 ? 'expired' : (days <= 3 ? 'near' : 'ok');
  const label = days < 0 ? `${Math.abs(days)} gün geçti` : (days === 0 ? 'bugün' : `${days} gün kaldı`);
  return { days, status, label };
}

function stockInput(row, key, type = 'text', step = 'any', extra = '') {
  const v = stockVal(row, key);
  return `<input class="stock-input" type="${type}" data-key="${key}" value="${escapeHtml(v)}" step="${step}" ${extra}>`;
}

function stockUnitSelect(row, extra = '') {
  const v = stockVal(row, 'unit') || 'kg';
  return `<select class="stock-input stock-unit" data-key="unit" ${extra}>
    ${['kg', 'g', 'adet', 'lt', 'paket'].map(u => `<option value="${u}" ${v === u ? 'selected' : ''}>${u}</option>`).join('')}
  </select>`;
}

function stockRowHtml(row, i) {
  const isNew = row._isNew;
  const status = isNew ? 'yeni' : row.status;
  const [cls, label] = isNew ? ['yeni', '🆕 Yeni'] : stockStatusMeta(status);
  const value = (Number(row.current_stock || 0) * Number(row.unit_cost_try || 0)).toLocaleString('tr-TR', { maximumFractionDigits: 2 });
  const exp = expiryMeta(row);
  const expCls = exp ? `stock-exp-${exp.status}` : '';
  const expBadge = exp && exp.status !== 'ok'
    ? `<span class="exp-badge exp-${exp.status}">${exp.status === 'expired' ? '⚠️' : '⏳'} ${escapeHtml(exp.label)}</span>`
    : '';
  return `
    <tr class="stock-row ${cls} ${expCls} ${isNew ? 'is-new' : ''}" data-i="${i}">
      <td class="stock-sku">${stockInput(row, 'sku')}${isNew ? ' <span class="stock-new-badge">Yeni</span>' : ''}</td>
      <td class="stock-name">${stockInput(row, 'name')}</td>
      <td class="stock-qty-cell">${stockInput(row, 'current_stock', 'number', '0.1')}</td>
      <td class="stock-unit-cell">${stockUnitSelect(row)}</td>
      <td class="stock-critical">${stockInput(row, 'critical_threshold', 'number', '0.1')}</td>
      <td class="stock-cost">${stockInput(row, 'unit_cost_try', 'number', '0.01')}</td>
      <td class="stock-sale">${stockInput(row, 'sale_price_try', 'number', '0.01')}</td>
      <td class="stock-supplier">${stockInput(row, 'supplier')}</td>
      <td class="stock-expiry">
        ${stockInput(row, 'expiry_date', 'date')}
        ${expBadge}
      </td>
      <td class="stock-value">${isNew ? '—' : '₺' + value}</td>
      <td><span class="status-badge ${cls}">${label}</span></td>
      <td class="stock-actions">
        <button class="btn btn-ghost btn-sm stock-row-save" data-i="${i}" title="Satırı kaydet">💾</button>
        <button class="btn btn-ghost btn-sm stock-row-del" data-i="${i}" title="Satırı sil">🗑</button>
      </td>
    </tr>`;
}

function renderStockTable() {
  const search = (document.getElementById('stock-search').value || '').toLowerCase().trim();
  const cat = document.getElementById('stock-category-filter').value;
  const criticalOnly = document.getElementById('stock-critical-only').checked;
  const expiryOnly = document.getElementById('stock-expiry-only').checked;
  const rows = stockRows.map((r, i) => ({ r, i })).filter(({ r }) => {
    if (criticalOnly && !(r._isNew || r.status === 'kritik')) return false;
    if (expiryOnly) {
      const es = expiryMeta(r);
      if (!(r._isNew || (es && (es.status === 'near' || es.status === 'expired')))) return false;
    }
    if (cat && r.category !== cat) return false;
    if (search) {
      const hay = [r.sku, r.name, r.supplier, r.category].join(' ').toLowerCase();
      if (!hay.includes(search)) return false;
    }
    return true;
  });
  document.getElementById('stock-tbody').innerHTML = rows.map(({ r, i }) => stockRowHtml(r, i)).join('');
  document.getElementById('stock-table-tag').textContent = `${rows.length} / ${stockRows.length} satır${stockDirty.size ? ` · ${stockDirty.size} değişiklik` : ''}`;
  bindStockEvents();
}

function bindStockEvents() {
  document.querySelectorAll('#stock-tbody input.stock-input, #stock-tbody select.stock-input').forEach(inp => {
    inp.addEventListener('input', () => {
      const row = stockRows[Number(inp.closest('tr').dataset.i)];
      if (!row) return;
      stockDirty.add(Number(inp.closest('tr').dataset.i));
    });
    inp.addEventListener('change', () => {
      const i = Number(inp.closest('tr').dataset.i);
      const row = stockRows[i];
      if (!row) return;
      const key = inp.dataset.key;
      let val = inp.value;
      if (key === 'current_stock' || key === 'grams_per_unit' || key === 'unit_cost_try' || key === 'sale_price_try' || key === 'critical_threshold') {
        val = val === '' ? 0 : Number(val);
      }
      row[key] = val;
      stockDirty.add(i);
      if (key === 'current_stock' || key === 'unit_cost_try' || key === 'expiry_date') {
        renderStockTable();
      }
      scheduleStockAutoSave(i);
    });
  });
  document.querySelectorAll('#stock-tbody .stock-row-save').forEach(btn => {
    btn.addEventListener('click', () => saveStockRow(Number(btn.dataset.i)));
  });
  document.querySelectorAll('#stock-tbody .stock-row-del').forEach(btn => {
    btn.addEventListener('click', () => deleteStockRow(Number(btn.dataset.i)));
  });
}

const stockAutoTimers = {};
function scheduleStockAutoSave(i) {
  const row = stockRows[i];
  if (!row || row._isNew) return;
  clearTimeout(stockAutoTimers[i]);
  stockAutoTimers[i] = setTimeout(() => saveStockRow(i, true), 800);
}

async function saveStockRow(i, auto = false) {
  const row = stockRows[i];
  if (!row) return;
  try {
    await persistStockRow(row, i);
    stockDirty.delete(i);
    if (auto) {
      showStockMsg(`💾 ${row.name} otomatik kaydedildi`, true);
    } else {
      showStockMsg('✅ Satır kaydedildi');
    }
    await loadStockPage();
  } catch (e) {
    showStockMsg('❌ Kaydedilemedi: ' + e.message);
  }
}

async function persistStockRow(row, index) {
  const payload = { ...row };
  delete payload._isNew;
  delete payload._origSku;
  delete payload.stock_value_try;
  delete payload.sale_value_try;
  delete payload.status;
  if (row._isNew) {
    await api('/api/v1/data/inventory', { method: 'POST', body: JSON.stringify({ row: payload }) });
  } else {
    await api(`/api/v1/inventory/${index}`, { method: 'PUT', body: JSON.stringify({ row: payload }) });
  }
}

async function saveAllStockRows() {
  let errors = 0;
  const toSave = [...stockDirty];
  for (const i of toSave) {
    const row = stockRows[i];
    if (!row) continue;
    try {
      await persistStockRow(row, i);
      stockDirty.delete(i);
    } catch {
      errors++;
    }
  }
  if (errors === 0) {
    showStockMsg('✅ Tüm değişiklikler kaydedildi');
  } else {
    showStockMsg(`⚠ ${errors} satır kaydedilemedi`);
  }
  await loadStockPage();
}

async function deleteStockRow(i) {
  const row = stockRows[i];
  if (!row) return;
  if (row._isNew) {
    stockRows.splice(i, 1);
    stockDirty.delete(i);
    renderStockTable();
    return;
  }
  if (!confirm(`"${row.name}" ürününü silmek istediğinize emin misiniz?`)) return;
  try {
    await api(`/api/v1/data/inventory/${i}`, { method: 'DELETE' });
    showStockMsg('🗑 Ürün silindi');
    await loadStockPage();
  } catch (e) {
    showStockMsg('❌ Silinemedi: ' + e.message);
  }
}

function showStockMsg(msg, subtle = false) {
  const el = document.getElementById('stock-save-msg');
  el.textContent = msg;
  if (subtle) el.style.opacity = '0.65';
  clearTimeout(el._t);
  el._t = setTimeout(() => { el.textContent = ''; el.style.opacity = ''; }, subtle ? 1500 : 4000);
}

async function runReport() {
  const isZ = document.querySelector('.report-tab.active')?.dataset.report !== 'monthly';
  try {
    if (isZ) {
      const date = document.getElementById('report-date').value || todayLocal();
      const rep = await api(`/api/v1/reports/z?date=${date}`);
      renderZReport(rep);
    } else {
      const month = document.getElementById('report-month').value || todayLocal().slice(0, 7);
      const rep = await api(`/api/v1/reports/monthly?month=${month}`);
      renderMonthlyReport(rep);
    }
  } catch (e) {
    document.getElementById('report-output').innerHTML = `<div class="report-error">⚠ ${escapeHtml(e.message)}</div>`;
  }
}

function reportCard(label, value, cls = '') {
  return `<div class="report-kpi ${cls}"><span class="report-kpi-value">${value}</span><span class="report-kpi-label">${label}</span></div>`;
}

function renderZReport(rep) {
  const s = rep.summary;
  const out = document.getElementById('report-output');
  out.dataset.report = 'z';
  out.innerHTML = `
    <div class="report-kpis">
      ${reportCard('Toplam Hasılat', '₺' + Number(s.total_revenue_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }), 'rose')}
      ${reportCard('Satılan Adet', s.total_quantity)}
      ${reportCard('İşlem Sayısı', s.transactions)}
    </div>
    <div class="report-cols">
      <div>
        <h3>🍽 Satış Detayı</h3>
        ${rep.products.length ? `<table class="report-table"><thead><tr><th>Ürün</th><th>Adet</th><th>Hasılat ₺</th></tr></thead><tbody>
          ${rep.products.map(p => `<tr><td>${escapeHtml(p.name)}</td><td>${p.quantity}</td><td>${Number(p.revenue).toLocaleString('tr-TR', { minimumFractionDigits: 2 })}</td></tr>`).join('')}
        </tbody></table>` : '<p class="data-hint">Bu tarihte satış yok.</p>'}
      </div>
      <div>
        <h3>🥬 Tüketilen Malzeme</h3>
        ${rep.consumed.length ? `<table class="report-table"><thead><tr><th>Malzeme</th><th>Miktar</th><th>Birim</th></tr></thead><tbody>
          ${rep.consumed.map(c => `<tr><td>${escapeHtml(c.name)}</td><td>${c.consumed_qty}</td><td>${escapeHtml(c.unit)}</td></tr>`).join('')}
        </tbody></table>` : '<p class="data-hint">Bu tarihte tüketim yok.</p>'}
      </div>
    </div>`;
}

function renderMonthlyReport(rep) {
  const s = rep.summary;
  const st = rep.stock;
  const out = document.getElementById('report-output');
  out.dataset.report = 'monthly';
  out.innerHTML = `
    <div class="report-kpis">
      ${reportCard('Ay Toplam Hasılat', '₺' + Number(s.total_revenue_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }), 'rose')}
      ${reportCard('Satılan Adet', s.total_quantity)}
      ${reportCard('Tahmini Kâr', '₺' + Number(s.estimated_profit_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }), s.estimated_profit_try >= 0 ? 'teal' : 'rose')}
      ${reportCard('Ay Satın Alma', '₺' + Number(s.purchase_cost_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }))}
      ${reportCard('Ay Maliyeti (COGS)', '₺' + Number(s.estimated_cogs_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }))}
    </div>
    <div class="report-kpis">
      ${reportCard('Eldeki Ürün Değeri', '₺' + Number(st.stock_value_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }), 'teal')}
      ${reportCard('Perakende Değeri', '₺' + Number(st.sale_value_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 }))}
      ${reportCard('Ürün Kalemi', st.total_items)}
      ${reportCard('Kritik Stok', st.critical_count, st.critical_count ? 'rose' : '')}
    </div>
    <div class="report-cols">
      <div>
        <h3>🏆 En Çok Satan Ürünler</h3>
        ${rep.top_products.length ? `<table class="report-table"><thead><tr><th>Ürün</th><th>Adet</th><th>Hasılat ₺</th></tr></thead><tbody>
          ${rep.top_products.map(p => `<tr><td>${escapeHtml(p.name)}</td><td>${p.quantity}</td><td>${Number(p.revenue).toLocaleString('tr-TR', { minimumFractionDigits: 2 })}</td></tr>`).join('')}
        </tbody></table>` : '<p class="data-hint">Bu ayda satış yok.</p>'}
      </div>
      <div>
        <h3>🥬 En Çok Tüketilen Malzemeler</h3>
        ${rep.top_materials.length ? `<table class="report-table"><thead><tr><th>Malzeme</th><th>Miktar</th><th>Maliyet ₺</th></tr></thead><tbody>
          ${rep.top_materials.map(m => `<tr><td>${escapeHtml(m.name)}</td><td>${m.consumed_qty} ${escapeHtml(m.unit)}</td><td>${Number(m.cost_try).toLocaleString('tr-TR', { minimumFractionDigits: 2 })}</td></tr>`).join('')}
        </tbody></table>` : '<p class="data-hint">Bu ayda tüketim yok.</p>'}
      </div>
    </div>`;
}


async function loadDataSection(section) {
  try {
    const result = await api(`/api/v1/data/${section}`);
    state.data[section] = result.rows;
    renderDataTable(section, result.rows);
    document.getElementById('data-hint').textContent = DATA_SECTION_HINTS[section] || '';
  } catch (e) {
    showToast('Veri yüklenemedi: ' + e.message, 'error');
  }
}

function renderDataTable(section, rows) {
  const head = document.getElementById('data-table-head');
  const body = document.getElementById('data-table-body');

  if (!rows.length) {
    head.innerHTML = '';
    body.innerHTML = `<tr><td colspan="99" class="empty-cell">Henüz kayıt yok — "Satır Ekle" ile veri girin veya Excel yükleyin</td></tr>`;
    return;
  }

  const columns = Object.keys(rows[0]);
  head.innerHTML = `<tr>${columns.map(c => `<th>${FIELD_LABELS[c] || c}</th>`).join('')}<th>İşlem</th></tr>`;
  body.innerHTML = rows.map((row, i) => `
    <tr>
      ${columns.map(c => `<td>${row[c] ?? ''}</td>`).join('')}
      <td class="row-actions">
        <button class="btn btn-ghost btn-sm" onclick="openDataEdit(${i})">Düzenle</button>
        <button class="btn btn-danger btn-sm" onclick="deleteDataRow(${i})">Sil</button>
      </td>
    </tr>
  `).join('');
}

function buildFormField(field, value) {
  const val = value ?? '';
  const attrs = field.required ? 'required' : '';
  const label = field.label || FIELD_LABELS[field.key] || field.key;

  if (field.type === 'select') {
    const options = (field.options || []).map(opt =>
      `<option value="${opt}" ${String(val) === opt ? 'selected' : ''}>${opt}</option>`
    ).join('');
    return `
      <label class="form-field">
        <span>${label}${field.required ? ' *' : ''}</span>
        <select name="${field.key}" ${attrs}>${options}</select>
      </label>`;
  }

  if (field.type === 'textarea') {
    return `
      <label class="form-field">
        <span>${label}${field.required ? ' *' : ''}</span>
        <textarea name="${field.key}" rows="3" ${attrs}>${val}</textarea>
      </label>`;
  }

  const inputType = field.type === 'number' ? 'number' : field.type === 'date' ? 'date' : 'text';
  const extra = [
    field.step ? `step="${field.step}"` : '',
    field.min !== undefined ? `min="${field.min}"` : '',
    field.max !== undefined ? `max="${field.max}"` : '',
  ].filter(Boolean).join(' ');

  return `
    <label class="form-field">
      <span>${label}${field.required ? ' *' : ''}</span>
      <input name="${field.key}" value="${val}" type="${inputType}" ${extra} ${attrs}>
    </label>`;
}

function openDataEdit(index) {
  dataEditIndex = index;
  const section = state.currentDataSection;
  const template = index !== null ? state.data[section][index] : { ...DATA_TEMPLATES[section] };
  const schema = state.fieldSchemas[section];

  document.getElementById('data-edit-title').textContent =
    index !== null ? `${DATA_SECTION_LABELS[section]} — Düzenle` : `${DATA_SECTION_LABELS[section]} — Yeni Kayıt`;

  if (schema?.length) {
    document.getElementById('data-edit-form').innerHTML = schema
      .map(field => buildFormField(field, template[field.key]))
      .join('');
  } else {
    document.getElementById('data-edit-form').innerHTML = Object.entries(template).map(([key, val]) => `
      <label class="form-field">
        <span>${FIELD_LABELS[key] || key}</span>
        <input name="${key}" value="${val ?? ''}" type="${typeof val === 'number' ? 'number' : 'text'}" step="any">
      </label>
    `).join('');
  }

  document.getElementById('data-edit-modal').classList.add('active');
}

function closeDataEdit() {
  document.getElementById('data-edit-modal').classList.remove('active');
  dataEditIndex = null;
}

async function saveDataRow(e) {
  e.preventDefault();
  const form = e.target;
  const section = state.currentDataSection;
  const schema = state.fieldSchemas[section];
  const row = {};

  new FormData(form).forEach((val, key) => {
    const field = schema?.find(f => f.key === key);
    const isNumber = field?.type === 'number' || typeof DATA_TEMPLATES[section][key] === 'number';
    row[key] = isNumber ? parseFloat(val) || 0 : val;
  });

  try {
    if (dataEditIndex !== null) {
      await api(`/api/v1/data/${section}/${dataEditIndex}`, { method: 'PUT', body: JSON.stringify({ row }) });
    } else {
      await api(`/api/v1/data/${section}`, { method: 'POST', body: JSON.stringify({ row }) });
    }
    showToast('Kayıt kaydedildi', 'success');
    closeDataEdit();
    await loadDataSection(section);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function deleteDataRow(index) {
  if (!confirm('Bu kaydı silmek istediğinize emin misiniz?')) return;
  try {
    await api(`/api/v1/data/${state.currentDataSection}/${index}`, { method: 'DELETE' });
    showToast('Kayıt silindi', 'info');
    await loadDataSection(state.currentDataSection);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function resetData() {
  if (!confirm('Demo verileri yüklensin mi? Mevcut veriler silinir.')) return;
  try {
    await api('/api/v1/data/reset', { method: 'POST' });
    showToast('Demo verileri yüklendi', 'success');
    await loadDataSection(state.currentDataSection);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  }
}

async function importFile(e, type) {
  const file = e.target.files[0];
  if (!file) return;

  const mode = document.getElementById('import-mode')?.value || 'replace';
  const formData = new FormData();
  formData.append('file', file);

  const labels = { excel: 'Excel', json: 'JSON', csv: 'CSV' };
  showLoading(`${labels[type]} içe aktarılıyor...`);

  let url = `/api/v1/data/import/${type}`;
  if (type === 'csv') url = `/api/v1/data/import/csv/${state.currentDataSection}`;

  try {
    const res = await fetch(`${url}?mode=${mode}`, { method: 'POST', body: formData });
    const result = await res.json();
    if (!res.ok) throw new Error(result.detail || 'İçe aktarma hatası');
    showToast(result.message, 'success');
    await loadDataSection(state.currentDataSection);
    await loadAll();
  } catch (err) {
    showToast(err.message, 'error');
  } finally {
    hideLoading();
    e.target.value = '';
  }
}

async function clearActions() {
  if (!confirm('Tüm aksiyonları temizlemek istediğinize emin misiniz?')) return;
  try {
    const result = await api('/api/v1/actions/clear', { method: 'DELETE' });
    showToast(result.message, 'info');
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function clearDigests() {
  if (!confirm('Tüm sabah özetlerini temizlemek istediğinize emin misiniz?')) return;
  try {
    const result = await api('/api/v1/digests/clear', { method: 'DELETE' });
    showToast(result.message, 'info');
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function resetTestEnvironment() {
  if (!confirm('Test ortamı sıfırlansın mı?\n\n• Demo operasyon verileri yüklenecek\n• Tüm bulgular, aksiyonlar ve özetler silinecek')) return;
  showLoading('Test ortamı sıfırlanıyor...');
  try {
    const result = await api('/api/v1/system/reset-test', { method: 'POST' });
    showToast(result.message, 'success');
    await loadDataSection(state.currentDataSection);
    await loadAll();
    navigateTo('overview');
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function runAllAgents() {
  showLoading('Tüm agentlar çalışıyor...');
  try {
    const result = await api('/api/v1/agents/run', { method: 'POST' });
    showToast(result.message, 'success');
    await loadAll();
    navigateTo('findings');
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function runAgent(agentId) {
  showLoading('Agent çalışıyor...');
  try {
    const result = await api(`/api/v1/agents/run/${agentId}`, { method: 'POST' });
    showToast(result.message, 'success');
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function approveAction(actionId, approved) {
  try {
    const result = await api('/api/v1/actions/approve', {
      method: 'POST',
      body: JSON.stringify({ action_id: actionId, approved }),
    });
    showToast(result.message, approved ? 'success' : 'info');
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

async function triggerDigest() {
  showLoading('Sabah özeti oluşturuluyor...');
  try {
    const result = await api('/api/v1/digest/trigger', { method: 'POST' });
    showToast(result.message, 'success');
    await loadAll();
    navigateTo('digests');
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    hideLoading();
  }
}

async function clearFindings() {
  if (!confirm('Tüm bulguları temizlemek istediğinize emin misiniz?')) return;
  try {
    const result = await api('/api/v1/findings/clear', { method: 'DELETE' });
    showToast(result.message, 'info');
    await loadAll();
  } catch (e) {
    showToast(e.message, 'error');
  }
}

function showToast(message, type = 'info') {
  const container = document.getElementById('toast-container');
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  toast.textContent = message;
  container.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; setTimeout(() => toast.remove(), 300); }, 3500);
}

function showLoading(text) {
  document.getElementById('loading-text').textContent = text;
  document.getElementById('loading-overlay').classList.add('active');
}

function hideLoading() {
  document.getElementById('loading-overlay').classList.remove('active');
}

function formatDate(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleString('tr-TR', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
}

function formatTime(iso) {
  if (!iso) return '—';
  return new Date(iso).toLocaleTimeString('tr-TR', { hour: '2-digit', minute: '2-digit' });
}

window.runAgent = runAgent;
window.runScenario = runScenario;
window.addToCart = addToCart;
window.changeCartQty = changeCartQty;
window.setCashierFilter = setCashierFilter;
window.openRecipeEditor = openRecipeEditor;
window.reverseSale = reverseSale;
window.openCatalogEdit = openCatalogEdit;
window.deleteCatalogRow = deleteCatalogRow;
window.toggleSupplierFavorite = toggleSupplierFavorite;
window.supplierMapsUrl = supplierMapsUrl;
window.approveAction = approveAction;
window.selectDigest = selectDigest;
window.navigateTo = navigateTo;
window.runMutfakAgent = runMutfakAgent;
window.renderMutfak = renderMutfak;
window.startKitchenEdit = startKitchenEdit;
window.saveKitchenEdit = saveKitchenEdit;
window.cancelKitchenEdit = cancelKitchenEdit;
window.openDataEdit = openDataEdit;
window.shiftCalendarMonth = shiftCalendarMonth;
window.gotoCalendarToday = gotoCalendarToday;
window.openCalendarDay = openCalendarDay;
window.closeCalendarDay = closeCalendarDay;
window.addCalendarNote = addCalendarNote;
window.addReservation = addReservation;
window.deleteCalendarNote = deleteCalendarNote;
window.deleteReservation = deleteReservation;
window.deleteDataRow = deleteDataRow;
