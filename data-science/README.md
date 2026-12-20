# Tel-U Coffee — Data Science

Folder ini berisi notebook analisis data Tel-U Coffee (Telkop): pembuatan dataset
sintetis dan EDA (exploratory data analysis). Cara menjalankannya ada di bawah.

## Pertanyaan bisnis

1. Bahan apa saja yang berisiko tinggi untuk stockout / kehabisan stok berdasarkan data
   penjualan 2 bulan terakhir?
2. Shift mana yang paling cepat menguras bahan (stok bahan)?
3. Menu apa yang paling mendominasi di masing-masing shift?

Shift dibagi dari jam transaksi: **pagi** 09.00–11.59 · **siang** 12.00–14.59 ·
**sore** 15.00–17.59 · **malam** 18.00–20.59.

## Disclaimer

- Hanya `data/stok_telkop.csv` yang **data asli** dari UMKM. Data cup, pemakaian, dan
  transaksi adalah **data sintetis** yang dibangkitkan dari resep menu di
  `data/Menu Tel-U Coffee.docx`.
- Folder ini **tidak melakukan forecasting**. Peramalan kebutuhan stok dan rekomendasi
  restock dikerjakan di `ai-service/`, jadi kalau ada angka yang berbeda dengan
  `ai-service`, itu karena metode dan horizonnya memang berbeda — bukan kesalahan hitung.
  Analisis di sini hanya memakai data historis yang sudah tercatat.
- Toko buka **09.00–20.00** dan tutup hari Minggu, sehingga data berisi 53 hari operasional
  (1 September – 31 Oktober 2026).

## Cara menjalankan

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

jupyter notebook
```

Lalu buka notebook sesuai urutan:

| Urutan | Notebook              | Isi                                                                                                                       |
| ------ | --------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| 1      | `sintetic_data.ipynb` | membuat dataset sintetis dari resep menu                                                                                  |
| 2      | `data_analysis.ipynb` | EDA: stok, pemakaian, transaksi, analisis shift, kecukupan stok sampai restok berikutnya, dan jawaban 3 pertanyaan bisnis |

Jalankan notebook **dari folder ini** (bukan dari folder lain), karena ada notebook yang
mengimpor `data_analysis_exported.py` di folder yang sama.

## Dashboard (opsional)

```bash
streamlit run data_analysis_dash.py     # buka http://localhost:8501
```

Isinya sama dengan `data_analysis.ipynb`, hanya dibuat interaktif: bisa memilih rentang
tanggal, jumlah bahan/menu yang ditampilkan, dan bahan yang digrafikkan.

## Isi folder

| File                        | Isi                                                                  |
| --------------------------- | -------------------------------------------------------------------- |
| `data/`                     | data stok asli + data sintetis hasil notebook 1                      |
| `data_analysis_exported.py` | logika `data_analysis.ipynb` dalam bentuk fungsi (dipakai dashboard) |
| `data_analysis_dash.py`     | dashboard EDA (Streamlit)                                            |
