# FinSmart

FinSmart adalah aplikasi desktop pengelolaan keuangan personal berbasis Python. Proyek ini dibuat untuk menerapkan konsep Pemrograman Berorientasi Objek melalui pencatatan pengeluaran, pengelolaan akun keuangan, dan laporan.

## Fitur

- Pendaftaran dan login pengguna lokal dengan kata sandi yang disimpan sebagai hash.
- Data keuangan terpisah untuk setiap pengguna.
- Role **admin** dan **user**. Admin dapat mengubah role, mengarsipkan pengguna, dan memulihkan pengguna yang diarsipkan.
- Pembuatan akun keuangan tunai, bank, dan e-wallet, serta kategori transaksi.
- Pencatatan pengeluaran berdasarkan item, dengan saldo dan total yang diperbarui setelah transaksi disimpan.
- Dashboard yang menampilkan kekayaan bersih, daftar akun, dan status anggaran.
- Laporan harian, bulanan, tahunan, dan keseluruhan beserta grafik tren yang tersedia.
- Ekspor laporan periode terpilih ke CSV dan PDF melalui layar laporan.

## Kebutuhan

- Python 3.12 atau lebih baru.
- Dependensi Python yang tercantum dalam `requirements.txt`, termasuk PySide6, Matplotlib, ReportLab, pytest, dan Black.

## Instalasi dan menjalankan aplikasi

Di PowerShell, dari folder proyek:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m finsmart.main
```

Jika virtual environment sudah tersedia, jalankan perintah instalasi dependensi dan perintah terakhir saja.

## Penggunaan awal

1. Pada layar login, masukkan username dan kata sandi minimal 8 karakter, lalu pilih **Daftar**.
2. Masuk menggunakan akun yang baru dibuat. Pengguna pertama menjadi admin; pengguna berikutnya mendapat role `user`.
3. Pilih **Kelola → Tambah akun keuangan**, isi nama dan saldo awal, lalu simpan. Tambahkan kategori melalui menu **Kelola** jika diperlukan.
4. Buka tab **Pengeluaran** untuk mencatat transaksi, atau **Laporan** untuk melihat ringkasan.
5. Admin dapat membuka **Kelola pengguna** untuk mengubah role atau mengarsipkan dan memulihkan pengguna. Pengguna yang dipulihkan kembali memiliki role `user`.

Untuk mengatur anggaran, pilih **Kelola → Atur anggaran**, lalu pilih kategori dan isi batas bulanan. Pemakaian anggaran direset secara manual melalui tombol **Reset pemakaian** pada awal periode baru; reset tidak menghapus transaksi. Anggaran baru mulai mencatat pemakaian dari transaksi berikutnya. Pada tab **Laporan**, pilih periode lalu gunakan **Ekspor CSV** atau **Ekspor PDF**. Pilih nama berkas yang belum ada.

Data disimpan secara lokal dalam berkas SQLite di direktori kerja saat aplikasi dijalankan. Data keuangan lama pada `finsmart.sqlite3` digunakan oleh pengguna pertama yang mendaftar. Pengarsipan menonaktifkan akses pengguna tanpa menghapus database keuangannya. Login ini memisahkan penggunaan dalam aplikasi; berkas database lokal tidak dienkripsi.

## Pengujian

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m black --check .
```

## Struktur proyek

```text
finsmart/
  domain/       Model dan aturan domain keuangan
  services/     Layanan aplikasi dan perhitungan
  persistence/  Koneksi SQLite dan repository
  ui/           Antarmuka desktop PySide6
  app.py        Perakitan dependensi dan alur aplikasi
  main.py       Titik masuk aplikasi
tests/
  unit/         Pengujian unit
  integration/  Pengujian integrasi dan alur UI
```
