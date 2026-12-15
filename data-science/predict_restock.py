"""Rekomendasi restock 6 hari kerja ke depan - Tel-U Coffee.

Pemakaian: python predict_restock.py            (metode aturan, yang dipakai di laporan)
           python predict_restock.py --ml       (metode model machine learning)

Input  : data/synthetic_daily_usage.csv  (pemakaian harian per bahan, gram)
         data/stok_telkop.csv            (stok terakhir per bahan)
Model  : models/forecast_6hari/          (parameter + model hasil export notebook)
Output : tabel rekomendasi di layar, dan opsional CSV
"""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
MODEL_DIR = HERE / "models" / "forecast_6hari"
USAGE_CSV = HERE / "data" / "synthetic_daily_usage.csv"
STOK_CSV = HERE / "data" / "stok_telkop.csv"
HARI_OPERASIONAL = 6          # target ramalan: 6 hari kerja ke depan


def muat_parameter():
    with open(MODEL_DIR / "parameter.json") as f:
        return json.load(f)


def muat_stok(stok_path):
    stok = pd.read_csv(stok_path)
    stok["item"] = stok["item"].astype(str).str.strip()
    stok["tanggal"] = pd.to_datetime(stok["tanggal"], errors="coerce")

    gram = pd.read_csv(MODEL_DIR / "gram_per_satuan.csv", index_col=0)
    terakhir = stok.sort_values("tanggal").groupby("item").agg(
        stok=("stok", "last"), satuan=("satuan", "last"))
    terakhir["gram_per_satuan"] = terakhir.index.map(gram["gram_per_satuan"])
    terakhir["gram_per_satuan"] = terakhir["gram_per_satuan"].fillna(1000)
    terakhir["stok_gram"] = terakhir["stok"] * terakhir["gram_per_satuan"]
    return terakhir


def usage_dari_penjualan(cups_path, matrix_path=HERE / "data" / "parsed_menu_telkop_matrix.csv"):
    """Ubah data penjualan (cup per menu) menjadi pemakaian bahan (gram).

    pemakaian[hari, bahan] = jumlah cup menu hari itu x gram bahan per cup (resep)
    """
    cups = pd.read_csv(cups_path, parse_dates=["tanggal"]).set_index("tanggal").sort_index()
    matrix = pd.read_csv(matrix_path, index_col="menu")
    matrix = matrix.reindex(cups.columns).fillna(0)
    hasil = cups.to_numpy() @ matrix.to_numpy()
    return pd.DataFrame(hasil, index=cups.index, columns=matrix.columns)

# ---------------------------------------------------------------- parsing upload
def baca_penjualan(berkas, matriks):
    # terima 2 format: lebar (tanggal + kolom menu) atau panjang (tanggal, menu, jumlah)
    df = pd.read_csv(berkas)
    df.columns = [str(c).strip() for c in df.columns]

    if {"tanggal", "menu", "jumlah"} <= set(df.columns):
        lebar = df.pivot_table(index="tanggal", columns="menu",
                               values="jumlah", aggfunc="sum", fill_value=0)
    else:
        lebar = df.set_index("tanggal")

    lebar.index = pd.to_datetime(lebar.index, errors="coerce")
    lebar = lebar[lebar.index.notna()].sort_index()

    cocok = [k for k in lebar.columns if k in matriks.index]
    if not cocok:
        raise ValueError("Nama menu tidak ada yang cocok dengan resep. "
                         f"Contoh menu yang dikenal: {list(matriks.index[:3])}")

    matriks2 = matriks.reindex(lebar.columns).fillna(0)
    usage = pd.DataFrame(lebar.to_numpy() @ matriks2.to_numpy(),
                         index=lebar.index, columns=matriks2.columns)
    return usage, cocok, list(set(lebar.columns) - set(cocok))


def baca_usage(berkas):
    df = pd.read_csv(berkas)
    df.columns = [str(c).strip() for c in df.columns]
    if "tanggal" not in df.columns:
        raise ValueError("Kolom 'tanggal' tidak ditemukan di file pemakaian.")
    df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
    df = df[df["tanggal"].notna()].set_index("tanggal").sort_index()
    return df.apply(pd.to_numeric, errors="coerce").fillna(0)


