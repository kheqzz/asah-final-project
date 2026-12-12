# Tel-U Coffee Backend

Express API untuk prototipe kasir dan inventaris Tel-U Coffee Purwokerto.

## Menjalankan secara lokal

```bash
npm install
cp .env.example .env   # lalu isi kredensial Supabase, CSRF_SECRET, dan REGISTRATION_CODE
npm run dev
npm test               # pengujian unit (node:test)
```

Server berjalan di `http://localhost:5000` secara default. `CSRF_SECRET` (minimal 16 karakter) wajib diisi atau server akan menolak untuk start.

## Supabase dan Prisma

Tambahkan nilai `DATABASE_URL` dan `DIRECT_URL` dari `.env.example` ke `.env` yang sudah ada, lalu ganti `<SUPABASE_DB_PASSWORD>` dengan database password dari project Supabase. Jika password berisi karakter khusus seperti `@` atau `#`, URL-encode karakter tersebut. Jangan commit `.env` atau membagikan connection string.

`DATABASE_URL` dipakai aplikasi Express melalui Prisma PostgreSQL adapter. `DIRECT_URL` dipakai Prisma CLI untuk menjalankan migrasi. Skema Prisma ada di `prisma/schema.prisma`; migrasi awal mengikuti `database_schema.sql` proyek.

```bash
npm run db:generate
npm run db:migrate
```

`db:migrate` membuat tabel pada database yang ditunjuk `DIRECT_URL` (atau `DATABASE_URL` jika `DIRECT_URL` tidak diatur). Jangan commit `.env` atau membagikan connection string.

## Health check

`GET /api/health`

Contoh respons:

```json
{
  "success": true,
  "status": "ok",
  "service": "tel-u-coffee-backend",
  "timestamp": "2026-12-09T00:00:00.000Z"
}
```

Endpoint ini hanya memastikan proses API hidup; endpoint ini belum memeriksa database.

## Validasi dan error API

Request body untuk restock, transaksi, dan perubahan status pesanan memiliki skema Joi di `src/validators/api-schemas.js`. Pasang `validateBody(schema)` pada route sebelum controller. Error validasi, endpoint yang tidak ditemukan, JSON rusak, dan error server memakai bentuk respons yang sama:

```json
{
  "success": false,
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Data request tidak valid.",
    "details": [{ "field": "amount", "message": "..." }]
  }
}
```

## Endpoint inventori dan transaksi

- `GET /api/ingredients`: stok aktif dan batas minimum/maksimum.
- `POST /api/ingredients/:id/restock`: tambah stok dan catat pergerakan inventori.
- `GET /api/menus`: katalog, resep, ketersediaan, dan estimasi porsi maksimal.
- `POST /api/transactions`: simpan transaksi, antrean awal, snapshot resep, potong stok, dan catat pergerakan stok dalam satu transaksi database. Field `notes` opsional (maks. 500 karakter) akan tampil di antrean barista.
- `GET /api/orders`: membaca hingga 100 pesanan terbaru untuk antrean barista.
- `PATCH /api/orders/:id/status`: memajukan status pesanan dari `Menunggu` → `Sedang Diracik` → `Selesai`.
- `GET /api/forecast`: meneruskan hasil layanan forecasting Data Science.

ID pada API memakai awalan `B` untuk bahan, `M` untuk menu, dan `TRX` untuk nomor transaksi. Field maksimum stok, kategori, dan ikon bernilai `null` sampai datanya diisi.
Transaksi baru membuat antrean dengan status `Menunggu`; endpoint antrean hanya mengizinkan transisi maju ke `Sedang Diracik`, lalu `Selesai`.
Constraint khusus untuk status pesanan dan tautan ledger stok juga dijaga oleh file migrasi SQL.

Forecasting memerlukan `DS_FORECAST_URL` di `.env`, berupa URL endpoint FastAPI/Flask tim Data Science. Jika belum diatur, endpoint mengembalikan `503 FORECAST_NOT_CONFIGURED`.

## Login dengan cookie

- `GET /api/auth/csrf`: mengambil token CSRF sebelum request yang mengubah data.
- `POST /api/auth/register`: mendaftarkan staf baru sebagai `cashier`. Hanya aktif jika `REGISTRATION_CODE` diisi, dan request harus menyertakan `inviteCode` yang sama. Jika `REGISTRATION_CODE` kosong, endpoint mengembalikan `403 REGISTRATION_DISABLED`.
- `POST /api/auth/login`: login dan menerima cookie sesi `HttpOnly`.
- `GET /api/auth/me`: membaca profil dari sesi aktif.
- `POST /api/auth/logout`: mencabut sesi dan menghapus cookie.

Kirim `credentials: 'include'` pada request frontend. Untuk setiap `POST`, `PATCH`, atau `DELETE`, ambil token dari `/api/auth/csrf`, lalu kirim sebagai header `x-csrf-token`. Token CSRF ditandatangani dengan `CSRF_SECRET` dan diikat ke sesi aktif; cookie `tuc_csrf` hanya berisi nonce bersifat `HttpOnly`, token asli dikembalikan lewat JSON. Cookie sesi berlaku 7 hari, disimpan sebagai hash di database, dan dicabut saat logout. Login dan registrasi dibatasi 10 percobaan per 15 menit.

Alur frontend: panggil `GET /api/auth/csrf` dengan credentials, simpan `csrfToken` dari JSON, lalu sertakan token itu di header `x-csrf-token`. Setelah login/registrasi/logout, respons mengembalikan `csrfToken` baru yang sudah terikat pada sesi terbaru — **selalu perbarui header** dengan nilai ini sebelum request berikutnya. Jika sesi berubah di luar alur tersebut, panggil ulang `GET /api/auth/csrf`.

Registrasi selalu membuat akun `cashier`; role tidak dapat dipilih dari request. Manager dapat mengubah role staf melalui database. Restock dan forecast memerlukan role `manager`; antrean memerlukan `barista` atau `manager`. Restock yang melebihi `maxStock` ditolak dengan `409 RESTOCK_EXCEEDS_MAX`.

Jika frontend dan backend berada pada domain berbeda di produksi, gunakan HTTPS dan atur `COOKIE_SAME_SITE=none`. Izinkan origin frontend yang tepat pada `FRONTEND_ORIGIN`.

## Konfigurasi

Variabel yang dibaca kode: `PORT`, `FRONTEND_ORIGIN`, `DATABASE_URL`, `DIRECT_URL`, `CSRF_SECRET`, `REGISTRATION_CODE`, `DS_FORECAST_URL`, `NODE_ENV`, `COOKIE_SAME_SITE`, dan `COOKIE_SECURE`. Salin `.env.example` ke `.env` lalu sesuaikan. Jangan pernah commit `.env` yang berisi password database, secret CSRF, atau kode undangan.
