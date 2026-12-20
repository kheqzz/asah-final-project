
from pathlib import Path

import numpy as np
import pandas as pd


HERE = Path(__file__).resolve().parent
DATA_PATH = HERE / "data"

# --- konversi satuan (sama dengan notebook) ---
PCS_TO_GRAMS = {
    "Kopi": 1000, "Susu": 1000, "Bubuk": 1000, "Syrup": 750,
    "Evaporasi": 405, "Palm Sugar": 1000, "SKM": 1000,
    "Yakult": 325, "default": 10000,
}
PACK_TO_PCS = {"pack": "pcs"}




SHIFT = ["pagi", "siang", "sore", "malam"]

SHIFT_BINS = [-1, 11, 14, 17, 23]


def gram_per_pcs(item) -> float:
    name = str(item).lower()
    for key, value in PCS_TO_GRAMS.items():
        if key != "default" and key.lower() in name:
            return value
    return PCS_TO_GRAMS["default"]


def pack_to_pcs(name) -> str:
    s = str(name).strip().lower()
    for key, value in PACK_TO_PCS.items():
        if key in s:
            return value
    return name


# ---------------------------------------------------------------- load & bersihkan
def muat_data(path=DATA_PATH):
    """Baca 4 dataset di folder data/."""
    path = Path(path)
    return {
        "stok": pd.read_csv(path / "stok_telkop.csv"),
        "cups": pd.read_csv(path / "synthetic_daily_cups.csv"),
        "usage": pd.read_csv(path / "synthetic_daily_usage.csv"),
        "transaksi": pd.read_csv(path / "synthetic_transactions.csv"),
    }


def bersihkan_stok(df_stok):
    """Rapikan stok: satuan jadi pcs, tambah gram, hitung kenaikan (restok)."""
    d = df_stok.copy()
    d["item"] = d["item"].astype(str).str.strip()
    d["tanggal"] = pd.to_datetime(d["tanggal"])
    d = d.sort_values(["item", "tanggal"]).reset_index(drop=True)

    d["satuan"] = d["satuan"].apply(pack_to_pcs)
    d["gram_per_pcs"] = d["item"].apply(gram_per_pcs)
    d["stok_gram"] = d["stok"] * d["gram_per_pcs"]

    # kenaikan stok = barang datang (restok); penurunan = pemakaian
    d["stok_change"] = d.groupby("item")["stok_gram"].diff()
    d["restok"] = d["stok_change"].clip(lower=0).fillna(0)
    return d


def tabel_stok_aggregat(df_stok_clean):
    """Ringkasan stok per bahan."""
    return df_stok_clean.groupby("item").agg(
        satuan=("satuan", "last"),
        gram_per_pcs=("gram_per_pcs", "last"),
        stok_terakhir=("stok", "last"),
        stok_terakhir_gram=("stok_gram", "last"),
        stok_min=("stok", "min"),
        stok_max=("stok", "max"),
        jumlah_restok=("restok", lambda x: int((x > 0).sum())),
        total_restok_gram=("restok", "sum"),
    )


def tabel_usage_harian(df_usage):
    """Total pemakaian bahan (gram) per hari."""
    kolom = [c for c in df_usage.columns if c != "tanggal"]
    d = pd.DataFrame({
        "tanggal": pd.to_datetime(df_usage["tanggal"]),
        "usage_gram": df_usage[kolom].sum(axis=1).round(2),
        "bahan_terpakai": (df_usage[kolom] > 0).sum(axis=1),
    })
    return d.sort_values("tanggal").reset_index(drop=True)

def bahan_paling_banyak_dipakai(df_usage, top_n=10):
    """Top N bahan yang paling dipakai"""
    usage_cols = [c for c in df_usage.columns if c != "tanggal"]
    return (
        df_usage[usage_cols]
        .apply(pd.to_numeric, errors="coerce")
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
    )
def top_n_menu_yang_paling_banyak_dijual(df_transaksi, top_n=10):
    """Top N menu yang paling banyak dijual"""
    return (
        df_transaksi.groupby("menu")["trx_id"]
        .count()
        .sort_values(ascending=False)
        .head(top_n)
    )

    return (analisis["cukup_untuk_hari"] >= hari).sum()
