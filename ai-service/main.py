import os
from datetime import datetime, timezone
from typing import List, Optional

import numpy as np
import pandas as pd
from dotenv import load_dotenv
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from google import genai
from pydantic import BaseModel, Field
from sklearn.linear_model import LinearRegression

load_dotenv()

app = FastAPI(
    title="Tel-U Coffee AI Forecasting Service",
    description=(
        "REST API Prediksi Stok Jangka Pendek (Linear Regression), Analisis Tren Bulanan Dinamis, "
        "& Rekomendasi Belanja (Gemini AI) - Mode Baseline & Hybrid Real-Time - Tim SYNAPSIX (A26-CS023)"
    ),
    version="2.2.0",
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
    "Bubuk Susu", "Syrup Strawberry", "Syrup Lychee", "Cup Plastik",
]

ID_TO_ITEM = {idx: name for idx, name in enumerate(TARGET_ITEMS, start=1)}
ITEM_LOWER_MAP = {name.lower(): name for name in TARGET_ITEMS}

PCS_TO_GRAMS = {
    "Kopi": 1000,
    "Susu": 1000,
    "Bubuk": 1000,
    "Syrup": 750,
    "Evaporasi": 405,
    "Palm Sugar": 1000,
    "SKM": 1000,
    "Yakult": 325,
    "default": 1000,
}


# ==========================================
# Pydantic Schemas untuk Hybrid Real-Time POST
# ==========================================
class StockItemInput(BaseModel):
    ingredient_id: Optional[int] = Field(default=None, ge=1, le=11, description="ID bahan baku (1-11)")
    ingredient_name: Optional[str] = Field(default=None, description="Nama bahan baku (opsional jika ID diisi)")
    current_stock: float = Field(..., ge=0, description="Stok terkini di database (gr/ml, atau pcs untuk Cup Plastik)")


class DailyUsageInput(BaseModel):
    date: str = Field(..., description="Tanggal pemakaian format YYYY-MM-DD")
    ingredient_id: Optional[int] = Field(default=None, ge=1, le=11, description="ID bahan baku (1-11)")
    ingredient_name: Optional[str] = Field(default=None, description="Nama bahan baku (opsional jika ID diisi)")
    used_amount: float = Field(..., ge=0, description="Total pemakaian bahan pada tanggal tersebut")


class TransactionInput(BaseModel):
    timestamp: str = Field(..., description="Waktu transaksi (ISO 8601 seperti 2026-12-11T10:15:00 atau jam HH:MM)")
    menu_name: str = Field(..., min_length=1, description="Nama menu yang terjual")
    qty: int = Field(default=1, ge=1, description="Jumlah cup terjual")


class ForecastRequest(BaseModel):
    days: int = Field(default=6, ge=1, le=30, description="Jumlah hari kerja yang diprediksi (default 6 hari = Senin-Sabtu)")
    include_ai_summary: bool = Field(default=True, description="Sertakan ringkasan rekomendasi belanja dari Gemini AI")
    current_stocks: List[StockItemInput] = Field(
        default_factory=list,
        description="Daftar stok terkini dari database Full-Stack untuk menimpa stok baseline",
    )
    recent_daily_usages: List[DailyUsageInput] = Field(
        default_factory=list,
        description="Log pemakaian bahan harian terbaru dari database untuk digabung ke baseline",
    )
    recent_transactions: List[TransactionInput] = Field(
        default_factory=list,
        description="Log transaksi kasir terbaru untuk memperbarui top menu & jam sibuk",
    )

    model_config = {
        "json_schema_extra": {
            "example": {
                "days": 6,
                "include_ai_summary": True,
                "current_stocks": [
                    {"ingredient_id": 1, "current_stock": 8500},
                    {"ingredient_id": 2, "current_stock": 500},
                    {"ingredient_id": 11, "current_stock": 35},
                ],
                "recent_daily_usages": [
                    {"date": "2026-12-11", "ingredient_id": 1, "used_amount": 3500},
                    {"date": "2026-12-11", "ingredient_id": 2, "used_amount": 2400},
                ],
                "recent_transactions": [
                    {"timestamp": "2026-12-11T10:15:00", "menu_name": "Americano", "qty": 3},
                    {"timestamp": "2026-12-11T11:20:00", "menu_name": "Creamy Burnt Butterscohts", "qty": 5},
                ],
            }
        }
    }


