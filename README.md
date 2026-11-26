# SIPABAMA-SUMUT — Dashboard Produksi Padi

Aplikasi Streamlit untuk membaca data produksi padi dari Neon PostgreSQL, CSV, atau data demo. Dashboard menyajikan ringkasan, diagram, analisis kabupaten/kecamatan, tabel peringkat, filter, dan ekspor CSV.

> **Penting:** `sample_data.csv` adalah data simulasi untuk mencoba tampilan. Jangan gunakan sebagai statistik resmi atau hasil penelitian.

## Isi repository

```text
SIPABAMA-SUMUT/
├── app.py                         # Aplikasi utama
├── dashboard.py                   # Grafik, tabel, dan analisis
├── database.py                    # Koneksi dan pembacaan Neon
├── requirements.txt               # Library Python
├── sample_data.csv                # Data demo (simulasi)
├── .gitignore                     # Mencegah secret ikut terunggah
└── .streamlit/
    ├── config.toml                # Tema aplikasi
    └── secrets.toml.example       # Contoh pengaturan Neon (tanpa password asli)
```

## Fitur

- Sumber data: Neon PostgreSQL, unggah CSV, dan demo simulasi.
- Otomatis mendeteksi nama kolom umum; pemetaan kolom dapat disesuaikan lewat sidebar.
- Konversi satuan sumber: ton, kilogram, atau kuintal ke ton.
- Filter tahun, kabupaten/kota, dan kecamatan.
- KPI total produksi, jumlah kabupaten, jumlah kecamatan, dan rata-rata produksi.
- Diagram donat kontribusi produksi per kabupaten.
- Diagram batang perbandingan kabupaten/kota.
- Diagram Top 10 kecamatan.
- Grafik tren tahunan bila kolom tahun tersedia dan mencakup lebih dari satu tahun.
- Interpretasi deskriptif otomatis, tabel peringkat, serta unduh CSV.

## Cara memasukkan ke GitHub dari awal

1. Unduh ZIP proyek ini dan ekstrak di komputer.
2. Buat repository baru di GitHub, misalnya `sipabama-sumut`.
3. Pada repository kosong, pilih **Add file → Upload files**.
4. Unggah seluruh isi folder proyek, termasuk folder tersembunyi `.streamlit`.
5. Pastikan `app.py`, `dashboard.py`, `database.py`, `requirements.txt`, dan `sample_data.csv` berada di root repository.
6. Klik **Commit changes**.

## Menghubungkan Neon

1. Salin connection string PostgreSQL dari Neon Console. Gunakan connection string dengan SSL.
2. Buka Streamlit Community Cloud dan deploy repository ini dengan entrypoint `app.py`.
3. Pada pengaturan deploy, buka **Advanced settings → Secrets**.
4. Tempel format berikut dengan URL database milik sendiri:

```toml
NEON_DATABASE_URL = "postgresql://USERNAME:PASSWORD@HOST/DBNAME?sslmode=require"
```

5. Simpan Secrets dan deploy aplikasi.
6. Buka aplikasi. Pada sidebar pilih **Database Neon**, pilih tabel di schema `public`, lalu klik **Muat data dari Neon**.
7. Pilih kolom kabupaten, kecamatan, jumlah produksi, tahun (jika ada), dan satuan produksi.

Jangan menyimpan password atau connection string asli di `app.py`, `README.md`, atau file yang diunggah ke GitHub. File `.streamlit/secrets.toml` lokal juga tidak boleh di-commit.

## Jika data disimpan pada lebih dari satu tabel

Aplikasi ini dapat memuat satu tabel atau view dari schema `public`. Jika data kabupaten, kecamatan, dan produksi tersimpan di tabel berbeda, kalian bisa membuat **VIEW** di Neon atau memilih opsi **Query SQL khusus** pada sidebar aplikasi. Aplikasi menampilkan daftar tabel dan kolom agar query dapat disesuaikan. Hasil query harus menghasilkan kolom kabupaten, kecamatan, produksi, dan tahun (opsional). Query khusus hanya menerima satu pernyataan SELECT/WITH pada transaksi read-only.

## Struktur data minimal

| Kolom | Wajib | Contoh |
|---|---|---|
| kabupaten | Ya | Karo |
| kecamatan | Ya | Merek |
| produksi | Ya | 1250.50 |
| tahun | Tidak | 2025 |

Kolom boleh memiliki nama berbeda; pilih pemetaannya pada sidebar. Aplikasi mengasumsikan setiap baris merupakan catatan produksi yang dapat dijumlahkan. Pastikan tidak ada duplikasi yang menyebabkan penjumlahan ganda.

## Menjalankan di komputer (opsional)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Untuk koneksi Neon lokal, buat `.streamlit/secrets.toml` (salin dari `secrets.toml.example`) dan isi URL koneksi. File rahasia tersebut sudah diabaikan oleh `.gitignore`.

## Catatan analisis

Grafik dan temuan otomatis bersifat deskriptif berdasarkan data yang dimasukkan dan filter yang dipilih. Dashboard tidak menyimpulkan sebab-akibat. Pastikan satuan, tahun, kelengkapan wilayah, dan duplikasi data sudah diperiksa sebelum menyajikan hasil.
