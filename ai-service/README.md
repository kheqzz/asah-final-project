# Tel-U Coffee AI Forecasting Service (v2.1.0)

REST API layanan kecerdasan buatan untuk **Tim SYNAPSIX (A26-CS023)** yang menyediakan:
1. **Prediksi Kebutuhan Stok Jangka Pendek** menggunakan model **Linear Regression** untuk 11 bahan baku utama (status `CRITICAL`, `WARNING`, dan `SAFE`).
2. **Analisis Tren Bulanan Dinamis** (perbandingan otomatis 2 bulan terakhir yang tersedia di data beserta estimasi restock 26 hari kerja).
3. **Insight Transaksi** (Top 5 menu terlaris & jam sibuk operasional).
4. **Rekomendasi Belanja & Operasional (Generative AI)** berbasis **Gemini API** dengan mekanisme *fallback* otomatis.

---

## Live Deployment (Production)

* **Base URL:** `https://asah-final-project-production.up.railway.app`
* **Interactive Swagger Docs:** `https://asah-final-project-production.up.railway.app/docs`

---

## Dokumentasi Endpoint

### 1. Health Check
Mengecek apakah server AI aktif.
```http
GET /
```

### 2. Prediksi Stok, Tren Bulanan & Rekomendasi AI
```http
GET /api/ai/forecast?days=6&include_ai_summary=true
```

#### Query Parameters
| Parameter | Tipe | Default | Rentang | Keterangan |
| :--- | :--- | :--- | :--- | :--- |
| `days` | `integer` | `6` | `1` – `30` | Jumlah hari kerja yang diprediksi (`6` = Senin–Sabtu). |
| `include_ai_summary` | `boolean` | `true` | `true` / `false` | Sertakan teks rekomendasi belanja dari Gemini AI. Set `false` jika butuh respons super cepat tanpa memanggil LLM. |

#### Contoh Request (`curl`)
```bash
curl -X GET "[https://asah-final-project-production.up.railway.app/api/ai/forecast?days=6&include_ai_summary=true](https://asah-final-project-production.up.railway.app/api/ai/forecast?days=6&include_ai_summary=true)" \
  -H "accept: application/json"
```

#### Contoh Integrasi Frontend (`JavaScript / Fetch`)
```javascript
const AI_BASE_URL = "[https://asah-final-project-production.up.railway.app](https://asah-final-project-production.up.railway.app)";

export async function getStockForecast(days = 6, includeAiSummary = true) {
  const res = await fetch(
    `${AI_BASE_URL}/api/ai/forecast?days=${days}&include_ai_summary=${includeAiSummary}`
  );
  if (!res.ok) throw new Error(`AI Service error: ${res.status}`);
  return await res.json();
}
```

> **Catatan untuk Frontend:** Field `ai_recommendation` dikembalikan dalam format **Markdown** (mengandung `**bold**`, `*italic*`, dan `\n`). Disarankan merendernya menggunakan library seperti `react-markdown` agar tampilan laporan rapi di dashboard.

#### Struktur Response (`200 OK`)
```json
{
  "status": "success",
  "generated_at": "2026-12-11T15:52:30.986710+00:00",
  "model_used": "Linear Regression",
  "forecast_days": 6,
  "monthly_trend_period": "2026-09 vs 2026-10",
  "transaction_insights": {
    "top_5_menus": {
      "Creamy Burnt Butterscohts": 472,
      "Americano": 268
    },
    "peak_hours_wib": ["11:00", "12:00", "10:00"]
  },
  "ai_recommendation": "Halo! Sebagai asisten manajemen inventaris Tel-U Coffee Purwokerto...",
  "data": [
    {
      "ingredient_id": 1,
      "ingredient_name": "Susu",
      "unit": "gr/ml",
      "current_stock": 3000,
      "predicted_daily_usage": 3231.61,
      "days_until_empty": 0.9,
      "recommended_restock": 20268,
      "alert_status": "CRITICAL"
    }
  ],
  "monthly_trend_data": [
    {
      "ingredient_id": 1,
      "ingredient_name": "Susu",
      "unit": "gr/ml",
      "prev_month_daily_avg": 2408.8,
      "curr_month_daily_avg": 2634.6,
      "trend_percentage": "+9.4%",
      "trend_direction": "NAIK",
      "estimated_monthly_need": 74921,
      "recommended_monthly_restock": 83160
    }
  ]
}
```

#### Keterangan Status & Tren
* **`alert_status`:** `CRITICAL` (stok habis < 2 hari), `WARNING` (stok habis < 3 hari), `SAFE` (stok aman).
* **`trend_direction`:** `NAIK` (konsumsi meningkat signifikan), `STABIL`, `TURUN` (kurangi pembelian untuk mencegah *overstock*).

---

## Menjalankan Secara Lokal

1. Masuk ke folder `ai-service` dan buat *virtual environment*:
   ```bash
   cd ai-service
   python -m venv venv
   ```
2. Aktifkan *virtual environment*:
   * **Windows (PowerShell):** `.\venv\Scripts\activate`
   * **macOS / Linux:** `source venv/bin/activate`
3. Install dependensi:
   ```bash
   pip install -r requirements.txt
   ```
4. Buat file `.env` di dalam folder `ai-service/` dan isi API key Gemini:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```
5. Jalankan server FastAPI:
   ```bash
   uvicorn main:app --reload --port 8000
   ```
   Akses dokumentasi lokal di `http://127.0.0.1:8000/docs`.

---

## Struktur Folder
```text
ai-service/
├── data/                         # Dataset transaksi, pemakaian harian, & stok
├── notebooks/                    # Notebook eksperimen & evaluasi model ML (Colab)
├── main.py                       # Aplikasi FastAPI, model ML, & integrasi Gemini AI
├── requirements.txt              # Daftar dependensi Python
├── .gitignore                    # Mengabaikan .env dan venv/
└── README.md                     # Dokumentasi API & panduan integrasi
```