"""Dashboard sederhana rekomendasi restock - Tel-U Coffee.

Jalankan: streamlit run dashboard_restock.py
"""

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

import predict_restock as pr

HERE = Path(__file__).resolve().parent
MODEL_DIR = HERE / "models" / "forecast_6hari"
USAGE_CSV = HERE / "data" / "synthetic_daily_usage.csv"
STOK_CSV = HERE / "data" / "stok_telkop.csv"
CUPS_CSV = HERE / "data" / "synthetic_daily_cups.csv"
MATRIX_CSV = HERE / "data" / "parsed_menu_telkop_matrix.csv"

WARNA = {"KRITIS": "#c0392b", "WASPADA": "#e67e22", "AMAN": "#27ae60"}

st.set_page_config(page_title="Restock Tel-U Coffee", page_icon="☕", layout="wide")



@st.cache_data
def muat_parameter():
    return pr.muat_parameter()


@st.cache_data
def muat_usage(path):
    usage = pd.read_csv(path, parse_dates=["tanggal"]).set_index("tanggal").sort_index()
    return usage.loc[:, usage.sum() > 0]


@st.cache_data
def muat_penjualan():
    return pr.usage_dari_penjualan(CUPS_CSV, MATRIX_CSV)


@st.cache_data
def muat_stok(path):
    return pr.muat_stok(path)


@st.cache_data
def hitung_ramalan(metode, usage_path):
    usage = pd.read_csv(usage_path, parse_dates=["tanggal"]).set_index("tanggal").sort_index()
    usage = usage.loc[:, usage.sum() > 0]
    return pr.ramalan_ml(usage) if metode == "ml" else pr.ramalan_aturan(usage)


parameter = muat_parameter()
gram_table = pd.read_csv(MODEL_DIR / "gram_per_satuan.csv", index_col=0)


# ---------------------------------------------------------------- sidebar
st.sidebar.title("☕ Pengaturan")
sumber = st.sidebar.radio(
    "Sumber data",
    ["Pemakaian bahan (gram)", "Penjualan (cup per menu)"],
    help="Penjualan dikonversi ke gram lewat resep (cup x gram per cup).",
)

metode_label = st.sidebar.radio(
    "Metode ramalan",
    ["Aturan (total 6 hari terakhir)", "Model ML (direct 6-step)"],
    help="Aturan = metode yang dipakai di laporan. ML = 6 model Random Forest.",
)
metode = "ml" if "ML" in metode_label else "aturan"

faktor = st.sidebar.slider(
    "Faktor aman", min_value=1.0, max_value=2.0,
    value=float(parameter["faktor_aman"]), step=0.05,
    help="1.4 = cadangan 40% di atas perkiraan kebutuhan 6 hari.",
)

st.sidebar.caption(f"Cakupan uji pada data ini: **{parameter['cakupan_uji']}%**")
st.sidebar.divider()
st.sidebar.caption(
    "Data pemakaian bersifat sintetis (dibangkitkan dari resep × jumlah cup), "
    "bukan penjualan nyata."
)

# ---------------------------------------------------------------- sidebar: unggah data
st.sidebar.divider()
st.sidebar.subheader("Data")

with st.sidebar.expander("Format & contoh file"):
    st.markdown(
        "- **Penjualan** — lebar: `tanggal, <nama menu>...`\n"
        "- **Penjualan** — panjang: `tanggal, menu, jumlah`\n"
        "- **Pemakaian**: `tanggal, <nama bahan>...` (gram)\n"
        "- **Stok**: `item, satuan, stok` (boleh tambah kolom `tanggal`)"
    )
    st.download_button(
        "Contoh penjualan", mime="text/csv", file_name="contoh_penjualan.csv",
        data=pd.DataFrame({"tanggal": ["2026-11-02", "2026-11-03"],
                           "Americano": [5, 4], "Caffe Latte": [2, 3]}).to_csv(index=False),
    )
    st.download_button(
        "Contoh stok", mime="text/csv", file_name="contoh_stok.csv",
        data=pd.DataFrame({"item": ["Kopi", "Susu"], "satuan": ["pcs", "pack"],
                           "stok": [2, 3]}).to_csv(index=False),
    )

pakai_penjualan = "Penjualan" in sumber

unggah_penjualan = st.sidebar.file_uploader("Penjualan (CSV)", type=["csv"],
                                           disabled=not pakai_penjualan)
unggah_pemakaian = st.sidebar.file_uploader("Pemakaian bahan (CSV)", type=["csv"],
                                            disabled=pakai_penjualan)
unggah_stok = st.sidebar.file_uploader("Stok terakhir (CSV)", type=["csv"])
st.sidebar.caption("Kosongkan kalau ingin memakai data contoh di folder `data/`.")

stok_asli = muat_stok(str(STOK_CSV)) if unggah_stok is None else None

# ---------------------------------------------------------------- muat data sesuai pilihan
matriks_resep = pd.read_csv(MATRIX_CSV, index_col="menu")
menu_tidak_cocok = []
usage = None
ramalan = None

