import os
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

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
        "& Rekomendasi Belanja (Gemini AI) - Dynamic All Ingredients & Hybrid Real-Time - Tim SYNAPSIX (A26-CS023)"
    ),
    version="2.3.0",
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

# Urutan prioritas awal agar ID 1-11 tetap konsisten; bahan lain di dataset otomatis menyusul setelahnya
PRIMARY_ITEM_ORDER = [
    "Susu", "Kopi", "Krimer Bubuk", "Palm Sugar",
    "Syrup Fruitpunch", "Syrup Lemon", "SKM",
    "Bubuk Susu", "Syrup Strawberry", "Syrup Lychee", "Cup Plastik",
]

NON_INGREDIENT_COLS = {
    "tanggal", "date", "hari", "day_of_week", "is_saturday", "unnamed: 0"
}

PCS_KEYWORDS = {"cup", "gelas", "sedotan", "straw", "lid", "tutup", "pcs"}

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
    ingredient_id: Optional[int] = Field(default=None, ge=1, description="ID bahan baku sesuai GET /api/ai/ingredients")
    ingredient_name: Optional[str] = Field(default=None, description="Nama bahan baku (opsional jika ID diisi)")
    current_stock: float = Field(..., ge=0, description="Stok terkini di database (gr/ml, atau pcs untuk item kemasan)")


class DailyUsageInput(BaseModel):
    date: str = Field(..., description="Tanggal pemakaian format YYYY-MM-DD")
    ingredient_id: Optional[int] = Field(default=None, ge=1, description="ID bahan baku sesuai GET /api/ai/ingredients")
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
def is_pcs_item(item_name: str) -> bool:
    words = set(re.findall(r"[a-z]+", item_name.lower()))
    return bool(words & PCS_KEYWORDS)


def get_item_unit(item_name: str) -> str:
    return "pcs" if is_pcs_item(item_name) else "gr/ml"


def get_gram_per_pcs(item_name: str) -> float:
    low = item_name.lower()
    for key, val in PCS_TO_GRAMS.items():
        if key != "default" and key.lower() in low:
            return val
    return PCS_TO_GRAMS["default"]


def resolve_item_name(
    ingredient_id: Optional[int],
    ingredient_name: Optional[str],
    id_to_item: Dict[int, str],
    item_lower_map: Dict[str, str],
) -> Optional[str]:
    """Mencocokkan bahan baku berdasarkan ID atau nama bahan (case-insensitive)."""
    if ingredient_id is not None and ingredient_id in id_to_item:
        return id_to_item[ingredient_id]
    if ingredient_name:
        return item_lower_map.get(ingredient_name.strip().lower())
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