def baca_stok(berkas, gram_table):
    df = pd.read_csv(berkas)
    df.columns = [str(c).strip().lower() for c in df.columns]
    butuh = {"item", "satuan", "stok"}
    kurang = butuh - set(df.columns)
    if kurang:
        raise ValueError(f"Kolom belum lengkap: {', '.join(sorted(kurang))}. "
                         "Butuh: item, satuan, stok")

    df["item"] = df["item"].astype(str).str.strip()
    if "tanggal" in df.columns:
        df["tanggal"] = pd.to_datetime(df["tanggal"], errors="coerce")
        df = df.sort_values("tanggal")

    akhir = df.groupby("item").agg(stok=("stok", "last"), satuan=("satuan", "last"))
    akhir["gram_per_satuan"] = akhir.index.map(gram_table["gram_per_satuan"]).fillna(1000)
    akhir["stok_gram"] = akhir["stok"] * akhir["gram_per_satuan"]
    return akhir


def ramalan_aturan(usage):
    # aturan yang dipakai: total pemakaian 6 hari kerja terakhir
    return (usage.tail(HARI_OPERASIONAL).sum()).rename("ramalan_6hari")


def ramalan_ml(usage):
    paket = joblib.load(MODEL_DIR / "model_direct_6step.joblib")
    fitur, kolom_X = paket["fitur"], paket["kolom_X"]

    hasil = {}
    for bahan in usage.columns:
        seri = usage[bahan].values
        if seri.sum() == 0:
            hasil[bahan] = 0.0
            continue
        baris = pd.DataFrame([{
            "y1": seri[-1], "y6": seri[-6], "y7": seri[-7],
            "roll6": seri[-6:].mean(), "roll12": seri[-12:].mean(),
            "hari": (usage.index[-1].dayofweek + 1) % 7,   # hari kerja berikutnya
            "item": bahan,
        }])
        X = pd.get_dummies(baris[fitur + ["item"]], columns=["item"]).astype(float)
        X = X.reindex(columns=kolom_X, fill_value=0)
        hasil[bahan] = float(sum(paket["models"][h].predict(X)[0] for h in range(1, 7)))
    return pd.Series(hasil).rename("ramalan_6hari")


def rekomendasi(usage, stok, ramalan, faktor):
    baris = []
    for bahan, nilai in ramalan.items():
        if nilai <= 0:
            continue
        stok_g = float(stok.loc[bahan, "stok_gram"]) if bahan in stok.index else 0.0
        gram = float(stok.loc[bahan, "gram_per_satuan"]) if bahan in stok.index else 1000.0
        batas = nilai * faktor
        kurang = max(0.0, batas - stok_g)
        cukup = stok_g / (nilai / HARI_OPERASIONAL)
        baris.append({
            "bahan": bahan,
            "satuan": stok.loc[bahan, "satuan"] if bahan in stok.index else "-",
            "stok": int(stok.loc[bahan, "stok"]) if bahan in stok.index else 0,
            "stok_gram": round(stok_g),
            "ramalan_6hari": round(nilai),
            "batas_aman": round(batas),
            "cukup_hari": round(cukup, 1),
            "beli": int(np.ceil(kurang / gram)),
            "status": "KRITIS" if cukup < 3 else ("WASPADA" if cukup < 6 else "AMAN"),
        })
    return pd.DataFrame(baris).sort_values("cukup_hari").reset_index(drop=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--ml", action="store_true", help="pakai model machine learning")
    parser.add_argument("--usage", default=str(USAGE_CSV))
    parser.add_argument("--stok", default=str(STOK_CSV))
    parser.add_argument("--out", default=None, help="simpan hasil ke CSV")
    args = parser.parse_args()

    parameter = muat_parameter()
    faktor = parameter["faktor_aman"]

    usage = pd.read_csv(args.usage, parse_dates=["tanggal"]).set_index("tanggal").sort_index()
    usage = usage.loc[:, usage.sum() > 0]          # buang bahan yang tidak dipakai resep
    stok = muat_stok(args.stok)

    ramalan = ramalan_ml(usage) if args.ml else ramalan_aturan(usage)
    tabel = rekomendasi(usage, stok, ramalan, faktor)

    metode = "model ML (direct multi-step)" if args.ml else parameter["basis_ramalan"]
    print(f"Metode   : {metode}")
    print(f"Faktor   : {faktor}  | target: {HARI_OPERASIONAL} hari kerja\n")
    print("Perlu dibeli:")
    print(tabel.loc[tabel["beli"] > 0,
                    ["bahan", "stok", "satuan", "batas_aman", "beli", "status"]].to_string(index=False))

    if args.out:
        tabel.to_csv(args.out, index=False)
        print(f"\nTersimpan: {args.out}")


if __name__ == "__main__":
    main()
