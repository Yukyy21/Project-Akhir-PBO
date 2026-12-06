"""Tes ekspor CSV dan PDF untuk laporan keuangan."""

from datetime import datetime
from decimal import Decimal

import pytest

from finsmart.domain.account import CashAccount
from finsmart.domain.category import Category
from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import RepositoryError
from finsmart.domain.transaction import ExpenseTransaction
from finsmart.domain.transaction_item import TransactionItem
from finsmart.services.exporters import CsvExporter, PdfExporter
from finsmart.services.periodic_summary import PeriodicSummary


def _report_data():
    category = Category("food", "Makanan")
    expense = ExpenseTransaction(
        "expense",
        account=CashAccount("cash", "Dompet", initial_balance=5_000),
        category=category,
        timestamp=datetime(2024, 1, 2, 12),
        items=[TransactionItem("item", "Nasi", ItemType.FOOD, 1, 5_000)],
    )
    summary = PeriodicSummary(
        label="Harian 2024-01-02",
        total_expense=Decimal("5000"),
        by_category={"Makanan": Decimal("5000")},
    )
    return summary, [expense]


def test_csv_memuat_ringkasan_dan_rincian_item(tmp_path) -> None:
    summary, transactions = _report_data()
    destination = tmp_path / "report.csv"

    assert CsvExporter(summary, transactions).export(str(destination))

    content = destination.read_text(encoding="utf-8-sig")
    assert "Harian 2024-01-02" in content
    assert "Nasi x1 @ 5000" in content


def test_pdf_terbentuk(tmp_path) -> None:
    pytest.importorskip("reportlab")
    summary, transactions = _report_data()
    destination = tmp_path / "report.pdf"

    assert PdfExporter(summary, transactions).export(str(destination))
    assert destination.read_bytes().startswith(b"%PDF")


def test_gagal_mengekspor_ke_direktori_yang_tidak_ada(tmp_path) -> None:
    summary, transactions = _report_data()
    with pytest.raises(RepositoryError, match="CSV"):
        CsvExporter(summary, transactions).export(
            str(tmp_path / "missing" / "report.csv")
        )


def test_exporter_tidak_menimpa_berkas_tanpa_konfirmasi(tmp_path) -> None:
    summary, transactions = _report_data()
    destination = tmp_path / "report.csv"
    destination.write_text("data lama", encoding="utf-8")

    with pytest.raises(RepositoryError, match="tidak ditimpa"):
        CsvExporter(summary, transactions).export(str(destination))

    assert destination.read_text(encoding="utf-8") == "data lama"