def tabel_transaksi_harian(df_transaksi):
    """Transaksi per hari: total, per shift, share shift, jam tersibuk."""
    t = df_transaksi.copy()
    t["tanggal"] = pd.to_datetime(t["tanggal"])
    jam = t["jam"].astype(str).str.split(":").str[0].astype(int)
    t["day_shift"] = pd.cut(jam, bins=[-1, 10, 13, 16, 23], labels=SHIFT)

    per_shift = (t.pivot_table(index="tanggal", columns="day_shift",
                               values="trx_id", aggfunc="count", observed=True)
                 .reindex(columns=SHIFT)
                 .add_prefix("jumlah_cups_"))
    share = per_shift.div(per_shift.sum(axis=1), axis=0).round(2).add_prefix("share_")

    hasil = per_shift.sum(axis=1).rename("total_transaksi").to_frame()
    hasil = hasil.join(per_shift).join(share)
    hasil["jumlah_menu_unik"] = t.groupby("tanggal")["menu"].nunique()
    hasil["jam_sibuk"] = t.groupby("tanggal")["jam"].apply(
        lambda x: int(pd.to_datetime(x, format="%H:%M").dt.hour.mode().iloc[0])
    )
    return hasil.fillna(0)


def gabung_usage_transaksi(usage_daily, trx_daily):
    """Join pemakaian dan transaksi harian (index = tanggal)."""
    kiri = usage_daily.set_index("tanggal")
    hasil = kiri.join(trx_daily, how="left").sort_index()
    hasil["dow"] = hasil.index.dayofweek
    return hasil


# ---------------------------------------------------------------- analisis restok
def hitung_jeda_restok(df_stok_clean):
    """Median jarak (hari) antar restok, dihitung dari KENAIKAN stok saja."""
    datang = df_stok_clean[df_stok_clean["restok"] > 0]
    return (datang.groupby("item")["tanggal"]
            .apply(lambda x: x.sort_values().diff().dt.days.median()))






# ---------------------------------------------------------------- shift
def pemakaian_per_shift(df_transaksi, df_matrix, kolom_shift=SHIFT):
    """Pemakaian bahan per shift, dihitung dari menu yang terjual di shift itu.

    gram(shift, bahan) = jumlah cup menu di shift itu x gram bahan per cup
    """
    t = df_transaksi.copy()
    t["tanggal"] = pd.to_datetime(t["tanggal"])
    jam = t["jam"].astype(str).str.split(":").str[0].astype(int)
    t["shift"] = pd.cut(jam, bins=SHIFT_BINS, labels=kolom_shift)

    hari = t["tanggal"].nunique()
    baris, cup_shift = [], {}
    for s in kolom_shift:
        cup = t[t["shift"] == s]["menu"].value_counts().reindex(df_matrix.index).fillna(0)
        cup_shift[s] = int(cup.sum())
        baris.append(pd.Series(cup.to_numpy() @ df_matrix.to_numpy(),
                               index=df_matrix.columns, name=s))

    gram = pd.DataFrame(baris)
    gram_per_hari = (gram / hari).round(1)
    return gram, gram_per_hari, cup_shift


def ringkasan_shift(df_transaksi, df_matrix, kolom_shift=SHIFT):
    """Ringkasan per shift: cup, gram, persen gram, gram per jam (shift 3 jam)."""
    gram, gram_per_hari, cup_shift = pemakaian_per_shift(df_transaksi, df_matrix, kolom_shift)
    hari = pd.to_datetime(df_transaksi["tanggal"]).nunique()

    hasil = pd.DataFrame({
        "cup": [cup_shift[s] for s in kolom_shift],
        "cup_per_hari": [round(cup_shift[s] / hari, 1) for s in kolom_shift],
        "gram": gram.sum(axis=1).astype(int),
    })
    hasil["gram_per_hari"] = (hasil["gram"] / hari / 1000).round(2)   # kg/hari
    hasil["persen_gram"] = (hasil["gram"] / hasil["gram"].sum() * 100).round(1)
    hasil["gram_per_jam"] = (hasil["gram"] / hari / 3).round(0)       # 3 jam per shift
    return hasil


def menu_dominan_per_shift(df_transaksi, top_n=3, kolom_shift=SHIFT):
    """Menu yang paling banyak dipesan di tiap shift (beserta porsinya)."""
    t = df_transaksi.copy()
    jam = t["jam"].astype(str).str.split(":").str[0].astype(int)
    t["shift"] = pd.cut(jam, bins=SHIFT_BINS, labels=kolom_shift)

    baris = []
    for s in kolom_shift:
        sub = t[t["shift"] == s]["menu"].value_counts()
        total = int(sub.sum())
        for urut, (menu, jml) in enumerate(sub.head(top_n).items(), start=1):
            baris.append({"shift": s, "urut": urut, "menu": menu, "cup": int(jml),
                          "persen": round(jml / total * 100, 1)})
    return pd.DataFrame(baris)
