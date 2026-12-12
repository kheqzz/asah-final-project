# Tel-U Coffee AI Forecasting Service (v2.3.0)

REST API layanan kecerdasan buatan untuk **Tim SYNAPSIX (A26-CS023)** dengan arsitektur **Hybrid Real-Time** dan deteksi bahan baku dinamis (**33 bahan baku**) yang menyediakan:
1. **Prediksi Kebutuhan Stok Jangka Pendek** menggunakan model **Linear Regression** untuk seluruh bahan baku di dataset (status `CRITICAL`, `WARNING`, dan `SAFE`), termasuk penanganan aman untuk bahan dengan pemakaian harian `0`.
2. **Analisis Tren Bulanan Dinamis** (perbandingan otomatis 2 bulan terakhir beserta estimasi restock 26 hari kerja).
3. **Insight Transaksi** (Top 5 menu terlaris & 3 jam tersibuk operasional).
4. **Rekomendasi Belanja & Operasional (Generative AI)** berbasis **Gemini API** dengan mekanisme *fallback* otomatis.

---

## Live Deployment (Production)

* **Base URL:** `https://asah-final-project-production.up.railway.app`
* **Interactive Swagger Docs:** `https://asah-final-project-production.up.railway.app/docs`

---

## Dokumentasi Endpoint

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

## Struktur Response (`200 OK`)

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