---
name: finsmart-python-oop
description: Panduan membangun FinSmart, aplikasi keuangan personal desktop berbasis Python OOP (PySide6, SQLite, pytest). Pakai saat menulis, mengubah, menguji, atau me-review kode proyek FinSmart.
---

# FinSmart: Personal Financial Management System (Python OOP)

Skill ini adalah acuan tunggal untuk mengerjakan kode proyek **FinSmart**, aplikasi desktop pengelolaan keuangan personal multi-kategori, multi-periode, dengan pencatatan pengeluaran harian yang berbutir (itemized). Proyek ini tugas mata kuliah Pemrograman Berorientasi Objek (IF 7 D), Teknik Informatika, Universitas Trunojoyo Madura. Tujuan utamanya: **menerapkan PBO secara nyata dan terlihat jelas di kode** (Encapsulation, Inheritance, Polymorphism, Abstraction, Composition).

Selalu jawab, beri komentar, dan tulis docstring dalam **Bahasa Indonesia** kecuali nama identifier (Inggris, sesuai spesifikasi kelas).

## 1. Stack

| Komponen | Pilihan |
|---|---|
| Bahasa | Python 3.12+ (type hints wajib) |
| GUI | PySide6 (Qt for Python), Qt Designer opsional |
| Database | SQLite 3 via modul `sqlite3` (tanpa ORM) |
| Konfigurasi | modul `json` bawaan |
| Ekspor | modul `csv` + ReportLab (PDF) |
| Grafik | Matplotlib (embed di PySide6 via `FigureCanvasQTAgg`) |
| Test | pytest (unittest boleh untuk kasus sederhana) |
| Style | PEP 8, Black, prinsip SOLID |

Dependensi minimum: `PySide6`, `matplotlib`, `reportlab`, `pytest`.

## 2. Arsitektur: MVC dengan 4 lapisan

Aturan arah dependensi: **UI -> Service -> Domain**, dan **Service -> Persistence**. Domain tidak boleh meng-import apa pun dari lapisan lain, apalagi PySide6 atau sqlite3.

```
finsmart/
  domain/            # Entity layer (murni Python, tanpa I/O)
    enums.py         # ItemType (FOOD, BEVERAGE, SNACK, OTHER), TransactionType
    exceptions.py    # FinSmartError, InsufficientBalanceError, InvalidAmountError, ...
    category.py      # Category
    account.py       # Account (ABC), CashAccount, BankAccount, EWalletAccount
    transaction.py   # Transaction (ABC), ExpenseTransaction, IncomeTransaction, TransferTransaction
    transaction_item.py  # TransactionItem
    budget.py        # Budget
    protocols.py     # Reportable, Exportable (typing.Protocol)
  services/          # Business logic layer
    report_manager.py    # FinancialReportManager
    periodic_summary.py  # PeriodicSummary (dataclass)
    budget_engine.py     # BudgetEngine (cek 80% dan 100%)
    period_strategy.py   # Strategy: Daily/Monthly/Yearly/Total
    exporters.py         # CsvExporter, PdfExporter
  persistence/       # Data access layer
    database.py      # DatabaseConnection (satu titik koneksi, skema, migrasi)
    account_repository.py
    transaction_repository.py
    category_repository.py
    budget_repository.py
  ui/                # Boundary layer (PySide6)
    main_dashboard.py          # MainDashboardController
    transaction_form.py        # TransactionFormController
    report_view.py             # ReportViewController
  app.py             # composition root: rakit semua dependensi
  main.py            # entry point
tests/
  unit/  integration/
```

Letakkan wiring (membuat repository, service, controller) hanya di `app.py` (composition root). Kelas lain menerima dependensi lewat konstruktor (dependency injection) supaya mudah di-test.

## 3. Spesifikasi kelas domain

### 3.1 Hierarki Transaction (abstract)

`Transaction(ABC)`: atribut privat `_id: str`, `_timestamp: datetime`, `_amount`, `_note: str`, `_category: Category`, `_account: Account`.
- `amount` adalah `property` dengan setter yang memvalidasi (> 0), melempar `InvalidAmountError`.
- `get_id() -> str`.
- `@abstractmethod execute() -> None`, `@abstractmethod rollback() -> None`.
- `get_transaction_type() -> str` (dioverride tiap subclass).

