# Tel-U Coffee AI Forecasting Service (v2.3.0)

REST API layanan kecerdasan buatan untuk **Tim SYNAPSIX (A26-CS023)** pada Capstone Project Asah 2026 (Mitra UMKM: **Tel-U Coffee Purwokerto**). Layanan ini menerapkan arsitektur **Hybrid Real-Time** dengan deteksi dinamis untuk **33 bahan baku** yang menyediakan:
1. **Prediksi Kebutuhan Stok Jangka Pendek (6 Hari Kerja)** menggunakan **Linear Regression** untuk seluruh 33 bahan baku (status `CRITICAL`, `WARNING`, dan `SAFE`), termasuk penanganan aman untuk bahan dengan pemakaian harian `0`.
2. **Analisis Tren Bulanan Dinamis** (perbandingan otomatis 2 bulan terakhir beserta proyeksi restock 26 hari kerja).
3. **Insight Transaksi** (Top 5 menu terlaris & 3 jam tersibuk operasional WIB).
4. **Rekomendasi Belanja & Operasional (Generative AI)** berbasis **Google Gemini 2.5 Flash API** dengan mekanisme *fallback* otomatis.

---

## 1. Permasalahan, Pengguna Sasaran, & Kondisi Sebelumnya

* **Permasalahan yang Diselesaikan:** Kafe kesulitan memprediksi kebutuhan restock bahan baku secara akurat sesuai pola keramaian kampus, sehingga rentan mengalami kehabisan bahan (*stockout*) di jam sibuk yang memicu pembatalan pesanan maupun belanja berlebih (*overstock*).
* **Pengguna Sasaran:** **Manajer Operasional** (untuk perencanaan belanja & pantauan tren stok) serta **Kasir/Barista** secara tidak langsung (untuk menjamin ketersediaan bahan baku di jam sibuk).
* **Penanganan Sebelum Solusi:** Pengecekan sisa bahan baku (kopi, susu, *cup* plastik, dll.) dilakukan secara manual dan baru dilaporkan lewat WhatsApp saat *closing shift*, sementara penentuan jumlah belanja masih mengandalkan intuisi tanpa data riwayat pemakaian terstruktur.

---

## 2. Sumber Data, API, & Library

| Komponen | Sumber / Pustaka | Keterangan & Batasan |
| :--- | :--- | :--- |
| **Data Primer UMKM** | Daftar menu & komposisi resep (`stok_telkop.csv` dari olahan data Tel-U Coffee Purwokerto) | Diperoleh atas izin PIC UMKM khusus untuk Capstone 2026; tidak mencakup data omzet atau data pribadi pelanggan. |
| **Data Simulasi (Sintetis)** | `synthetic_daily_usage.csv`, `synthetic_transactions.csv`, `data_gabungan.csv` (disiapkan oleh tim Data Science A26-CS023) | Disintesis berdasarkan resep aktual UMKM dan pola operasional kampus (53 hari operasional, Senin–Sabtu, Minggu libur) karena data omzet riil bersifat rahasia. |
| **Framework & ML Libraries** | Python 3.11, `FastAPI`, `Uvicorn`, `Pydantic`, `Pandas`, `NumPy`, `Scikit-Learn` | Pustaka *open-source* untuk *preprocessing*, pelatihan model regresi, dan *REST API serving*. |
| **Generative AI API** | `google-genai` (**Gemini 2.5 Flash**) | API model *proprietary* sebagai fitur tambahan penyusun ringkasan prioritas belanja (dilengkapi teks *fallback* otomatis jika kuota/jaringan terkendala). |

---

## 3. Preprocessing, Evaluasi Model, & Tautan Model AI

