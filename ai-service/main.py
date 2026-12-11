import os
from datetime import datetime, timezone
import numpy as np
import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sklearn.linear_model import LinearRegression
from google import genai
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(
    title="Tel-U Coffee AI Forecasting Service",
    description="REST API Prediksi Stok Jangka Pendek (Linear Regression), Analisis Tren Bulanan Dinamis, & Rekomendasi Belanja (Gemini AI) - Tim SYNAPSIX (A26-CS023)",
    version="2.1.0"
)

# Izinkan akses dari Frontend & Backend (CORS)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = os.path.dirname(__file__)
DATA_DIR = os.path.join(BASE_DIR, "data")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

TARGET_ITEMS = [
    "Susu", "Kopi", "Krimer Bubuk", "Palm Sugar",
    "Syrup Fruitpunch", "Syrup Lemon", "SKM",
    "Bubuk Susu", "Syrup Strawberry", "Syrup Lychee", "Cup Plastik"
]

PCS_TO_GRAMS = {
    "Kopi": 1000,
    "Susu": 1000,
    "Bubuk": 1000,
    "Syrup": 750,
    "Evaporasi": 405,
    "Palm Sugar": 1000,
    "SKM": 1000,
    "Yakult": 325,
    "default": 1000
}


def get_gram_per_pcs(item_name: str) -> float:
    low = item_name.lower()
    for key, val in PCS_TO_GRAMS.items():
        if key != "default" and key.lower() in low:
            return val
    return PCS_TO_GRAMS["default"]


def load_datasets():
    """Membaca dan menyelaraskan 4 dataset dari tim Data Science."""
    df_usage = pd.read_csv(os.path.join(DATA_DIR, "synthetic_daily_usage.csv"))
    df_stok = pd.read_csv(os.path.join(DATA_DIR, "stok_telkop.csv"))
    df_gabungan = pd.read_csv(os.path.join(DATA_DIR, "data_gabungan.csv"))
    df_trx = pd.read_csv(os.path.join(DATA_DIR, "synthetic_transactions.csv"))

    df_usage["tanggal"] = pd.to_datetime(df_usage["tanggal"])
    df_stok["tanggal"] = pd.to_datetime(df_stok["tanggal"])
    df_stok["item"] = df_stok["item"].str.strip()
    df_gabungan["tanggal"] = pd.to_datetime(df_gabungan["tanggal"])

    # Gabungkan total_transaksi sebagai pemakaian harian Cup Plastik
    df_usage = df_usage.merge(
        df_gabungan[["tanggal", "total_transaksi"]],
        on="tanggal",
        how="left"
    ).rename(columns={"total_transaksi": "Cup Plastik"})

    df_usage = df_usage.sort_values("tanggal").reset_index(drop=True)
    df_usage["day_of_week"] = df_usage["tanggal"].dt.dayofweek
    df_usage["is_saturday"] = (df_usage["day_of_week"] == 5).astype(int)

    # Ambil sisa stok terakhir per bahan dalam gram/ml
    latest_stok = df_stok.sort_values("tanggal").groupby("item").last().reset_index()
    latest_stok["stok_gram"] = latest_stok.apply(
        lambda r: r["stok"] * get_gram_per_pcs(r["item"]), axis=1
    )
    stok_map = dict(zip(latest_stok["item"], latest_stok["stok_gram"]))

    # Insight transaksi: Top 5 Menu Terlaris & 3 Jam Tersibuk
    top_menus = df_trx["menu"].value_counts().head(5).to_dict()
    df_trx["hour"] = [int(str(x).split(":")[0]) for x in df_trx["jam"]]
    peak_hours = [f"{int(h):02d}:00" for h in df_trx["hour"].value_counts().head(3).index.tolist()]

    return df_usage, stok_map, top_menus, peak_hours