Subclass konkret:
- **ExpenseTransaction**: punya `_items: list[TransactionItem]` dan `merchant_name`. Metode: `add_item`, `remove_item`, `calculate_total_from_items() -> float`. `amount` selalu diturunkan dari total item (jangan biarkan tidak sinkron). `execute()` memanggil `account.withdraw(total)`; `rollback()` mengembalikan dengan `deposit`.
- **IncomeTransaction**: `source: str`, `is_recurring: bool`. `execute()` = `deposit`.
- **TransferTransaction**: akun asal dan tujuan, `admin_fee`. `execute()` harus atomik: withdraw (amount + fee) dari asal, deposit amount ke tujuan; jika langkah kedua gagal, rollback langkah pertama.

### 3.2 TransactionItem (komponen komposisi)

`item_id`, `item_name`, `item_type: ItemType`, `quantity: int` (> 0), `unit_price` (>= 0), `get_subtotal() = quantity * unit_price`. `quantity` dan `unit_price` adalah property bervalidasi. `TransactionItem` **hidup dan mati bersama** `ExpenseTransaction` (komposisi, bukan agregasi): tidak dibuat/dipakai di luar transaksi induk.

### 3.3 Hierarki Account (abstract)

`Account(ABC)`: `_account_id`, `_account_name`, `_balance` (privat). `balance` hanya-baca (property tanpa setter). Perubahan saldo **hanya** lewat `deposit(amount)` dan `withdraw(amount)`:
- `deposit`: tolak amount <= 0 (`InvalidAmountError`).
- `withdraw`: tolak amount <= 0, dan jika saldo kurang lempar `InsufficientBalanceError` tanpa mengubah saldo.
- `@abstractmethod get_account_details() -> str`.

Subclass: `CashAccount` (lokasi fisik), `BankAccount` (nomor rekening, nama bank), `EWalletAccount` (nomor telepon, nama penyedia: GoPay/OVO/ShopeePay).

### 3.4 Budget dan Category

`Budget`: `budget_id`, `category`, `monthly_limit`, `current_expense`; metode `record_expense`, `reset_budget`, `get_remaining_budget`, `get_percentage_used`. Ambang peringatan: **80%** (warning) dan **100%** (exceeded). `Category` dapat ditambah, diubah, dihapus secara dinamis (FR-05); larang hapus kategori yang masih dipakai transaksi, atau pindahkan ke kategori lain.

### 3.5 Protocol / kontrak

`Reportable` dan `Exportable` didefinisikan dengan `typing.Protocol` (duck typing + type checking). `FinancialReportManager` merealisasikannya. Gunakan `ABC` untuk hierarki yang butuh implementasi dasar bersama (Transaction, Account), dan `Protocol` untuk kontrak perilaku murni.

## 4. Peta penerapan prinsip PBO (jaga agar tetap terlihat di kode)

| Prinsip | Wujud di kode |
|---|---|
| Encapsulation | atribut `_privat`, `@property` + setter bervalidasi, saldo hanya lewat `deposit/withdraw` |
| Inheritance | Transaction -> Expense/Income/Transfer; Account -> Cash/Bank/EWallet |
| Polymorphism | `execute()`, `rollback()`, `get_transaction_type()`, `get_account_details()` dipanggil via tipe basis; duck typing untuk exporter |
| Abstraction | `ABC` + `@abstractmethod`, `typing.Protocol` |
| Composition | `ExpenseTransaction` memiliki `list[TransactionItem]` |
| Aggregation | `FinancialReportManager` memegang koleksi Account dan Transaction |
| Strategy | tiap periode laporan = class strategi sendiri, dipilih lewat komposisi |
| Repository/DAO | semua SQL hanya di `persistence/` |

Python tidak punya method overloading berbasis signature. Gunakan parameter default, `*args/**kwargs`, atau `functools.singledispatchmethod` bila perlu, dan jangan menyebutnya "overloading" di dokumentasi.

## 5. Aturan bisnis wajib (jangan dilanggar)

1. **Saldo tidak boleh negatif.** Validasi kecukupan saldo sebelum pengeluaran/transfer (FR-04, UC-13). Gagal -> `InsufficientBalanceError`, transaksi **tidak disimpan**, saldo tidak berubah.
2. **Tidak ada nilai negatif** pada field numerik apa pun (NFR-04): amount, quantity, unit_price, monthly_limit, saldo awal.
3. **Total expense = jumlah subtotal item.** Satu sumber kebenaran, dihitung dari item.
4. **Atomik**: ubah saldo + simpan transaksi + update budget dalam **satu transaksi SQLite** (`with conn:`); jika salah satu gagal, semua dibatalkan.
5. Setelah pengeluaran tersimpan, evaluasi budget kategori terkait dan picu alert di 80% dan 100%.
6. Net worth = jumlah saldo seluruh akun aktif, dihitung real-time.
7. Pecahan uang: **gunakan `Decimal`** di dalam domain dan simpan di SQLite sebagai integer rupiah (atau TEXT Decimal) agar bebas galat floating point. Spesifikasi proposal menulis `float`; jika tim tetap memakai `float`, bulatkan dengan konsisten dan catat keputusannya di README.
8. Waktu: simpan `timestamp` ISO 8601; filter periode berdasarkan rentang tanggal `[awal, akhir)`.