### Tahapan Preprocessing Data
1. Penyeragaman tipe data `tanggal` ke format `datetime` dan pembersihan spasi berlebih pada nama bahan baku (`str.strip()`).
2. Penggabungan kolom `total_transaksi` dari `data_gabungan.csv` sebagai pemakaian harian `Cup Plastik` (`pcs`), serta standarisasi satuan bahan baku (`gr/ml` dan `pcs`).
3. Pemeriksaan *missing values* (`0` nilai hilang pada 53 hari operasional) dan pengurutan kronologis.
4. *Feature engineering* deret waktu: `day_of_week`, `is_saturday`, `lag_1` (pemakaian 1 hari sebelumnya), dan `rolling_mean_6` (rata-rata bergerak 6 hari operasional).
5. Pembagian data berbasis urutan waktu (*time-based split* **80% latih / 20% uji**) untuk mencegah kebocoran data (*data leakage*).

### Perbandingan Performa Model
Evaluasi dilakukan pada data uji yang sama (pemakaian harian bahan utama **Kopi** dalam gram) dengan metrik **MAE** dan **RMSE**:

| Model | MAE (gram) | RMSE (gram) |
| :--- | :---: | :---: |
| 6-Day Moving Average *(Baseline)* | 331.67 | 395.86 |
| **Linear Regression *(Terpilih)*** | **253.27** | **320.70** |
| Random Forest Regressor (`n_estimators=100, max_depth=4`) | 250.84 | 325.65 |

**Alasan Pemilihan Model Terbaik (`Linear Regression`):**
* Menghasilkan **RMSE terendah (`320.70` gram)** sehingga lebih stabil dan tidak rentan terhadap lonjakan galat besar pada fluktuasi pemakaian harian.
* Selisih MAE terhadap Random Forest sangat tipis (`~2,43` gram), namun jauh lebih tahan terhadap *overfitting* pada dataset berukuran 53 hari operasional.
* Ringan dan cepat untuk dilatih ulang secara dinamis (*on-the-fly*) pada arsitektur **Hybrid Real-Time** di server *free-tier* Railway.

Detail eksperimen lengkap tersedia pada notebook [`notebooks/Tel_U_Coffee_AI_forecasting.ipynb`](./notebooks/Tel_U_Coffee_AI_forecasting.ipynb).

### Tautan Model AI (Google Drive)
* **Google Drive Folder Model AI:** `https://drive.google.com/drive/folders/1UBgtvnUI5Y11eCdI5fmY6tLdHvxevYM9?usp=drive_link` *(akses Viewer diberikan kepada `capstone@student.devacademy.id`)*.
* **Cara Memuat Model:** Pada layanan produksi (`main.py`), model Linear Regression dilatih secara dinamis (*on-the-fly*) mengikuti pembaruan data *Hybrid Real-Time* dari database Backend. Artefak model *baseline* terlatih (`baseline_linear_regression_models.joblib`) disediakan di Google Drive untuk keperluan verifikasi dan replikasi menggunakan `joblib.load(...)`.

---

## 4. Live Deployment (Production)

* **Base URL:** `https://asah-final-project-production.up.railway.app`
* **Interactive Swagger Docs:** `https://asah-final-project-production.up.railway.app/docs`

---

## 5. Dokumentasi Endpoint

### 1. Health Check
```http
GET /
```

### 2. Daftar Referensi Seluruh Bahan Baku (Untuk Seeding DB)
Mengembalikan seluruh **33 bahan baku** beserta `ingredient_id` resmi (`1`–`33`) dan satuannya (`gr/ml` atau `pcs`) untuk sinkronisasi tabel `ingredients` di database Full-Stack.
```http
GET /api/ai/ingredients
```

### 3. Prediksi Stok — Mode Hybrid Real-Time (Utama untuk Integrasi DB)
Menggabungkan stok terkini dan transaksi/pemakaian terbaru dari database Full-Stack ke atas baseline historis, lalu melatih ulang prediksi secara *real-time*. Semua field di body bersifat **opsional** (aman meskipun database masih kosong atau baru berisi data *dummy*).

```http
POST /api/ai/forecast
Content-Type: application/json
```

