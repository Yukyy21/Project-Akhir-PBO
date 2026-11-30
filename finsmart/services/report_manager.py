"""Pengelola agregasi laporan keuangan lintas akun dan transaksi."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from datetime import date, datetime
from decimal import Decimal

from finsmart.domain.account import Account
from finsmart.domain.enums import ItemType, TransactionType
from finsmart.domain.exceptions import ValidationError
from finsmart.domain.money import ZERO, format_rupiah
from finsmart.domain.protocols import Reportable
from finsmart.domain.transaction import ExpenseTransaction, Transaction
from finsmart.services.period_strategy import (
    DailyPeriod,
    MonthlyPeriod,
    PeriodStrategy,
    TotalPeriod,
    YearlyPeriod,
    to_naive,
)
from finsmart.services.periodic_summary import PeriodicSummary


def _tambah(peta: dict[object, Decimal], kunci: object, nominal: Decimal) -> None:
    peta[kunci] = peta.get(kunci, ZERO) + nominal


class FinancialReportManager(Reportable):
    """Menghitung ringkasan harian, bulanan, tahunan, dan total.

    Transfer tidak dihitung sebagai pemasukan maupun pengeluaran karena hanya
    memindahkan dana antar akun; transaksi tersebut tetap dihitung sebagai
    aktivitas pada periode bersangkutan.
    """

    def __init__(
        self,
        accounts: Iterable[Account] = (),
        transactions: Iterable[Transaction] = (),
    ) -> None:
        self._accounts: list[Account] = list(accounts)
        self._transactions: list[Transaction] = list(transactions)

    def add_account(self, account: Account) -> None:
        """Menambahkan akun ke dalam agregasi net worth."""
        self._accounts.append(account)

    def add_transaction(self, transaction: Transaction) -> None:
        """Menambahkan transaksi ke dalam agregasi laporan."""
        self._transactions.append(transaction)

    def get_daily_summary(self, day: date | datetime) -> PeriodicSummary:
        """Ringkasan untuk satu hari kalender."""
        return self.get_summary(DailyPeriod(day))

    def get_monthly_summary(self, month: int, year: int) -> PeriodicSummary:
        """Ringkasan untuk satu bulan pada tahun tertentu."""
        return self.get_summary(MonthlyPeriod(year, month))

    def get_yearly_summary(self, year: int) -> PeriodicSummary:
        """Ringkasan untuk satu tahun kalender."""
        return self.get_summary(YearlyPeriod(year))

    def get_total_summary(self) -> PeriodicSummary:
        """Ringkasan seluruh transaksi yang tersedia."""
        return self.get_summary(TotalPeriod())

    def get_total_net_worth(self) -> Decimal:
        """Menjumlahkan saldo seluruh akun yang dikelola."""
        return sum((account.balance for account in self._accounts), ZERO)

    def get_summary(self, period: PeriodStrategy) -> PeriodicSummary:
        """Mengagregasi transaksi memakai strategi periode yang diberikan."""
        start, end = period.get_range()
        return self._ringkas(
            period.contains,
            start,
            end,
            period.label,
            period.day_count,
        )

    def build_report(self, start: datetime, end: datetime) -> str:
        """Membangun laporan teks untuk rentang ``[start, end)``."""
        awal = to_naive(start)
        akhir = to_naive(end)
        if akhir < awal:
            raise ValidationError("Akhir laporan tidak boleh sebelum awal laporan.")
        ringkasan = self._ringkas(
            lambda timestamp: awal <= to_naive(timestamp) < akhir,
            awal,
            akhir,
            f"Rentang {awal.date().isoformat()} s.d. {akhir.date().isoformat()}",
            max(1, (akhir - awal).days),
        )
        return self.format_summary(ringkasan)

    def format_summary(self, ringkasan: PeriodicSummary) -> str:
        """Memformat ringkasan menjadi teks laporan yang ramah dibaca."""
        baris = [f"Laporan {ringkasan.label}"]
        if ringkasan.start is not None and ringkasan.end is not None:
            baris.append(
                "Periode: "
                f"{ringkasan.start.isoformat(timespec='seconds')} <= t < "
                f"{ringkasan.end.isoformat(timespec='seconds')}"
            )
        baris.extend(
            [
                f"Total pemasukan: {format_rupiah(ringkasan.total_income)}",
                f"Total pengeluaran: {format_rupiah(ringkasan.total_expense)}",
                f"Arus kas bersih: {format_rupiah(ringkasan.net_cash_flow)}",
                f"Makanan: {format_rupiah(ringkasan.food_total)}",
                f"Minuman: {format_rupiah(ringkasan.beverage_total)}",
                f"Rata-rata pengeluaran harian: "
                f"{format_rupiah(ringkasan.average_daily_expense)}",
                f"Tingkat tabungan: {ringkasan.savings_rate:.1f}%",
                f"Net worth: {format_rupiah(ringkasan.net_worth)}",
                f"Jumlah transaksi: {ringkasan.transaction_count}",
            ]
        )
        if ringkasan.by_category:
            baris.append("Pengeluaran per kategori:")
            for kategori, nominal in sorted(ringkasan.by_category.items()):
                porsi = ringkasan.category_shares[kategori]
                baris.append(f"- {kategori}: {format_rupiah(nominal)} ({porsi:.1f}%)")
        return "\n".join(baris)

    def _ringkas(
        self,
        predicate: Callable[[datetime], bool],
        start: datetime,
        end: datetime,
        label: str,
        day_count: int,
    ) -> PeriodicSummary:
        total_income = ZERO
        total_expense = ZERO
        food_total = ZERO
        beverage_total = ZERO
        by_category: dict[str, Decimal] = {}
        by_day: dict[date, Decimal] = {}
        by_month: dict[int, Decimal] = {}
        jumlah_transaksi = 0

        for transaksi in self._transactions:
            if not predicate(transaksi.timestamp):
                continue
            jumlah_transaksi += 1
            nominal = transaksi.amount
            jenis = transaksi.get_transaction_type()
            if jenis == TransactionType.INCOME.value:
                total_income += nominal
                continue
            if jenis != TransactionType.EXPENSE.value:
                continue

            total_expense += nominal
            nama_kategori = (
                transaksi.category.name
                if transaksi.category is not None
                else "Tanpa Kategori"
            )
            _tambah(by_category, nama_kategori, nominal)
            _tambah(by_day, transaksi.timestamp.date(), nominal)
            _tambah(by_month, transaksi.timestamp.month, nominal)

            if isinstance(transaksi, ExpenseTransaction):
                for item in transaksi.items:
                    subtotal = item.get_subtotal()
                    if item.item_type is ItemType.FOOD:
                        food_total += subtotal
                    elif item.item_type is ItemType.BEVERAGE:
                        beverage_total += subtotal

        return PeriodicSummary(
            label=label,
            start=start,
            end=end,
            total_income=total_income,
            total_expense=total_expense,
            food_total=food_total,
            beverage_total=beverage_total,
            by_category=by_category,
            by_day=by_day,
            by_month=by_month,
            transaction_count=jumlah_transaksi,
            day_count=day_count,
            net_worth=self.get_total_net_worth(),
        )
