import data_analysis_exported as da
import pandas as pd
import streamlit as st
import altair as alt

DA_MATRIX = da.DATA_PATH / "parsed_menu_telkop_matrix.csv"
st.set_page_config(page_title="EDA Tel-U Coffee", page_icon="☕", layout="wide")


# ---------------------------------------------------------------- data
@st.cache_data
def siapkan():
    mentah = da.muat_data()
    stok_clean = da.bersihkan_stok(mentah["stok"])
    usage_harian = da.tabel_usage_harian(mentah["usage"])
    trx_harian = da.tabel_transaksi_harian(mentah["transaksi"])
    harian = da.gabung_usage_transaksi(usage_harian, trx_harian)
    return mentah, stok_clean, harian


mentah, stok_clean, harian = siapkan()

tanggal_min = harian.index.min().date()
tanggal_max = harian.index.max().date()

# ---------------------------------------------------------------- sidebar
st.sidebar.header("Filter")
rentang = st.sidebar.date_input(
    "Rentang tanggal",
    value=(tanggal_min, tanggal_max),
    min_value=tanggal_min,
    max_value=tanggal_max,
)
if isinstance(rentang, tuple) and len(rentang) == 2:
    awal, akhir = rentang
else:
    awal, akhir = tanggal_min, tanggal_max

top_n = st.sidebar.slider("Jumlah bahan/menu ditampilkan", 5, 20, 10)

st.sidebar.divider()


# data yang sudah difilter
pakai = harian.loc[str(awal) : str(akhir)]
stok_rentang = stok_clean[
    (stok_clean["tanggal"] >= pd.Timestamp(awal))
    & (stok_clean["tanggal"] <= pd.Timestamp(akhir))
]

st.title("Tel-U Coffee Analysis Data")
st.warning(
    "Tim hanya memperoleh data stok dari UMKM data yang lain merupakan data dummy",
    icon="❗",
)

# tabs
tab_ringkas,tab_pertanyaan,  tab_stok, tab_pakai, tab_trx = st.tabs(
    ["Ringkasan Data","Pertanyaan",  "Stok", "Pemakaian", "Transaksi"]
)


with tab_ringkas:
    st.subheader("Ukuran data")

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Hari tercatat", len(pakai))
    k2.metric("Total transaksi", f"{int(pakai['total_transaksi'].sum()):,}")
    k3.metric("Pemakaian bahan", f"{pakai['usage_gram'].sum() / 1000:,.0f} kg")
    k4.metric(
        "Bahan dipakai",
        int((mentah["usage"].drop(columns=["tanggal"]).sum() > 0).sum()),
    )

    st.caption(
        f"Periode {awal} s/d {akhir} · {int(pakai['total_transaksi'].sum())} transaksi · "
        f"rata-rata {pakai['total_transaksi'].mean():.1f} transaksi/hari"
    )

    st.subheader("Transaksi dan pemakaian per hari")
    st.line_chart(pakai[["total_transaksi"]], height=260)
    st.line_chart(pakai[["usage_gram"]], height=260, color="#e67e22")

    with st.expander("Tabel harian"):
        kolom = [
            "total_transaksi",
            "usage_gram",
            "bahan_terpakai",
            "jumlah_cups_pagi",
            "jumlah_cups_siang",
            "jumlah_cups_sore",
            "jumlah_cups_malam",
        ]
        st.dataframe(pakai[kolom].round(1), width="stretch")
        st.download_button(
            "Unduh CSV", pakai[kolom].to_csv().encode(), "harian_telkop.csv", "text/csv"
        )