def load_datasets() -> Tuple[pd.DataFrame, Dict[str, float], pd.DataFrame, List[str]]:
    """Membaca seluruh bahan baku secara dinamis dari 4 dataset baseline."""
    df_usage = pd.read_csv(os.path.join(DATA_DIR, "synthetic_daily_usage.csv"))
    df_stok = pd.read_csv(os.path.join(DATA_DIR, "stok_telkop.csv"))
    df_gabungan = pd.read_csv(os.path.join(DATA_DIR, "data_gabungan.csv"))
    df_trx = pd.read_csv(os.path.join(DATA_DIR, "synthetic_transactions.csv"))

    df_usage.columns = [str(c).strip() for c in df_usage.columns]
    df_usage["tanggal"] = pd.to_datetime(df_usage["tanggal"])
    df_stok["tanggal"] = pd.to_datetime(df_stok["tanggal"])
    df_stok["item"] = df_stok["item"].astype(str).str.strip()
    df_gabungan["tanggal"] = pd.to_datetime(df_gabungan["tanggal"])

    # Gabungkan total_transaksi sebagai pemakaian harian Cup Plastik
    if "Cup Plastik" not in df_usage.columns and "total_transaksi" in df_gabungan.columns:
        df_usage = df_usage.merge(
            df_gabungan[["tanggal", "total_transaksi"]],
            on="tanggal",
            how="left",
        ).rename(columns={"total_transaksi": "Cup Plastik"})

    # Deteksi seluruh kolom bahan di synthetic_daily_usage.csv
    usage_items = [
        col for col in df_usage.columns
        if col.lower() not in NON_INGREDIENT_COLS
    ]

    # Ambil sisa stok terakhir per bahan
    latest_stok = df_stok.sort_values("tanggal").groupby("item").last().reset_index()
    latest_stok["stok_converted"] = latest_stok.apply(
        lambda r: float(r["stok"]) if is_pcs_item(r["item"]) else float(r["stok"]) * get_gram_per_pcs(r["item"]),
        axis=1,
    )
    stok_map_raw = dict(zip(latest_stok["item"], latest_stok["stok_converted"]))

    # Susun daftar semua bahan secara konsisten (ID 1-11 dulu, lalu bahan lain dari usage & stok)
    seen_lower: Dict[str, str] = {}
    all_items: List[str] = []

    def register_item(name: str):
        key = name.strip().lower()
        if key and key not in seen_lower:
            seen_lower[key] = name.strip()
            all_items.append(name.strip())

    # 1. Prioritaskan urutan 11 bahan awal yang ada di data
    usage_lower_lookup = {c.lower(): c for c in usage_items}
    stok_lower_lookup = {k.lower(): k for k in stok_map_raw.keys()}

    for item in PRIMARY_ITEM_ORDER:
        low = item.lower()
        if low in usage_lower_lookup:
            register_item(usage_lower_lookup[low])
        elif low in stok_lower_lookup:
            register_item(stok_lower_lookup[low])

    # 2. Tambahkan bahan lain dari synthetic_daily_usage.csv (urut abjad)
    for col in sorted(usage_items, key=lambda x: x.lower()):
        register_item(col)

    # 3. Tambahkan bahan lain dari stok_telkop.csv yang belum ada di usage (usage dianggap 0)
    for item in sorted(stok_map_raw.keys(), key=lambda x: x.lower()):
        if item.lower() not in seen_lower:
            register_item(item)

    # Pastikan semua bahan punya kolom numerik di df_usage dan nilai stok di stok_map
    stok_map: Dict[str, float] = {}
    stok_lower_values = {k.lower(): v for k, v in stok_map_raw.items()}

    for item in all_items:
        if item not in df_usage.columns:
            df_usage[item] = 0.0
        else:
            df_usage[item] = pd.to_numeric(df_usage[item], errors="coerce").fillna(0.0)

        if item.lower() in stok_lower_values:
            stok_map[item] = float(stok_lower_values[item.lower()])
        elif item == "Cup Plastik":
            stok_map[item] = 100.0
        else:
            stok_map[item] = 0.0

    df_usage = df_usage.sort_values("tanggal").reset_index(drop=True)
    df_usage["day_of_week"] = df_usage["tanggal"].dt.dayofweek
    df_usage["is_saturday"] = (df_usage["day_of_week"] == 5).astype(int)

    # Siapkan dataframe transaksi baseline
    df_trx_clean = pd.DataFrame({
        "menu": df_trx["menu"].astype(str).str.strip(),
        "hour": [parse_hour(x) for x in df_trx["jam"]],
        "qty": 1,
    })

    return df_usage, stok_map, df_trx_clean, all_items


def merge_realtime_data(
    df_usage: pd.DataFrame,
    stok_map: dict,
    df_trx: pd.DataFrame,
    all_items: List[str],
    current_stocks: List[StockItemInput],
    recent_daily_usages: List[DailyUsageInput],
    recent_transactions: List[TransactionInput],
):
    """Menggabungkan data real-time dari DB Full-Stack ke atas baseline historis."""
    id_to_item = {idx: name for idx, name in enumerate(all_items, start=1)}
    item_lower_map = {name.lower(): name for name in all_items}

    stocks_updated = 0
    for entry in current_stocks:
        item_name = resolve_item_name(entry.ingredient_id, entry.ingredient_name, id_to_item, item_lower_map)
        if item_name:
            stok_map[item_name] = float(entry.current_stock)
            stocks_updated += 1

    daily_usages_added = 0
    if recent_daily_usages:
        grouped_usages: Dict[pd.Timestamp, Dict[str, float]] = {}
        for entry in recent_daily_usages:
            item_name = resolve_item_name(entry.ingredient_id, entry.ingredient_name, id_to_item, item_lower_map)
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