def compute_monthly_trend(df_usage: pd.DataFrame, stok_map: dict):
    """Membandingkan otomatis 2 bulan terakhir dan menghitung proyeksi restock 1 bulan (26 hari kerja)."""
    df_temp = df_usage.copy()
    df_temp["periode_bulan"] = df_temp["tanggal"].dt.to_period("M")
    daftar_bulan = sorted(df_temp["periode_bulan"].unique())

    bulan_terbaru = daftar_bulan[-1]
    bulan_sebelumnya = daftar_bulan[-2] if len(daftar_bulan) >= 2 else None

    periode_info = (
        f"{bulan_sebelumnya} vs {bulan_terbaru}"
        if bulan_sebelumnya is not None
        else f"{bulan_terbaru} (baru tersedia 1 bulan data)"
    )

    monthly_rows = []
    for idx, item in enumerate(TARGET_ITEMS, start=1):
        avg_curr = df_temp[df_temp["periode_bulan"] == bulan_terbaru][item].mean()

        if bulan_sebelumnya is not None:
            avg_prev = df_temp[df_temp["periode_bulan"] == bulan_sebelumnya][item].mean()
            growth_pct = ((avg_curr - avg_prev) / avg_prev * 100) if avg_prev > 0 else 0.0
        else:
            avg_prev = avg_curr
            growth_pct = 0.0

        if growth_pct >= 5:
            arah_tren = "NAIK"
        elif growth_pct <= -5:
            arah_tren = "TURUN"
        else:
            arah_tren = "STABIL"

        raw_growth = ((avg_curr - avg_prev) / avg_prev) if avg_prev > 0 else 0.0
        adj_growth = np.clip(raw_growth, -0.2, 0.2)
        proj_daily_next_month = avg_curr * (1 + adj_growth)

        # 26 hari operasional per bulan (Minggu libur) + 15% buffer
        need_1_month = proj_daily_next_month * 26
        curr_stok = 100.0 if item == "Cup Plastik" else float(stok_map.get(item, 0))
        unit = "pcs" if item == "Cup Plastik" else "gr/ml"
        rec_1_month = max(0, int(np.ceil(need_1_month * 1.15 - curr_stok)))

        monthly_rows.append({
            "ingredient_id": idx,
            "ingredient_name": item,
            "unit": unit,
            "prev_month_daily_avg": round(float(avg_prev), 1),
            "curr_month_daily_avg": round(float(avg_curr), 1),
            "trend_percentage": f"{growth_pct:+.1f}%",
            "trend_direction": arah_tren,
            "estimated_monthly_need": int(np.ceil(need_1_month)),
            "recommended_monthly_restock": rec_1_month
        })

    return periode_info, monthly_rows


def generate_ai_summary(
    df_forecast: pd.DataFrame,
    df_monthly: pd.DataFrame,
    periode_info: str,
    top_menus: dict,
    peak_hours: list,
    days: int
) -> str:
    """Menghasilkan ringkasan prioritas belanja jangka pendek & bulanan via Gemini API."""
    if not GEMINI_API_KEY:
        return "Ringkasan AI belum aktif (GEMINI_API_KEY belum diatur di .env). Silakan lihat tabel prediksi."

    top_menu_str = ", ".join([f"{k} ({v} cup)" for k, v in top_menus.items()])
    peak_hour_str = ", ".join(peak_hours)

    prompt = f"""
Kamu adalah asisten manajemen inventaris cerdas untuk kafe kampus "Tel-U Coffee Purwokerto".
Pola operasional: Senin–Jumat ramai (mahasiswa kuliah), Sabtu cukup sepi, Minggu libur.
5 Menu Terlaris: {top_menu_str}.
Jam Paling Sibuk: pukul {peak_hour_str} WIB.

1) Hasil prediksi kebutuhan jangka pendek ({days} hari kerja ke depan - Model Linear Regression):
{df_forecast.to_string(index=False)}

2) Hasil analisis tren penjualan bulanan ({periode_info}) & proyeksi kebutuhan 1 bulan (26 hari kerja):
{df_monthly.to_string(index=False)}

Tugas kamu:
1. Buat ringkasan kondisi stok saat ini secara singkat (maksimal 2 kalimat), kaitkan dengan menu terlaris.
2. Urutkan daftar belanja mendesak ({days} hari ke depan) berdasarkan prioritas: mulai dari status CRITICAL, lalu WARNING. Sebutkan nama bahan, jumlah rekomendasi restock, dan satuannya.
3. Berikan ringkasan rencana belanja 1 bulan ke depan (26 hari kerja) berdasarkan tren penjualan ({periode_info}): soroti bahan yang trennya NAIK agar kuota belanjanya ditambah, dan ingatkan bahan yang trennya TURUN agar tidak overstock.
4. Berikan 1 saran operasional konkret terkait waktu restock sebelum jam sibuk ({peak_hour_str} WIB) agar kasir tidak membatalkan pesanan.

Gunakan bahasa Indonesia yang profesional, ringkas, dan langsung bisa dipraktikkan oleh Manajer Operasional.
"""
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        return response.text or "Rekomendasi AI belum tersedia saat ini."
    except Exception as e:
        urgent = df_forecast[df_forecast["alert_status"].isin(["CRITICAL", "WARNING"])]
        items_str = ", ".join(
            f"{r['ingredient_name']} (+{r['recommended_restock']} {r['unit']})"
            for _, r in urgent.iterrows()
        )
        return (
            f"[Fallback - Gemini API tidak tersedia: {e}] "
            f"Prioritas restock sebelum jam sibuk ({peak_hour_str} WIB): {items_str or 'Semua stok aman'}."
        )