## 6. Exception handling (NFR-03: tidak boleh crash)

Buat hirarki di `domain/exceptions.py`:

```python
class FinSmartError(Exception): ...
class InvalidAmountError(FinSmartError): ...
class InsufficientBalanceError(FinSmartError): ...
class ValidationError(FinSmartError): ...
class RepositoryError(FinSmartError): ...
```

Domain dan service melempar exception spesifik. **Controller UI** menangkapnya dan menampilkan `QMessageBox` yang ramah, tidak pernah membiarkan traceback sampai ke pengguna. Jangan `except Exception: pass`.

## 7. Persistensi (SQLite + Repository)

Tabel inti: `accounts`, `categories`, `transactions`, `transaction_items`, `budgets`. Pakai `FOREIGN KEY` (aktifkan `PRAGMA foreign_keys = ON`), `CHECK (amount > 0)`, `CHECK (quantity > 0)`, dan indeks pada `transactions(timestamp)` serta `transactions(account_id)`.

Aturan repository:
- Satu kelas per agregat; antarmuka: `add`, `get_by_id`, `list_all`, `list_between(start, end)`, `update`, `delete`.
- **Parameterized query saja** (`?`), tidak ada string-format SQL.
- Repository mengembalikan **objek domain**, bukan tuple/Row mentah. Rekonstruksi subclass yang tepat (mis. kolom `type` -> `ExpenseTransaction`) lewat factory kecil, jangan `if/else` tersebar.
- `DatabaseConnection` mengelola koneksi, pembuatan skema (`CREATE TABLE IF NOT EXISTS`), dan versi skema. Untuk test, injeksi `:memory:`.
- Konfigurasi/pengaturan ringan boleh JSON; data transaksional tetap SQLite.

## 8. Agregasi multi-periode (FinancialReportManager)

Empat level (FR-06 s.d. FR-09):

| Level | Metode | Isi minimal |
|---|---|---|
| Harian | `get_daily_summary(date)` | total income, expense, net; makan vs minum; sisa kuota harian |
| Bulanan | `get_monthly_summary(month, year)` | akumulasi, rata-rata harian, proporsi per kategori, tren harian |
| Tahunan | `get_yearly_summary(year)` | per-bulan, savings rate, pertumbuhan saldo |
| Total | `get_total_net_worth()` | net worth lintas akun |

`PeriodicSummary` adalah `@dataclass(frozen=True)` berisi hasil agregasi (total_income, total_expense, net_cash_flow, food_total, beverage_total, by_category, dst.). Implementasikan pemilihan periode dengan pola **Strategy** (class `DailyPeriod`, `MonthlyPeriod`, `YearlyPeriod`, `TotalPeriod` dengan metode `contains(timestamp)`), bukan rantai `if period == ...`.

Target kinerja (NFR-02): agregasi < 500 ms untuk 10.000 transaksi. Agregasi boleh dilakukan di Python atas hasil query berfilter tanggal, atau `GROUP BY` SQL jika perlu; ukur dengan test performa.

## 9. Ekspor (FR-11)

`CsvExporter` (modul `csv`, `newline=""`, encoding `utf-8-sig` agar terbuka rapi di Excel) dan `PdfExporter` (ReportLab). Keduanya memenuhi `Exportable`. Ekspor memuat periode, ringkasan, dan tabel transaksi dengan rincian item. Kembalikan `bool`/lempar `RepositoryError`/`OSError` tertangani; jangan menimpa berkas tanpa konfirmasi UI.

## 10. GUI (PySide6)

