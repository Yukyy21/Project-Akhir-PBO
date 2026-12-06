# TODO implementasi FinSmart

Status berdasarkan berkas yang ada. Tandai selesai hanya setelah implementasi dan verifikasi.

## Prioritas 1: fondasi domain dan pengujian

- [x] Perbaiki tes polimorfisme yang gagal di `tests/unit/test_transaction.py:158` (aritmetika dilakukan pada string sebelum menjadi `Decimal`); jalankan ulang seluruh tes.
- [x] Tambahkan `tests/unit/test_budget.py` untuk batas pemakaian 80% dan 100%, reset, serta validasi nominal.
- [x] Uji penolakan `NaN` dan `Infinity` pada nominal di `finsmart/domain/money.py` dan perbaiki validasinya bila masih diterima.
- [x] Pastikan satu `TransactionItem` tidak dapat dimiliki bersama oleh beberapa `ExpenseTransaction`; tambahkan pengujian perilakunya.

## Prioritas 2: logika bisnis dan laporan

- [x] Buat `finsmart/services/period_strategy.py` (harian, bulanan, tahunan, total) dengan rentang `[awal, akhir)`.
- [x] Buat `finsmart/services/periodic_summary.py` dan `finsmart/services/report_manager.py` untuk ringkasan harian, bulanan, tahunan, dan net worth.
- [x] Buat `finsmart/services/budget_engine.py` untuk peringatan 80% dan 100% setelah pengeluaran tercatat.
- [x] Tambahkan tes laporan untuk data kosong, batas tengah malam/bulan/tahun, tahun kabisat, dan 10.000 transaksi.

## Prioritas 3: SQLite dan transaksi atomik

- [x] Buat `finsmart/persistence/database.py` berisi skema, versi/migrasi, FK aktif, CHECK, indeks, dan koneksi `:memory:` untuk tes.
- [x] Buat repository akun, kategori, transaksi beserta item, dan budget; gunakan parameterized query dan kembalikan objek domain.
- [x] Batasi penghapusan kategori yang masih dipakai transaksi.
- [x] Buat service pencatatan yang menyatukan perubahan saldo, penyimpanan transaksi/item, dan pembaruan budget dalam satu transaksi SQLite; uji rollback pada setiap tahap gagal dan saldo tidak cukup.
- [x] Tambahkan tes integrasi CRUD, rekonstruksi subclass, dan skenario UC-03.

## Prioritas 4: aplikasi desktop dan ekspor

- [x] Buat `finsmart/app.py` sebagai composition root dan `finsmart/main.py` sebagai entry point.
- [x] Buat tiga layar PySide6: dashboard, form pengeluaran itemized, dan laporan multi-periode; tangani exception dengan pesan ramah pengguna.
- [x] Tampilkan grafik laporan dan alert budget dengan teks serta warna; uji alur UI utama.
- [x] Buat exporter laporan CSV dan PDF beserta tesnya; exporter logbook di akar proyek bukan exporter laporan keuangan.

## Verifikasi setiap tahap

- [x] Jalankan `python -m pytest -q` dan `python -m black --check .`; catat hasil serta kendala pada logbook, tanpa menandai pekerjaan selesai sebelum diverifikasi.

## Catatan verifikasi

- `python -m pytest -q`: lulus, 117 tes (`117 passed in 3.33s`).
- `python -m black --check .`: lulus, 43 berkas tidak perlu diformat.
- `git diff --check`: lulus.
- Dependensi pytest, Black, dan ReportLab semula belum tersedia pada interpreter aktif; dipasang untuk menjalankan tes dan ekspor PDF. Tidak ada perubahan pada `requirements.txt` karena dependensi tersebut sudah tercantum.