@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "Tel-U Coffee AI Forecasting Service",
        "version": "2.1.0"
    }


@app.get("/api/ai/forecast")
def get_stock_forecast(
    days: int = Query(default=6, ge=1, le=30, description="Jumlah hari kerja yang diprediksi (default 6 hari = Senin-Sabtu)"),
    include_ai_summary: bool = Query(default=True, description="Sertakan ringkasan rekomendasi belanja dari Gemini AI")
):
    try:
        df_usage, stok_map, top_menus, peak_hours = load_datasets()
    except FileNotFoundError as e:
        return {
            "status": "error",
            "message": f"File dataset tidak ditemukan: {e}",
            "data": [],
            "monthly_trend_data": []
        }

    if df_usage["tanggal"].nunique() < 7:
        return {
            "status": "insufficient_data",
            "message": "Data riwayat transaksi belum mencukupi untuk melakukan prediksi (minimal 7 hari data).",
            "data": [],
            "monthly_trend_data": []
        }

    features = ["day_of_week", "is_saturday", "lag_1", "rolling_mean_6"]
    results = []

    for idx, item in enumerate(TARGET_ITEMS, start=1):
        sub = df_usage[["tanggal", "day_of_week", "is_saturday", item]].copy()
        sub["lag_1"] = sub[item].shift(1)
        sub["rolling_mean_6"] = sub[item].shift(1).rolling(window=6).mean()
        sub = sub.dropna()

        if len(sub) < 5:
            continue

        model = LinearRegression().fit(sub[features], sub[item])
        pred_daily = max(1.0, round(float(model.predict(sub[features].tail(1))[0]), 2))

        curr_stok = 100.0 if item == "Cup Plastik" else float(stok_map.get(item, 0))
        unit = "pcs" if item == "Cup Plastik" else "gr/ml"
        days_left = round(curr_stok / pred_daily, 1)

        target_stock = pred_daily * days * 1.2
        recommended_restock = max(0, int(np.ceil(target_stock - curr_stok)))

        if days_left <= 1.0:
            alert_status = "CRITICAL"
        elif days_left <= 3.0:
            alert_status = "WARNING"
        else:
            alert_status = "SAFE"

        results.append({
            "ingredient_id": idx,
            "ingredient_name": item,
            "unit": unit,
            "current_stock": curr_stok,
            "predicted_daily_usage": pred_daily,
            "days_until_empty": days_left,
            "recommended_restock": recommended_restock,
            "alert_status": alert_status
        })

    periode_info, monthly_results = compute_monthly_trend(df_usage, stok_map)

    df_forecast = pd.DataFrame(results)
    df_monthly = pd.DataFrame(monthly_results)

    ai_summary = (
        generate_ai_summary(df_forecast, df_monthly, periode_info, top_menus, peak_hours, days)
        if include_ai_summary else None
    )

    return {
        "status": "success",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "model_used": "Linear Regression",
        "forecast_days": days,
        "monthly_trend_period": periode_info,
        "transaction_insights": {
            "top_5_menus": top_menus,
            "peak_hours_wib": peak_hours
        },
        "ai_recommendation": ai_summary,
        "data": results,
        "monthly_trend_data": monthly_results
    }