Tiga layar: **Dashboard Utama**, **Form Pengeluaran Itemized**, **Laporan Multi-Periode & Analisis**.
- UI tipis: controller hanya menerjemahkan event -> pemanggilan service -> render hasil. **Tidak ada logika bisnis di widget.**
- Pakai signal/slot; operasi berat jangan memblokir thread UI.
- Form pengeluaran: tabel item dinamis (nama, qty, harga, tipe), subtotal dan total terhitung otomatis; target NFR-01: catat transaksi dalam maksimal 3 klik.
- Budget alert: tampilkan peringatan visual pada 80% (kuning) dan 100% (merah), jangan hanya mengandalkan warna (sertakan teks/ikon).
- Grafik Matplotlib di layar laporan: tren harian (bulanan), perbandingan antar-bulan (tahunan), proporsi kategori.

## 11. Pengujian

Pytest, struktur `tests/unit` dan `tests/integration`. Minimal wajib ada:

- Account: deposit valid/invalid, withdraw cukup/kurang, saldo tidak berubah saat gagal.
- TransactionItem: subtotal, validasi qty dan harga negatif/nol.
- ExpenseTransaction: total dari banyak item (contoh proposal: Nasi Soto 20.000 + Es Jeruk 5.000 = 25.000), execute/rollback, polimorfisme via daftar `list[Transaction]`.
- TransferTransaction: atomik, termasuk kegagalan di tengah.
- Budget: ambang 80% dan 100%.
- FinancialReportManager: harian/bulanan/tahunan/total, termasuk data kosong, batas tengah malam, pergantian bulan/tahun, tahun kabisat.
- Repository (SQLite `:memory:`): CRUD, rekonstruksi subclass, rollback saat gagal.
- Ekspor: berkas CSV terbentuk dan isinya benar; PDF terbentuk tanpa error.
- Skenario black-box dari use case UC-03 (alur utama dan alur alternatif saldo kurang).

Gunakan fixture untuk akun dan kategori contoh. Test harus deterministik (jangan bergantung pada `datetime.now()`; injeksi waktu).

## 12. Konvensi kode

- Type hints lengkap; jalankan `mypy` bila memungkinkan. Docstring gaya Google/NumPy dalam Bahasa Indonesia.
- Nama: kelas `PascalCase`, fungsi/variabel `snake_case`, konstanta `UPPER_CASE`, atribut internal `_nama`.
- Satu kelas utama per berkas; hindari berkas > ~300 baris.
- Prefer komposisi daripada pewarisan berlapis; hierarki maksimal 2 tingkat.
- `from __future__ import annotations` di modul yang saling mereferensi tipe.
- Tanpa variabel global mutable; tanpa singleton tersembunyi.
- Jalankan `black .` dan `pytest -q` sebelum menganggap tugas selesai.

## 13. Alur kerja saat mengerjakan tugas

1. Tentukan lapisan mana yang disentuh (domain/service/persistence/ui) dan kode FR/UC terkait.
2. Mulai dari **domain** dan **test**-nya dulu; baru service, repository, lalu UI.
3. Tulis test yang gagal, implementasikan, jalankan `pytest`.
4. Pastikan aturan bisnis di bagian 5 tetap terjaga dan penerapan PBO di bagian 4 tetap eksplisit.
5. Jangan menambah dependensi di luar bagian 1 tanpa alasan kuat.
6. Jika diminta fitur di luar lingkup (AI, API bank, multi-user), tandai sebagai pengembangan lanjutan dan jangan merusak arsitektur yang ada.

## 14. Rencana sprint (konteks prioritas)

1. Minggu 1-2: domain model dan fondasi PBO (Account, Transaction, Item, exception).
2. Minggu 3-4: logika bisnis dan mesin agregasi (ReportManager, BudgetEngine).
3. Minggu 5: persistensi SQLite dan repository.
4. Minggu 6-7: GUI PySide6 dan controller.
5. Minggu 8: ekspor CSV/PDF, pengujian sistem, finalisasi.

Pembagian peran tim: Ari (arsitektur PBO, Transaction, agregasi), Bagus (GUI PySide6, Matplotlib), Rizky (SQLite/DAO, ekspor, pytest). Hormati batas modul saat menyarankan perubahan lintas lapisan.

## 15. Checklist sebelum selesai

- [ ] Tidak ada import PySide6/sqlite3 di `domain/`
- [ ] Tidak ada SQL di luar `persistence/`
- [ ] Tidak ada logika bisnis di `ui/`
- [ ] Semua field numerik tervalidasi (tidak negatif)
- [ ] Saldo tidak bisa negatif; gagal tidak mengubah state
- [ ] Operasi tulis majemuk atomik (satu transaksi DB)
- [ ] Test baru ada dan `pytest` hijau; `black` bersih
- [ ] Docstring dan type hints lengkap

Rencana pekerjaan dan statusnya dicatat terpisah di `todo.md`.
