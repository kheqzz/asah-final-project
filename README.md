# Tel-U Coffee Smart Inventory & AI Forecasting

**Capstone Project Asah 2026 (led by Dicoding, supported by GoTo)**  
**Tim:** SYNAPSIX · **ID Tim:** `A26-CS023`  
**Mitra UMKM:** Tel-U Coffee Purwokerto *(Food & Beverage)*

---

## 1. Deskripsi Singkat Proyek

**Judul Use Case:** *Digitalisasi Pencatatan dan Pemantauan Stok Bahan Baku Real-Time untuk Menekan Angka Pembatalan Pesanan*

Tel-U Coffee Purwokerto melayani transaksi dengan sistem *pay-first* di area kampus Telkom University Purwokerto dengan trafik tinggi pada hari Senin–Jumat. Sebelumnya, pengecekan dan pelaporan stok bahan baku masih dilakukan secara manual melalui WhatsApp saat *closing shift*, sehingga kasir tidak memiliki visibilitas stok *real-time* dan kerap menerima pesanan yang bahan bakunya telah habis.

Proyek ini menghadirkan aplikasi web kasir dan manajemen inventaris *end-to-end* yang terintegrasi dengan analitik dan *AI forecasting*:
- **Full-Stack (Web POS & Inventaris):** Pencatatan pesanan kasir, pemotongan stok bahan baku otomatis (*auto-deduct*) secara atomik sesuai komposisi resep, penguncian otomatis menu saat bahan habis (*auto-lock*), antrean barista *real-time*, serta pencatatan *restock* yang langsung mengaktifkan kembali menu.
- **Data Science:** *Data wrangling* daftar menu & takaran resep UMKM, pembangkitan data simulasi berbasis pola operasional kampus, analisis tren konsumsi bahan baku, jam sibuk, serta menu terlaris.
- **AI Service (Forecasting & Gen AI):** Prediksi kebutuhan 6 hari kerja untuk 33 bahan baku menggunakan **Linear Regression** dengan mode **Hybrid Real-Time**, pemetaan status peringatan dini (`CRITICAL`, `WARNING`, `SAFE`), proyeksi tren bulanan 26 hari, serta rekomendasi prioritas belanja berbasis **Gemini 2.5 Flash** dengan mekanisme *fallback* otomatis.

---

## 2. Tautan Layanan Live & Dokumentasi