def compute_monthly_trend(df_usage: pd.DataFrame, stok_map: dict, all_items: List[str]):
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
    for idx, item in enumerate(all_items, start=1):
        item_df = df_temp.dropna(subset=[item])
        if item_df.empty:
            continue

        avg_curr = item_df[item_df["periode_bulan"] == bulan_terbaru][item].mean()
        if pd.isna(avg_curr):
            last_valid_month = item_df["periode_bulan"].max()
            avg_curr = item_df[item_df["periode_bulan"] == last_valid_month][item].mean()

        if bulan_sebelumnya is not None:
            avg_prev = item_df[item_df["periode_bulan"] == bulan_sebelumnya][item].mean()
            if pd.isna(avg_prev):
                avg_prev = avg_curr
            if avg_prev > 0:
                growth_pct = (avg_curr - avg_prev) / avg_prev * 100
                raw_growth = (avg_curr - avg_prev) / avg_prev
            elif avg_curr > 0:
                growth_pct = 100.0
                raw_growth = 0.2
            else:
                growth_pct = 0.0
                raw_growth = 0.0
        else:
            avg_prev = avg_curr
            growth_pct = 0.0
            raw_growth = 0.0

        if growth_pct >= 5:
            arah_tren = "NAIK"
        elif growth_pct <= -5:
            arah_tren = "TURUN"
        else:
            arah_tren = "STABIL"

        adj_growth = np.clip(raw_growth, -0.2, 0.2)
        proj_daily_next_month = max(0.0, avg_curr * (1 + adj_growth))

        # 26 hari operasional per bulan (Minggu libur) + 15% buffer
        need_1_month = proj_daily_next_month * 26
        curr_stok = float(stok_map.get(item, 0))
        unit = get_item_unit(item)
        rec_1_month = 0 if need_1_month <= 0 else max(0, int(np.ceil(need_1_month * 1.15 - curr_stok)))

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


def clean_plain_text(text: str) -> str:
    """Membersihkan sisa simbol Markdown agar rapi saat dirender sebagai plain text."""
    # Hapus heading markdown (### Judul -> Judul)
    text = re.sub(r"^\s*#{1,6}\s*", "", text, flags=re.MULTILINE)
    # Hapus bold/italic (**teks** atau *teks* -> teks)
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"(?<!\w)\*(.+?)\*(?!\w)", r"\1", text)
    # Ubah bullet markdown (* item atau - item) menjadi bullet rapi (• item)
    text = re.sub(r"^(\s*)[*-]\s+", r"\1• ", text, flags=re.MULTILINE)
    # Rapikan baris kosong berlebihan (maksimal 1 baris kosong antar bagian)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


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

    df_forecast_display = df_forecast.copy()
    df_forecast_display["days_until_empty"] = df_forecast_display["days_until_empty"].apply(
        lambda x: "Tidak terpakai" if pd.isna(x) else x
    )

    prompt = f"""
Kamu adalah asisten manajemen inventaris cerdas untuk kafe kampus "Tel-U Coffee Purwokerto".
Pola operasional: Senin–Jumat ramai (mahasiswa kuliah), Sabtu cukup sepi, Minggu libur.
5 Menu Terlaris: {top_menu_str}.
Jam Paling Sibuk: pukul {peak_hour_str} WIB.

1) Hasil prediksi kebutuhan jangka pendek ({days} hari kerja ke depan - Model Linear Regression):
{df_forecast_display.to_string(index=False)}

2) Hasil analisis tren penjualan bulanan ({periode_info}) & proyeksi kebutuhan 1 bulan (26 hari kerja):
{df_monthly.to_string(index=False)}

Tugas kamu:
Tulis laporan ringkas yang langsung siap ditampilkan di dashboard operasional (TANPA kalimat sapaan pembuka seperti "Halo!" atau penutup).
WAJIB ikuti aturan format berikut:
- JANGAN gunakan simbol Markdown apa pun (dilarang keras memakai **, *, #, _, atau backtick).
- Gunakan format persis seperti struktur di bawah ini dengan bullet simbol "•":

1. RINGKASAN KONDISI STOK
(Maksimal 2 kalimat singkat, kaitkan dengan menu terlaris.)

2. DAFTAR BELANJA MENDESAK ({days} HARI KE DEPAN)
• [CRITICAL] Nama Bahan: restock X satuan
• [WARNING] Nama Bahan: restock X satuan
(Urutkan dari CRITICAL lalu WARNING. Abaikan bahan yang pemakaian hariannya 0.)

3. RENCANA BELANJA 1 BULAN ({periode_info})
• Tren NAIK (Tambah Kuota): sebutkan bahan utama yang naik signifikan beserta rekomendasi restock-nya.
• Tren TURUN / Tidak Terpakai (Hindari Overstock): sebutkan bahan yang turun atau pemakaiannya 0 agar pembelian disesuaikan/dihentikan.

4. SARAN OPERASIONAL
(1 kalimat konkret terkait waktu restock sebelum jam sibuk {peak_hour_str} WIB agar kasir tidak membatalkan pesanan.)

Gunakan bahasa Indonesia yang profesional, padat, dan langsung bisa dipraktikkan oleh Manajer Operasional.
"""
    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
        )
        raw_text = response.text or "Rekomendasi AI belum tersedia saat ini."
        return clean_plain_text(raw_text)
    except Exception as e:
        print(f"[Gemini Fallback Error] {e}")
        urgent = df_forecast[df_forecast["alert_status"].isin(["CRITICAL", "WARNING"])]
        items_str = ", ".join(
            f"{r['ingredient_name']} (+{r['recommended_restock']} {r['unit']})"
            for _, r in urgent.iterrows()
        )
        return (
            f"REKOMENDASI CEPAT (MODE FALLBACK)\n"
            f"• Prioritas restock sebelum jam sibuk ({peak_hour_str} WIB): "
            f"{items_str or 'Semua stok saat ini dalam kondisi aman'}."
        )