# ==========================================
# Helper Functions
# ==========================================
def get_gram_per_pcs(item_name: str) -> float:
    low = item_name.lower()
    for key, val in PCS_TO_GRAMS.items():
        if key != "default" and key.lower() in low:
            return val
    return PCS_TO_GRAMS["default"]


def resolve_item_name(ingredient_id: Optional[int], ingredient_name: Optional[str]) -> Optional[str]:
    """Mencocokkan bahan baku berdasarkan ID (1-11) atau nama bahan (case-insensitive)."""
    if ingredient_id is not None and ingredient_id in ID_TO_ITEM:
        return ID_TO_ITEM[ingredient_id]
    if ingredient_name:
        return ITEM_LOWER_MAP.get(ingredient_name.strip().lower())
    return None


def parse_hour(ts: str) -> Optional[int]:
    """Mengambil jam (0-23) dari string ISO timestamp maupun format HH:MM."""
    ts = str(ts).strip()
    if not ts:
        return None
    try:
        dt = pd.to_datetime(ts)
        return int(dt.hour)
    except Exception:
        pass
    try:
        hour = int(ts.split(":")[0])
        if 0 <= hour <= 23:
            return hour
    except Exception:
        pass
    return None


def load_datasets():
    """Membaca dan menyelaraskan 4 dataset baseline dari tim Data Science."""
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
        how="left",
    ).rename(columns={"total_transaksi": "Cup Plastik"})

    df_usage = df_usage.sort_values("tanggal").reset_index(drop=True)
    df_usage["day_of_week"] = df_usage["tanggal"].dt.dayofweek
    df_usage["is_saturday"] = (df_usage["day_of_week"] == 5).astype(int)

    # Ambil sisa stok terakhir per bahan dalam gram/ml (Cup Plastik default 100 pcs)
    latest_stok = df_stok.sort_values("tanggal").groupby("item").last().reset_index()
    latest_stok["stok_gram"] = latest_stok.apply(
        lambda r: r["stok"] * get_gram_per_pcs(r["item"]), axis=1
    )
    stok_map = dict(zip(latest_stok["item"], latest_stok["stok_gram"]))
    stok_map["Cup Plastik"] = 100.0

    # Siapkan dataframe transaksi baseline
    df_trx_clean = pd.DataFrame({
        "menu": df_trx["menu"].astype(str).str.strip(),
        "hour": [parse_hour(x) for x in df_trx["jam"]],
        "qty": 1,
    })

    return df_usage, stok_map, df_trx_clean


