# Data — Tel-U Coffee

Penjelasan isi folder `data/`: file mana yang asli, bagaimana data sintetis dibuat, dan
batasan pemakaiannya.

## 1. Isi folder

| File                            | Bentuk          | Sumber                                                            |
| ------------------------------- | --------------- | ----------------------------------------------------------------- |
| `Data Stok Telkop.xlsx`         | —               | **asli dari UMKM**                                                |
| `Menu Tel-U Coffee.docx`        | —               | **asli dari UMKM** (daftar menu + takaran resep)                  |
| `stok_telkop.csv`               | 1.696 × 4       | **asli**, hasil ekstrak dari xlsx                                 |
| `parsed_menu_telkop.csv`        | 26 menu × bahan | hasil parsing docx (format panjang: `menu, item, quantity, unit`) |
| `parsed_menu_telkop_matrix.csv` | 26 × 32         | hasil parsing docx (format lebar: gram bahan per cup per menu)    |
| `synthetic_daily_cups.csv`      | 53 × 26         | sintetis                                                          |
| `synthetic_daily_usage.csv`     | 53 × 32         | sintetis                                                          |
| `synthetic_transactions.csv`    | 2.306 × 4       | sintetis                                                          |

Periode: **1 September – 31 Oktober 2026**, toko buka 09.00–20.00, Minggu tutup →
**53 hari operasional**. Hanya `stok_telkop.csv` dan dua file menu yang data asli.

## 2. Cara pembuatan data sintetis

Semua langkah ada di `../sintetic_data.ipynb` (sel 1–25) dan bisa dijalankan ulang.

### 2.1 Resep jadi angka

1. Parsing `Menu Tel-U Coffee.docx` → `parsed_menu_telkop_matrix.csv` (gram bahan per cup).
2. Cek silang dengan bahan di data stok: **20 bahan dipakai**, **12 bahan tidak dipakai**
   resep mana pun (Yakult, dsb).
3. Konversi satuan ke gram: sebagian besar 1 pcs/pack = 1.000 g, syrup 750 g,
   evaporasi 405 g, Yakult 325 g.

### 2.2 Skala permintaan dikalibrasi dari stok (bukan dikarang)

1. Pemakaian harian ditaksir dari **penurunan stok**: `usage = -(stok besok − stok hari ini)`,
   nilai negatif dibuang (kenaikan stok = restok), lalu dihaluskan _rolling mean_ 7 hari.
2. Hasilnya **6.823 gram/hari**; resep rata-rata **156 gram/cup** → level permintaan
   **43,8 cup/hari** (`BASELINE_CUP`).
3. Kalau ingin volume lain, ubah `CONFIG["skala_permintaan"]` lalu jalankan ulang.

### 2.3 Prior porsi menu — regresi kuadrat terkecil

Porsi tiap menu diestimasi dengan `scipy.optimize.lsq_linear` (batas ≥ 0), menyelesaikan
sistem `A · x ≈ b` per hari, dengan `A` = matriks resep (bahan × menu) dan `b` = pemakaian
harian per bahan. Vektor `x` yang sudah dinormalisasi menjadi `prior` (jumlah = 1).

### 2.4 Distribusi yang digunakan

| Tahap                    | Distribusi                    | Parameter |
| ------------------------ | ----------------------------- | --------- |
| Jumlah cup per hari      | **Poisson**                   |           |
| Pembagian cup ke 26 menu | **Multinomial**               |
| Jam transaksi            | **Kategorik** (peluang tetap) |

|
| Jumlah baris transaksi | tidak acak | tepat **1 baris per cup** |

Faktor hari sebelum normalisasi: Senin 0,80 · Selasa 0,90 · Rabu–Kamis 1,00 · Jumat 1,20 ·
Sabtu 1,50 · Minggu 0. Setelah dinormalisasi (rata-rata hari buka = 1,00) menjadi
**0,75 · 0,84 · 0,94 · 0,94 · 1,13 · 1,41 · 0**.

- `usage = cups × resep`
- `jumlah transaksi per menu per hari = cups`
- bahan yang tidak ada di resep bernilai **0**
- tidak ada nilai kosong atau negatif

\

### 2.6 Hasil

53 hari, **2.306 transaksi**, rata-rata **43,5 cup/hari** (min 22, maks 66),
total pemakaian **292.252 gram**, 20 dari 32 bahan terpakai.

## 3. Keterbatasan penggunaan

Data sintetis ini dibuat untuk **latihan analisis**, bukan bukti perilaku pelanggan asli.

**Yang tidak boleh dilakukan**

- **Jangan dipakai untuk mengevaluasi model peramalan.** Data dibangkitkan dari pola yang
  kita tentukan sendiri (faktor hari + prior menu), jadi model apa pun akan terlihat bagus
  atau buruk karena asumsi kita, bukan karena kemampuannya.
- **Jangan dipakai untuk klaim jam/shift sibuk sebagai fakta.** Distribusi jam transaksi
  adalah asumsi tetap (puncak pukul 12.00 karena ditetapkan), bukan hasil belajar dari data.
  Analisis shift hanya sah untuk menunjukkan _cara_ analisisnya.
- **Jangan dipakai untuk keputusan harga, margin, atau promosi.** Tidak ada harga, biaya,
  atau diskon di dataset ini.
- **Jangan dipakai untuk klaim statistik kuat.** Hanya 53 hari; misalnya kenaikan Oktober
  +7,0% belum signifikan dan itu efek sampling.
- **Jangan digabung dengan data penjualan asli** tanpa membangun ulang modelnya, karena
  skala dan polanya bisa berbeda.