#### Contoh Request Body
```json
{
  "days": 6,
  "include_ai_summary": true,
  "current_stocks": [
    { "ingredient_id": 1, "current_stock": 8500 },
    { "ingredient_id": 2, "current_stock": 500 },
    { "ingredient_id": 11, "current_stock": 35 }
  ],
  "recent_daily_usages": [
    { "date": "2026-12-11", "ingredient_id": 1, "used_amount": 3500 },
    { "date": "2026-12-11", "ingredient_id": 2, "used_amount": 2400 }
  ],
  "recent_transactions": [
    { "timestamp": "2026-12-11T10:15:00", "menu_name": "Americano", "qty": 3 },
    { "timestamp": "2026-12-11T11:20:00", "menu_name": "Creamy Burnt Butterscohts", "qty": 5 }
  ]
}
```
*(Catatan: Selain `ingredient_id`, payload juga menerima `ingredient_name` secara case-insensitive).*

#### Contoh Integrasi (`JavaScript / Fetch`)
```javascript
const AI_BASE_URL = "[https://asah-final-project-production.up.railway.app](https://asah-final-project-production.up.railway.app)";

export async function getRealtimeStockForecast(payload) {
  const res = await fetch(`${AI_BASE_URL}/api/ai/forecast`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`AI Service error: ${res.status}`);
  return await res.json();
}
```

### 4. Prediksi Stok — Mode Baseline (Testing & Fallback)
Membaca dataset historis Tel-U Coffee tanpa input tambahan.
```http
GET /api/ai/forecast?days=6&include_ai_summary=true
```

| Parameter | Tipe | Default | Rentang | Keterangan |
| :--- | :--- | :--- | :--- | :--- |
| `days` | `integer` | `6` | `1` – `30` | Jumlah hari kerja yang diprediksi (`6` = Senin–Sabtu). |
| `include_ai_summary` | `boolean` | `true` | `true` / `false` | Sertakan teks rekomendasi belanja dari Gemini AI. Set `false` untuk respons instan tanpa memanggil LLM. |

---

## 6. Struktur Response (`200 OK`)

Struktur respons `GET` dan `POST` identik:
* **`data_source_mode`**: `"hybrid_realtime"` (jika ada input dari DB) atau `"historical_baseline"`.
* **`total_ingredients`**: Jumlah total bahan baku yang diproses (`33`).
* **`realtime_updates_applied`**: Jumlah `stocks_updated`, `daily_usages_added`, dan `transactions_added` yang diterapkan.
* **`data`**: Array seluruh bahan baku berisi `current_stock`, `predicted_daily_usage`, `days_until_empty`, `recommended_restock`, dan `alert_status` (`CRITICAL`, `WARNING`, `SAFE`).
  * **Catatan UI:** Bahan dengan `predicted_daily_usage: 0` mengembalikan `"days_until_empty": null` dan `"recommended_restock": 0` — tampilkan sebagai `"-"` atau `"Tidak terpakai"` di Frontend.
* **`monthly_trend_data`**: Perbandingan rata-rata harian 2 bulan terakhir (`trend_percentage`, `trend_direction`: `NAIK`/`STABIL`/`TURUN`, dan `recommended_monthly_restock`).
* **`transaction_insights`**: `top_5_menus` dan `peak_hours_wib`.
* **`ai_recommendation`**: Teks rekomendasi dalam format **Markdown** (disarankan dirender di Frontend menggunakan `react-markdown`).

---

## 7. Menjalankan Secara Lokal

1. Masuk ke folder `ai-service` dan buat *virtual environment*:
   ```bash
   cd ai-service
   python -m venv venv
   ```
2. Aktifkan *virtual environment*:
   * **Windows (PowerShell):** `.\venv\Scripts\Activate.ps1`
   * **macOS / Linux:** `source venv/bin/activate`
3. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```
4. Salin `.env.example` menjadi `.env` di dalam folder `ai-service/` dan isi API key Gemini:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
5. Jalankan server FastAPI:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   Akses dokumentasi lokal di `http://127.0.0.1:8000/docs`.