def merge_realtime_data(
    df_usage: pd.DataFrame,
    stok_map: dict,
    df_trx: pd.DataFrame,
    current_stocks: List[StockItemInput],
    recent_daily_usages: List[DailyUsageInput],
    recent_transactions: List[TransactionInput],
):
    """Menggabungkan data real-time dari DB Full-Stack ke atas baseline historis."""
    stocks_updated = 0
    for entry in current_stocks:
        item_name = resolve_item_name(entry.ingredient_id, entry.ingredient_name)
        if item_name:
            stok_map[item_name] = float(entry.current_stock)
            stocks_updated += 1

    daily_usages_added = 0
    if recent_daily_usages:
        grouped_usages = {}
        for entry in recent_daily_usages:
            item_name = resolve_item_name(entry.ingredient_id, entry.ingredient_name)
            if not item_name:
                continue
            try:
                tgl = pd.to_datetime(entry.date).normalize()
            except Exception:
                continue
            grouped_usages.setdefault(tgl, {})
            grouped_usages[tgl][item_name] = grouped_usages[tgl].get(item_name, 0.0) + float(entry.used_amount)
            daily_usages_added += 1

        new_rows = []
        existing_dates = set(df_usage["tanggal"].dt.normalize())
        for tgl, item_amounts in sorted(grouped_usages.items()):
            if tgl in existing_dates:
                mask = df_usage["tanggal"].dt.normalize() == tgl
                for item_name, amount in item_amounts.items():
                    df_usage.loc[mask, item_name] = amount
            else:
                row = {
                    "tanggal": tgl,
                    "day_of_week": int(tgl.dayofweek),
                    "is_saturday": int(tgl.dayofweek == 5),
                }
                for item_name, amount in item_amounts.items():
                    row[item_name] = amount
                new_rows.append(row)

        if new_rows:
            df_new = pd.DataFrame(new_rows)
            df_usage = pd.concat([df_usage, df_new], ignore_index=True)
            df_usage = df_usage.sort_values("tanggal").reset_index(drop=True)
            df_usage["day_of_week"] = df_usage["tanggal"].dt.dayofweek
            df_usage["is_saturday"] = (df_usage["day_of_week"] == 5).astype(int)

    transactions_added = 0
    if recent_transactions:
        trx_rows = []
        for entry in recent_transactions:
            trx_rows.append({
                "menu": entry.menu_name.strip(),
                "hour": parse_hour(entry.timestamp),
                "qty": int(entry.qty),
            })
            transactions_added += 1
        if trx_rows:
            df_trx = pd.concat([df_trx, pd.DataFrame(trx_rows)], ignore_index=True)

    # Hitung Top 5 Menu Terlaris & 3 Jam Tersibuk dari data gabungan
    top_menus = (
        df_trx.groupby("menu")["qty"]
        .sum()
        .sort_values(ascending=False)
        .head(5)
        .astype(int)
        .to_dict()
    )
    valid_hours = df_trx.dropna(subset=["hour"])
    peak_hours = [
        f"{int(h):02d}:00"
        for h in valid_hours.groupby("hour")["qty"]
        .sum()
        .sort_values(ascending=False)
        .head(3)
        .index.tolist()
    ]

    meta_updates = {
        "stocks_updated": stocks_updated,
        "daily_usages_added": daily_usages_added,
        "transactions_added": transactions_added,
    }
    return df_usage, stok_map, top_menus, peak_hours, meta_updates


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
        item_df = df_temp.dropna(subset=[item])
        if item_df.empty:
            continue

        avg_curr = item_df[item_df["periode_bulan"] == bulan_terbaru][item].mean()
        if pd.isna(avg_curr):
            # Jika bulan terbaru hanya berisi update parsial untuk bahan lain, pakai bulan valid terakhir bahan ini
            last_valid_month = item_df["periode_bulan"].max()
            avg_curr = item_df[item_df["periode_bulan"] == last_valid_month][item].mean()

        if bulan_sebelumnya is not None:
            avg_prev = item_df[item_df["periode_bulan"] == bulan_sebelumnya][item].mean()
            if pd.isna(avg_prev):
                avg_prev = avg_curr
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
        curr_stok = float(stok_map.get(item, 0))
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
            "recommended_monthly_restock": rec_1_month,
        })

    return periode_info, monthly_rows


def generate_ai_summary(
    df_forecast: pd.DataFrame,
    df_monthly: pd.DataFrame,
    periode_info: str,
    top_menus: dict,
    peak_hours: list,
    days: int,
) -> str:
    """Menghasilkan ringkasan prioritas belanja jangka pendek & bulanan via Gemini API."""
    if not GEMINI_API_KEY:
        return "Ringkasan AI belum aktif (GEMINI_API_KEY belum diatur). Silakan lihat tabel prediksi."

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
        # Cetak detail error hanya di log server agar tampilan dashboard tetap bersih
        print(f"[Gemini Fallback Error] {e}")
        urgent = df_forecast[df_forecast["alert_status"].isin(["CRITICAL", "WARNING"])]
        items_str = ", ".join(
            f"**{r['ingredient_name']}** (+{r['recommended_restock']} {r['unit']})"
            for _, r in urgent.iterrows()
        )
        return (
            f"**Rekomendasi Cepat (Mode Fallback):** Prioritas restock sebelum jam sibuk "
            f"({peak_hour_str} WIB): {items_str or 'Semua stok saat ini dalam kondisi aman'}."
        )