def run_forecast_pipeline(
    days: int,
    include_ai_summary: bool,
    current_stocks: Optional[List[StockItemInput]] = None,
    recent_daily_usages: Optional[List[DailyUsageInput]] = None,
    recent_transactions: Optional[List[TransactionInput]] = None,
):
    try:
        df_usage, stok_map, df_trx, all_items = load_datasets()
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
        all_items=all_items,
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

    for idx, item in enumerate(all_items, start=1):
        sub = df_usage[["tanggal", "day_of_week", "is_saturday", item]].dropna(subset=[item]).copy()
        sub["lag_1"] = sub[item].shift(1)
        sub["rolling_mean_6"] = sub[item].shift(1).rolling(window=6).mean()
        sub = sub.dropna()

        if len(sub) < 5:
            pred_daily = round(float(max(0.0, df_usage[item].mean())), 2)
        else:
            model = LinearRegression().fit(sub[features], sub[item])
            pred_daily = max(0.0, round(float(model.predict(sub[features].tail(1))[0]), 2))

        curr_stok = float(stok_map.get(item, 0))
        unit = get_item_unit(item)

        if pred_daily <= 0.0:
            days_left = None
            recommended_restock = 0
            alert_status = "SAFE"
        else:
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

    periode_info, monthly_results = compute_monthly_trend(df_usage, stok_map, all_items)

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
        "total_ingredients": len(results),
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
        "version": "2.3.0",
    }


@app.get("/api/ai/ingredients")
def list_ingredients():
    """Daftar referensi seluruh bahan baku beserta ID resmi untuk sinkronisasi database Full-Stack."""
    try:
        _, _, _, all_items = load_datasets()
    except FileNotFoundError as e:
        return {
            "status": "error",
            "message": f"File dataset tidak ditemukan: {e}",
            "total_ingredients": 0,
            "ingredients": [],
        }

    return {
        "status": "success",
        "total_ingredients": len(all_items),
        "ingredients": [
            {
                "ingredient_id": idx,
                "ingredient_name": item,
                "unit": get_item_unit(item),
            }
            for idx, item in enumerate(all_items, start=1)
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