with tab_pertanyaan:
    st.subheader("Pertanyaan bisnis")
    st.markdown("""
        #### 1. bahan apa saja yang memiliki resiko tinggi untuk stockout / kehabisan stok berdasarkan data penjualan 2 bulan terakhir?\n
        
    """)
    
    top_bahan = da.bahan_paling_banyak_dipakai(mentah['usage'], top_n=top_n)
    df_chart = top_bahan.reset_index()
    df_chart.columns = ["bahan", "total_pemakaian"]

    chart = (
        alt.Chart(df_chart)
        .mark_bar()
        .encode(
            x=alt.X("bahan:N", sort="-y", title="Bahan"),
            y=alt.Y("total_pemakaian:Q", title="Total pemakaian"),
            tooltip=["bahan", "total_pemakaian"],
        )
        .properties(height=320)
    )

    st.altair_chart(chart, width="stretch")
    st.caption(f"Top {top_n} bahan yang paling banyak dipakai berdasarkan data {awal} s/d {akhir}. {df_chart['total_pemakaian'].sum():,.0f} gram total pemakaian.")
    with st.expander("jawaban petanyaan 1"):
        st.markdown("""##### Berdasarkan visualisasi maka yang paling rawan kehabisan stok adalah susu di jam sibuk, disusul oleh kopi, krimmer bubuk, palm sugar, dan sirup fruit punch""")
    

    st.subheader("2. Shift yang paling cepat menguras bahan")

    matriks = pd.read_csv(DA_MATRIX, index_col="menu")
    matriks.columns = [c.strip() for c in matriks.columns]

    ringkas = da.ringkasan_shift(mentah["transaksi"], matriks)
    gram_shift, gram_shift_hari, _ = da.pemakaian_per_shift(mentah["transaksi"], matriks)

    chart = (
        alt.Chart(ringkas.reset_index().rename(columns={"index": "shift"}))
        .mark_bar()
        .encode(
            x=alt.X("shift:N", sort=None, title="Shift"),
            y=alt.Y("gram:Q", title="Total pemakaian (gram)"),
            tooltip=["shift", "cup", "gram", "persen_gram"],
        )
        .properties(height=300)
    )
    st.altair_chart(chart, width="stretch")
    st.dataframe(ringkas, width="stretch")

    st.markdown(
        "Bahan yang paling terkuras di tiap shift (gram/hari): "
        "**Susu** dan **Kopi** teratas di semua shift, dengan puncaknya di shift siang."
    )
    st.dataframe(gram_shift_hari[["Susu", "Kopi", "Krimer Bubuk"]].round(0), width="stretch")

    with st.expander("Jawaban pertanyaan 2"):
        st.markdown(
            """
**Shift siang (12.00–14.59)** paling cepat menguras bahan: **2,49 kg/hari = 45,2%** dari
seluruh pemakaian, 1,5x lipat pagi dan 4,6x lipat malam. Urutan lengkap: siang 45,2% >
pagi 29,9% > sore 15,0% > malam 9,9%. Bahan yang paling terkuras: susu 1.159 g/hari,
kopi 805 g/hari, krimer bubuk 241 g/hari (semuanya di shift siang).
"""
        )

    st.subheader("3. Menu yang mendominasi tiap shift")

    menu_shift = da.menu_dominan_per_shift(mentah["transaksi"], top_n=3)
    bawah, atas = st.columns(2)
    with bawah:
        st.caption("3 menu teratas")
        st.dataframe(
            menu_shift.pivot(index="urut", columns="shift", values="menu"),
            width="stretch",
        )
    with atas:
        st.caption("Porsi (% cup di shift itu)")
        st.dataframe(
            menu_shift.pivot(index="urut", columns="shift", values="persen"),
            width="stretch",
        )

    with st.expander("Jawaban pertanyaan 3"):
        st.markdown(
            """
**Creamy Burnt Butterscohts** mendominasi di semua shift (18–22% cup), disusul
**Americano** (11–13%). Pengecualian di shift sore: posisi kedua ditempati
**Lemon Espresso** (11,3%), tipis di atas Americano (11,0%). Menu andalan tidak berubah
sepanjang hari; yang berganti hanya menu pendampingnya.
"""
        )