def run_forecast_pipeline(
    days: int,
    include_ai_summary: bool,
    current_stocks: Optional[List[StockItemInput]] = None,
    recent_daily_usages: Optional[List[DailyUsageInput]] = None,
    recent_transactions: Optional[List[TransactionInput]] = None,
):
    try:
        df_usage, stok_map, df_trx = load_datasets()
    except FileNotFoundError as e:
        return {
            "status": "error",
            "message": f"File dataset tidak ditemukan: {e}",
            "data": [],
            "monthly_trend_data": [],
        }

    df_usage, stok_map, top_menus, peak_hours, meta_updates = merge_realtime_data(
        df_usage=df_usage,
        stok_map=stok_map,
        df_trx=df_trx,
        current_stocks=current_stocks or [],
        recent_daily_usages=recent_daily_usages or [],
        recent_transactions=recent_transactions or [],
    )

    if df_usage["tanggal"].nunique() < 7:
        return {
            "status": "insufficient_data",
            "message": "Data riwayat transaksi belum mencukupi untuk melakukan prediksi (minimal 7 hari data).",
            "data": [],
            "monthly_trend_data": [],
        }

    features = ["day_of_week", "is_saturday", "lag_1", "rolling_mean_6"]
    results = []

    for idx, item in enumerate(TARGET_ITEMS, start=1):
        sub = df_usage[["tanggal", "day_of_week", "is_saturday", item]].dropna(subset=[item]).copy()
        sub["lag_1"] = sub[item].shift(1)
        sub["rolling_mean_6"] = sub[item].shift(1).rolling(window=6).mean()
        sub = sub.dropna()

        if len(sub) < 5:
            continue

        model = LinearRegression().fit(sub[features], sub[item])
        pred_daily = max(1.0, round(float(model.predict(sub[features].tail(1))[0]), 2))

        curr_stok = float(stok_map.get(item, 0))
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
            "alert_status": alert_status,
        })

    periode_info, monthly_results = compute_monthly_trend(df_usage, stok_map)

    df_forecast = pd.DataFrame(results)
    df_monthly = pd.DataFrame(monthly_results)

    ai_summary = (
        generate_ai_summary(df_forecast, df_monthly, periode_info, top_menus, peak_hours, days)
        if include_ai_summary
        else None
    )

    is_hybrid = any(meta_updates.values())

    return {
        "status": "success",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "data_source_mode": "hybrid_realtime" if is_hybrid else "historical_baseline",
        "realtime_updates_applied": meta_updates,
        "model_used": "Linear Regression",
        "forecast_days": days,
        "monthly_trend_period": periode_info,
        "transaction_insights": {
            "top_5_menus": top_menus,
            "peak_hours_wib": peak_hours,
        },
        "ai_recommendation": ai_summary,
        "data": results,
        "monthly_trend_data": monthly_results,
    }


# ==========================================
# API Endpoints
# ==========================================
@app.get("/")
def health_check():
    return {
        "status": "ok",
        "service": "Tel-U Coffee AI Forecasting Service",
        "version": "2.2.0",
    }


@app.get("/api/ai/ingredients")
def list_ingredients():
    """Daftar referensi 11 bahan baku beserta ID resmi untuk sinkronisasi database Full-Stack."""
    return {
        "status": "success",
        "ingredients": [
            {
                "ingredient_id": idx,
                "ingredient_name": item,
                "unit": "pcs" if item == "Cup Plastik" else "gr/ml",
            }
            for idx, item in enumerate(TARGET_ITEMS, start=1)
        ],
    }


@app.get("/api/ai/forecast")
def get_stock_forecast(
    days: int = Query(default=6, ge=1, le=30, description="Jumlah hari kerja yang diprediksi (default 6 hari = Senin-Sabtu)"),
    include_ai_summary: bool = Query(default=True, description="Sertakan ringkasan rekomendasi belanja dari Gemini AI"),
):
    """Mode baseline: membaca data historis Tel-U Coffee (cocok untuk testing & fallback saat DB masih kosong)."""
    return run_forecast_pipeline(days=days, include_ai_summary=include_ai_summary)


@app.post("/api/ai/forecast")
def post_realtime_stock_forecast(payload: ForecastRequest):
    """Mode Hybrid Real-Time: menggabungkan stok & transaksi terbaru dari DB Full-Stack ke baseline historis."""
    return run_forecast_pipeline(
        days=payload.days,
        include_ai_summary=payload.include_ai_summary,
        current_stocks=payload.current_stocks,
        recent_daily_usages=payload.recent_daily_usages,
        recent_transactions=payload.recent_transactions,
    )