try:
    if pakai_penjualan:
        sumber_berkas = unggah_penjualan if unggah_penjualan is not None else CUPS_CSV
        usage, menu_cocok, menu_tidak_cocok = pr.baca_penjualan(sumber_berkas, matriks_resep)
    elif unggah_pemakaian is not None:
        usage = pr.baca_usage(unggah_pemakaian)
    else:
        usage = muat_usage(str(USAGE_CSV))

    usage = usage.loc[:, usage.sum() > 0]
    ramalan = pr.ramalan_ml(usage) if metode == "ml" else pr.ramalan_aturan(usage)

    if stok_asli is None:
        stok_asli = pr.baca_stok(unggah_stok, gram_table)

except Exception as e:
    st.error(f"File tidak bisa dipakai: {e}")

if ramalan is None or usage is None:
    st.info("Perbaiki file yang diunggah, atau kosongkan unggahan untuk memakai data contoh.")
    st.stop()
    # ---------------------------------------------------------------- header
st.title("Dashboard Restock 6 Hari")
st.caption(
    f"Sumber: {sumber} · Metode: {metode_label} · faktor aman ×{faktor:.2f} · "
    f"riwayat {usage.index.min().date()} s/d {usage.index.max().date()}"
)

# ---------------------------------------------------------------- ubah stok
if menu_tidak_cocok:
    st.warning(f"Menu berikut tidak ada di resep sehingga diabaikan: {', '.join(menu_tidak_cocok[:5])}")

st.subheader("1. Stok saat ini (bisa diubah)")
st.caption("Ubah angka stok untuk melihat rekomendasi berubah. Klik sel lalu ketik angka baru.")

tabel_stok = (stok_asli.reset_index()
              .rename(columns={"item": "bahan"})
              .loc[:, ["bahan", "satuan", "stok"]])

edit = st.data_editor(
    tabel_stok,
    hide_index=True,
    width="stretch",
    disabled=["bahan", "satuan"],
    column_config={"stok": st.column_config.NumberColumn("stok (kemasan)", min_value=0, step=1)},
    key="editor_stok",
)

stok = stok_asli.copy()
stok.loc[edit["bahan"].values, "stok"] = edit["stok"].values
stok["stok_gram"] = stok["stok"] * stok["gram_per_satuan"]

# ---------------------------------------------------------------- rekomendasi
hasil = pr.rekomendasi(usage, stok, ramalan, faktor)
perlu_beli = hasil[hasil["beli"] > 0]

st.subheader("2. Rekomendasi pembelian")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Bahan kritis", int((hasil["status"] == "KRITIS").sum()))
k2.metric("Bahan waspada", int((hasil["status"] == "WASPADA").sum()))
k3.metric("Perlu dibeli", int(len(perlu_beli)))
k4.metric("Total item kemasan", int(perlu_beli["beli"].sum()))

def warnai(nilai):
    warna = WARNA.get(nilai, "#333")
    return f"background-color:{warna}22; color:{warna}; font-weight:600"

st.dataframe(
    hasil.style.map(warnai, subset=["status"]),
    hide_index=True,
    width="stretch",
)

# ---------------------------------------------------------------- grafik
st.subheader("3. Stok vs batas aman")

grafik_df = hasil.head(12).melt(
    id_vars="bahan",
    value_vars=["stok_gram", "batas_aman"] if "stok_gram" in hasil.columns else ["batas_aman"],
    var_name="keterangan", value_name="gram",
)
fig = px.bar(
    grafik_df, x="bahan", y="gram", color="keterangan", barmode="group",
    color_discrete_map={"stok_gram": "#2e86c1", "batas_aman": "#c0392b"},
    labels={"keterangan": "", "gram": "gram", "bahan": ""},
)
fig.update_layout(height=380, margin=dict(t=10, b=10), legend_orientation="h")
st.plotly_chart(fig, width="stretch")

# ---------------------------------------------------------------- riwayat
st.subheader("4. Riwayat & ramalan per bahan")
pilihan = st.selectbox("Pilih bahan", list(ramalan.sort_values(ascending=False).index))
seri = usage[pilihan].tail(20)
nilai_ramalan = float(ramalan[pilihan])

fig2 = px.line(
    x=seri.index, y=seri.values,
    labels={"x": "tanggal", "y": "gram/hari"},
    title=f"Pemakaian {pilihan} (20 hari terakhir)",
)
fig2.add_hline(
    y=nilai_ramalan / pr.HARI_OPERASIONAL,
    line_dash="dash", line_color="#c0392b",
    annotation_text=f"ramalan {nilai_ramalan / pr.HARI_OPERASIONAL:,.0f} g/hari",
)
fig2.update_layout(height=320, margin=dict(t=40, b=10))
st.plotly_chart(fig2, width="stretch")

with st.expander("Cara perhitungan"):
    st.markdown(
        f"""
        1. **Ramalan 6 hari** = {"model ML (6 model Random Forest dijumlahkan)" if metode == "ml" else "total pemakaian 6 hari kerja terakhir"}.
        2. **Batas aman** = ramalan × **{faktor:.2f}**.
        3. **Beli** = (batas aman − stok gram) ÷ gram per kemasan, dibulatkan ke atas.
        4. **Status**: KRITIS kalau stok cukup < 3 hari, WASPADA < 6 hari, sisanya AMAN.
        """
    )