with tab_stok:
    st.subheader("Riwayat stok per bahan")

    semua_bahan = sorted(stok_rentang["item"].unique())
    pilih = st.multiselect("Pilih bahan", semua_bahan, default=semua_bahan[:3])

    if pilih:
        riwayat = stok_rentang[stok_rentang["item"].isin(pilih)].pivot_table(
            index="tanggal", columns="item", values="stok_gram", aggfunc="last"
        )
        st.line_chart(riwayat, height=320)
        st.caption("Garis naik = barang datang (restok). Garis turun = pemakaian.")
    else:
        st.info("Pilih minimal satu bahan.")

    st.subheader("Ringkasan stok per bahan")
    agregat = da.tabel_stok_aggregat(stok_rentang)
    st.dataframe(
        agregat.sort_values("total_restok_gram", ascending=False).round(1),
        width="stretch",
    )

    st.subheader(f"Top {top_n} bahan paling sering restok")
    sering = agregat.sort_values("jumlah_restok", ascending=False).head(top_n)
    st.bar_chart(sering[["jumlah_restok"]], height=300)

   


with tab_pakai:
    st.subheader(f"Top {top_n} bahan paling banyak dipakai")

    kolom_bahan = [c for c in mentah["usage"].columns if c != "tanggal"]
    usage_rentang = mentah["usage"].copy()
    usage_rentang["tanggal"] = pd.to_datetime(usage_rentang["tanggal"])
    usage_rentang = usage_rentang[
        (usage_rentang["tanggal"] >= pd.Timestamp(awal))
        & (usage_rentang["tanggal"] <= pd.Timestamp(akhir))
    ]

    total_bahan = (
        usage_rentang[kolom_bahan]
        .sum()
        .sort_values(ascending=False)
        .head(top_n)
        .rename("total_gram")
        .to_frame()
    )
    st.bar_chart(total_bahan, height=320)

    st.subheader("Rata-rata pemakaian per bahan per hari")
    rata = (
        usage_rentang[kolom_bahan]
        .agg(["mean", "max"])
        .T.rename(columns={"mean": "rata_gram_hari", "max": "tertinggi_gram"})
        .sort_values("rata_gram_hari", ascending=False)
        .round(1)
    )
    st.dataframe(rata, width="stretch")
    st.caption(
        f"Total pemakaian periode ini: {usage_rentang[kolom_bahan].sum().sum() / 1000:,.0f} kg"
    )

# ---------------------------------------------------------------- transaksi
with tab_trx:
    st.subheader("Transaksi per hari")
    st.bar_chart(pakai[["total_transaksi"]], height=280)

    kiri, kanan = st.columns(2)
    with kiri:
        st.subheader("Rata-rata per shift")
        shift_cols = [f"jumlah_cups_{s}" for s in da.SHIFT]
        st.bar_chart(pakai[shift_cols].mean().rename("rata_transaksi"), height=260)

    with kanan:
        st.subheader("Perbandingan per bulan")
        bulanan = pakai.resample("ME").sum()[["total_transaksi"]]
        bulanan.index = bulanan.index.strftime("%B %Y")
        st.bar_chart(bulanan, height=260)

    st.subheader("Jam paling sibuk")
    sibuk = pakai["jam_sibuk"].value_counts().sort_index().rename("jumlah_hari")
    st.bar_chart(sibuk, height=220)

    st.subheader(f"Top {top_n} menu paling banyak dipesan")
    trx = mentah["transaksi"].copy()
    trx["tanggal"] = pd.to_datetime(trx["tanggal"])
    trx = trx[
        (trx["tanggal"] >= pd.Timestamp(awal)) & (trx["tanggal"] <= pd.Timestamp(akhir))
    ]
    menu = trx["menu"].value_counts().head(top_n).rename("jumlah_pesanan").to_frame()
    st.bar_chart(menu, height=320)

    st.subheader("Menu per jam")
    trx["jam"] = trx["jam"].astype(str).str.slice(0, 2)
    st.dataframe(
        trx.pivot_table(index="jam", columns="menu", values="trx_id", aggfunc="count")
        .fillna(0)
        .astype(int)
        .head(24),
        width="stretch",
    )

# ---------------------------------------------------------------- restock
# with tab_restok:
    
