# Pengaturan koneksi Neon (ringkas)

1. Buka Neon Console dan pilih proyek/database yang digunakan.
2. Cari bagian **Connect** lalu salin connection string PostgreSQL.
3. Jangan kirim connection string yang berisi password di chat atau unggah ke GitHub.
4. Di Streamlit Community Cloud, buka pengaturan aplikasi → **Secrets**.
5. Tambahkan satu baris:

```toml
NEON_DATABASE_URL = "postgresql://USERNAME:PASSWORD@HOST/DBNAME?sslmode=require"
```

6. Simpan. Di aplikasi, pilih sumber **Database Neon**, pilih tabel atau view dari schema `public`, klik **Muat data dari Neon**, lalu petakan kolom.

Jika data tersimpan dalam beberapa tabel, buat VIEW di Neon yang menggabungkan tabel-tabel tersebut terlebih dahulu.
