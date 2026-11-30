"""Pengujian agregasi laporan: kosong, batas periode, kabisat, dan performa."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from time import perf_counter

import pytest

from finsmart.domain.account import BankAccount, CashAccount
from finsmart.domain.category import Category
from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import ValidationError
from finsmart.domain.protocols import Reportable
from finsmart.domain.transaction import (
    ExpenseTransaction,
    IncomeTransaction,
    Transaction,
)
from finsmart.domain.transaction_item import TransactionItem
from finsmart.services.report_manager import FinancialReportManager


def _transaksi_contoh(
    cash: CashAccount, bank: BankAccount
) -> tuple[list[Transaction], Category]:
    minuman = Category("cat-drink", "Minuman")
    transaksi: list[Transaction] = [
        IncomeTransaction(
            "in-2023",
            5_000_000,
            account=bank,
            timestamp=datetime(2023, 12, 31, 23, 59, 59, 999999),
        ),
        ExpenseTransaction(
            "ex-2023",
            account=cash,
            timestamp=datetime(2023, 12, 31, 23, 59, 59, 999999),
            items=[TransactionItem("it-2023", "Roti", ItemType.FOOD, 1, 10_000)],
        ),
        IncomeTransaction(
            "in-jan", 1_000_000, account=bank, timestamp=datetime(2024, 1, 1)
        ),
        IncomeTransaction(
            "in-feb", 10_000_000, account=bank, timestamp=datetime(2024, 2, 29, 8)
        ),
        ExpenseTransaction(
            "ex-feb",
            account=cash,
            timestamp=datetime(2024, 2, 29, 23, 59, 59, 999999),
            items=[
                TransactionItem("it-feb-1", "Nasi Soto", ItemType.FOOD, 1, 20_000),
                TransactionItem("it-feb-2", "Es Jeruk", ItemType.BEVERAGE, 1, 5_000),
            ],
        ),
        IncomeTransaction(
            "in-mar", 2_000_000, account=bank, timestamp=datetime(2024, 3, 1)
        ),
        ExpenseTransaction(
            "ex-mar",
            account=cash,
            category=minuman,
            timestamp=datetime(2024, 3, 1, 0, 0, 1),
            items=[TransactionItem("it-mar", "Kopi", ItemType.BEVERAGE, 1, 5_000)],
        ),
    ]
    return transaksi, minuman


def test_data_kosong_tetap_menghasilkan_ringkasan_nol(
    cash: CashAccount, bank: BankAccount
) -> None:
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=[])
    ringkasan = pengelola.get_daily_summary(date(2024, 3, 1))

    assert ringkasan.total_income == Decimal("0")
    assert ringkasan.total_expense == Decimal("0")
    assert ringkasan.net_cash_flow == Decimal("0")
    assert ringkasan.transaction_count == 0
    assert ringkasan.by_category == {}
    assert ringkasan.by_day == {}
    assert ringkasan.net_worth == Decimal("600000")


def test_batas_harian_dan_isi_makanan_minuman(
    cash: CashAccount, bank: BankAccount, food_category: Category
) -> None:
    transaksi, _ = _transaksi_contoh(cash, bank)
    transaksi[4] = ExpenseTransaction(
        "ex-feb",
        account=cash,
        category=food_category,
        timestamp=datetime(2024, 2, 29, 23, 59, 59, 999999),
        items=[
            TransactionItem("it-feb-1", "Nasi Soto", ItemType.FOOD, 1, 20_000),
            TransactionItem("it-feb-2", "Es Jeruk", ItemType.BEVERAGE, 1, 5_000),
        ],
    )
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=transaksi)

    february = pengelola.get_daily_summary(date(2024, 2, 29))
    assert february.total_expense == Decimal("25000")
    assert february.food_total == Decimal("20000")
    assert february.beverage_total == Decimal("5000")
    assert february.total_income == Decimal("10000000")
    assert february.by_category == {"Makanan": Decimal("25000")}
    assert february.by_day == {date(2024, 2, 29): Decimal("25000")}
    assert february.transaction_count == 2
    assert february.day_count == 1

    maret = pengelola.get_daily_summary(date(2024, 3, 1))
    assert maret.total_income == Decimal("2000000")
    assert maret.total_expense == Decimal("5000")
    assert maret.by_category == {"Minuman": Decimal("5000")}
    assert maret.transaction_count == 2


def test_batas_bulan_dan_tahun(cash: CashAccount, bank: BankAccount) -> None:
    transaksi, _ = _transaksi_contoh(cash, bank)
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=transaksi)

    desember = pengelola.get_monthly_summary(12, 2023)
    assert desember.total_income == Decimal("5000000")
    assert desember.total_expense == Decimal("10000")
    assert desember.end == datetime(2024, 1, 1)

    januari = pengelola.get_monthly_summary(1, 2024)
    assert januari.total_income == Decimal("1000000")
    assert januari.total_expense == Decimal("0")

    tahun_2023 = pengelola.get_yearly_summary(2023)
    assert tahun_2023.total_income == Decimal("5000000")
    assert tahun_2023.day_count == 365

    tahun_2024 = pengelola.get_yearly_summary(2024)
    assert tahun_2024.total_income == Decimal("13000000")
    assert tahun_2024.total_expense == Decimal("30000")
    assert tahun_2024.day_count == 366
    assert tahun_2024.by_month[2] == Decimal("25000")


def test_tahun_kabisat_memasukkan_29_februari(
    cash: CashAccount, bank: BankAccount
) -> None:
    transaksi, _ = _transaksi_contoh(cash, bank)
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=transaksi)

    february = pengelola.get_monthly_summary(2, 2024)
    assert february.day_count == 29
    assert february.by_day == {date(2024, 2, 29): Decimal("25000")}
    assert february.average_daily_expense == Decimal("25000") / Decimal("29")

    maret = pengelola.get_monthly_summary(2, 2023)
    assert maret.total_expense == Decimal("0")
    assert maret.day_count == 28


def test_ringkasan_total_dan_net_worth(cash: CashAccount, bank: BankAccount) -> None:
    transaksi, _ = _transaksi_contoh(cash, bank)
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=transaksi)

    total = pengelola.get_total_summary()
    assert total.total_income == Decimal("18000000")
    assert total.total_expense == Decimal("40000")
    assert total.net_cash_flow == Decimal("17960000")
    assert total.transaction_count == 7
    assert total.net_worth == Decimal("600000")
    assert pengelola.get_total_net_worth() == Decimal("600000")
    assert isinstance(pengelola, Reportable)


def test_laporan_teks_dan_rentang_tidak_valid(
    cash: CashAccount, bank: BankAccount
) -> None:
    transaksi, _ = _transaksi_contoh(cash, bank)
    pengelola = FinancialReportManager(accounts=[cash, bank], transactions=transaksi)

    laporan = pengelola.build_report(datetime(2024, 3, 1), datetime(2024, 3, 2))
    assert "Laporan Rentang 2024-03-01" in laporan
    assert "Total pemasukan: Rp2.000.000" in laporan
    assert "Minuman" in laporan

    with pytest.raises(ValidationError):
        pengelola.build_report(datetime(2024, 3, 2), datetime(2024, 3, 1))


def test_agregasi_10000_transaksi_di_bawah_500_ms() -> None:
    daftar: list[Transaction] = []
    for indeks in range(10_000):
        waktu = datetime(2024, 1 + indeks % 12, 1 + indeks % 28, 12)
        if indeks % 2 == 0:
            daftar.append(
                ExpenseTransaction(
                    f"ex-{indeks}",
                    timestamp=waktu,
                    items=[
                        TransactionItem(
                            f"it-{indeks}", "Item", ItemType.OTHER, 1, 1_000
                        )
                    ],
                )
            )
        else:
            daftar.append(IncomeTransaction(f"in-{indeks}", 1_000, timestamp=waktu))

    pengelola = FinancialReportManager(transactions=daftar)
    mulai = perf_counter()
    ringkasan = pengelola.get_monthly_summary(1, 2024)
    durasi = perf_counter() - mulai

    assert durasi < 0.5
    assert ringkasan.transaction_count == 834
    assert ringkasan.total_expense == Decimal("834000")