| Layanan / Artefak | Tautan | Keterangan |
| :--- | :--- | :--- |
| **Aplikasi Web Live (Frontend)** | [https://frontend-tel-u-coffe-purwokerto.vercel.app](https://frontend-tel-u-coffe-purwokerto.vercel.app) | Antarmuka responsif untuk Kasir, Barista, dan Manajer (Vercel) |
| **AI Service & Swagger UI** | [https://asah-final-project-production.up.railway.app/docs](https://asah-final-project-production.up.railway.app/docs) | FastAPI v2.3.0 interaktif di Railway *(permintaan awal dapat mengalami cold start beberapa detik)* |
| **Backend REST API** | `[Ganti dengan URL Backend Render, mis. https://<service>.onrender.com]` | Express 5 + Prisma 7 + PostgreSQL Supabase (Render) |
| **Artefak Model AI (Google Drive)** | `https://drive.google.com/drive/folders/1UBgtvnUI5Y11eCdI5fmY6tLdHvxevYM9?usp=drive_link` | Model *baseline* terlatih (`.joblib`/`.pkl`), dataset latih sintetis, & metrik evaluasi |

> **Catatan Akses Akun Demo:** Kredensial akun uji untuk peran *Kasir*, *Barista*, dan *Manajer* tidak dicantumkan di repositori demi keamanan data dan diserahkan melalui kanal terbatas kepada asesor/UMKM.

---

## 3. Arsitektur & Tech Stack

```text
[Frontend: React 19 + Vite 8 + Tailwind v4 (Vercel)]
                        │  REST API (Cookie HttpOnly + CSRF HMAC)
                        ▼
[Backend: Express 5 + Prisma 7 + Joi (Render)] ◄──► [PostgreSQL (Supabase)]
                        │  REST API (POST /api/ai/forecast)
                        ▼
[AI Service: Python FastAPI v2.3.0 (Railway)]
   ├── Scikit-Learn (Linear Regression - Hybrid Real-Time)
   └── Google Gemini 2.5 Flash API (+ Fallback Otomatis)
```

---

## 4. Struktur Repositori

```text
asah-final-project/
├── telu-coffee-frontend/   # Aplikasi web React + Vite + Tailwind (Kasir, Barista, Stok, Forecast)
│   ├── src/components/     # KasirView, BaristaView, StokView, ForecastView
│   ├── src/services/       # Integrasi REST API (api.js)
│   └── README.md           # Dokumentasi khusus Frontend
├── backend/                # REST API Express + Prisma + Joi + Unit Tests
│   ├── .env.example        # Template variabel environment Backend
│   └── README.md           # Dokumentasi khusus Backend
├── ai-service/             # Layanan FastAPI v2.3.0 (Forecasting ML + Gemini 2.5 Flash)
│   ├── main.py             # Entry point API & logika Hybrid Real-Time
│   ├── data/               # Dataset baseline & pemetaan 33 bahan baku
│   ├── notebooks/          # Tel_U_Coffee_AI_forecasting.ipynb
│   ├── .env.example        # Template variabel environment AI Service
│   ├── requirements.txt    # Dependensi Python AI Service
│   └── README.md           # Dokumentasi AI, perbandingan model, & kontrak API
├── data-science/           # Eksplorasi data, preprocessing, & analisis DS
│   ├── data/               # Menu/resep UMKM & dataset simulasi
│   ├── final_project_preprocessing.ipynb
│   ├── data_analysis.ipynb
│   ├── forecasting_6_hari_restok_bahan.ipynb
│   ├── forecasting_harian_per_bahan.ipynb
│   ├── predict_restock.py
│   └── dashboard_restock.py
├── requirements.txt        # Dependensi Python root
└── README.md               # Dokumentasi utama proyek
```

---

## 5. Dataset & Tautan Model AI

### Sumber & Keterbatasan Data
1. **Data Primer UMKM:** Daftar menu dan komposisi resep dasar bahan baku (`Menu Tel-U Coffee.docx`, `Data Stok Telkop.xlsx`) diperoleh atas izin PIC Tel-U Coffee Purwokerto khusus untuk Capstone Asah 2026 (tidak mencakup data omzet/keuangan rahasia maupun data pribadi pelanggan).
2. **Data Dummy / Sintetis:** Dataset transaksi dan pemakaian harian (`synthetic_transactions.csv`, `synthetic_daily_usage.csv`, `stok_telkop.csv`, `data_gabungan.csv`) dibuat oleh tim berdasarkan resep aktual UMKM dan pola jam ramai kampus karena data penjualan riil bersifat rahasia. Hasil proyeksi bersifat simulasi operasional dan bukan laporan penjualan nyata UMKM.

### Tautan & Mekanisme Model Machine Learning
- **Tautan Google Drive Model:** `https://drive.google.com/drive/folders/1UBgtvnUI5Y11eCdI5fmY6tLdHvxevYM9?usp=drive_link` *(akses Viewer telah diberikan ke `capstone@student.devacademy.id`)*.
- **Cara Memuat & Menggunakan Model:** Pada layanan produksi (`ai-service/main.py`), model **Linear Regression** dilatih secara dinamis (*on-the-fly*) dengan menggabungkan data *baseline* historis dan riwayat pemakaian 14 hari terbaru dari Backend (mode *Hybrid Real-Time*). Artefak model *baseline* terlatih (`.joblib`/`.pkl`) tetap disediakan pada tautan Google Drive di atas untuk keperluan verifikasi dan replikasi. Detail preprocessing, pembagian data, serta perbandingan evaluasi model dapat dilihat pada [`ai-service/README.md`](./ai-service/README.md) dan [`ai-service/notebooks/Tel_U_Coffee_AI_forecasting.ipynb`](./ai-service/notebooks/Tel_U_Coffee_AI_forecasting.ipynb).

---

## 6. Petunjuk Setup Environment & Cara Menjalankan Aplikasi

### Prasyarat
- **Node.js** v20+ dan **npm**
- **Python** 3.11+ dan **pip**
- **PostgreSQL** (lokal atau *cloud* seperti Supabase)
- **Gemini API Key** *(opsional untuk ringkasan AI; jika kosong, sistem otomatis menggunakan teks fallback)*

### Langkah 1: Clone Repositori
```bash
git clone https://github.com/kheqzz/asah-final-project.git
cd asah-final-project
```

### Langkah 2: Jalankan AI Service (`ai-service/`)
```bash
cd ai-service
python -m venv venv

# Aktivasi virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1
# Aktivasi virtual environment (macOS / Linux)
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```
Isi `GEMINI_API_KEY` pada `ai-service/.env` *(jangan pernah meng-commit file `.env`)*, lalu jalankan server:
```bash
uvicorn main:app --reload --port 8000
```
Dokumentasi Swagger lokal dapat diakses di `http://localhost:8000/docs`.

### Langkah 3: Jalankan Backend (`backend/`)
Buka terminal baru dari folder root:
```bash
cd backend
npm install
cp .env.example .env
```
Sesuaikan variabel pada `backend/.env` (`DATABASE_URL`, `AI_SERVICE_URL=http://localhost:8000`, `FRONTEND_URL=http://localhost:5173`, serta *secret* autentikasi & CSRF). Setelah itu jalankan migrasi database dan server:
```bash
npx prisma generate
npx prisma migrate deploy
npm run dev
```
Untuk menjalankan pengujian *unit test* backend:
```bash
npm test
```

### Langkah 4: Jalankan Frontend (`telu-coffee-frontend/`)
Buka terminal baru dari folder root:
```bash
cd telu-coffee-frontend
npm install
```
Buat file `.env` (mengacu pada `.env.example` jika tersedia) dengan URL backend lokal (`VITE_API_URL=http://localhost:5000` atau sesuai port backend), lalu jalankan:
```bash
npm run dev
```
Akses aplikasi melalui browser pada URL lokal yang ditampilkan Vite (umumnya `http://localhost:5173`).

---

## 7. Ringkasan Endpoint AI Service (`v2.3.0`)

| Method | Endpoint | Fungsi |
| :--- | :--- | :--- |
| `GET` | `/` | *Health check* status layanan AI |
| `GET` | `/api/ai/ingredients` | Mengambil daftar & pemetaan ID 33 bahan baku |
| `GET` | `/api/ai/forecast` | Prediksi stok berbasis dataset *baseline* |
| `POST` | `/api/ai/forecast` | Prediksi mode **Hybrid Real-Time** (menerima `current_stocks`, `recent_daily_usages`, `recent_transactions`) |

---

## 8. Petunjuk Penggunaan Singkat

1. **Peran Kasir (`KasirView`):** Login sebagai Kasir → pilih menu berstatus *Tersedia* ke keranjang → selesaikan transaksi. Saldo bahan baku otomatis terpotong sesuai resep, dan menu yang bahan bakunya habis langsung terkunci (*Habis*).
2. **Peran Barista (`BaristaView`):** Login sebagai Barista → pantau antrean pesanan masuk secara *real-time* → perbarui status pengerjaan minuman hingga selesai.
3. **Peran Manajer Operasional (`StokView` & `ForecastView`):**
   - Buka **Manajemen Stok** untuk memantau sisa bahan (`gr`, `ml`, `pcs`) dan mencatat *restock* manual (menu yang sebelumnya terkunci otomatis aktif kembali).
   - Buka **Dasbor AI Forecast** untuk melihat grafik proyeksi kebutuhan 6 hari, status `CRITICAL`/`WARNING`/`SAFE`, tren bulanan 26 hari, jam sibuk, Top 5 menu, serta rekomendasi prioritas belanja dari AI.

---

## 9. Ringkasan Pengujian

- **Pengujian Teknis & API:** 13 *unit test* backend, *build*, dan *lint* seluruhnya lolos; keempat *endpoint* AI terverifikasi `200 OK` termasuk validasi konsistensi satuan (`gr/ml` & `pcs`).
- **Pengujian Fungsional End-to-End:** Seluruh alur inti berstatus **PASS** lintas 3 peran pengguna (validasi keranjang kosong/input tidak valid, *auto-deduct* stok, penguncian otomatis menu habis, *restock* manual, dan *fallback* AI).

---

## 10. Tim Pengembang — SYNAPSIX (`A26-CS023`)

| ID Peserta | Nama | Learning Path |
| :--- | :--- | :--- |
| `ae120b6y1294` | Mukhammad Ari Trianirto | Next-Gen AI Engineer |
| `fs421b6x1715` | Teriana Halawa | AI Full-Stack Developer |
| `fs421b6y0965` | Maulana Fadhil Muzakhi | AI Full-Stack Developer |
| `ds182b6y0713` | Hanif Saifuddin | Data Science Specialist |
| `ds120b6x0564` | Farah Azizah | Data Science Specialist |