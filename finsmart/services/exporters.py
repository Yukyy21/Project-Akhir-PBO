"""Ekspor ringkasan dan rincian transaksi ke CSV atau PDF."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from finsmart.domain.exceptions import RepositoryError
from finsmart.domain.protocols import Exportable
from finsmart.domain.transaction import ExpenseTransaction, Transaction
from finsmart.services.periodic_summary import PeriodicSummary


class _ReportExporter(Exportable):
    """Data bersama untuk ekspor laporan."""

    def __init__(
        self, summary: PeriodicSummary, transactions: Iterable[Transaction]
    ) -> None:
        self.summary = summary
        self.transactions = tuple(transactions)

    def _rows(self) -> list[tuple[str, str, str, str, str]]:
        rows = []
        for transaction in self.transactions:
            detail = ""
            if isinstance(transaction, ExpenseTransaction):
                detail = "; ".join(
                    f"{item.item_name} x{item.quantity} @ {item.unit_price}"
                    for item in transaction.items
                )
            rows.append(
                (
                    transaction.timestamp.isoformat(),
                    transaction.get_transaction_type(),
                    str(transaction.amount),
                    transaction.category.name if transaction.category else "",
                    detail or transaction.note,
                )
            )
        return rows

    def export(self, destination: str) -> bool:
        raise NotImplementedError


class CsvExporter(_ReportExporter):
    """Mengekspor laporan ke CSV UTF-8 dengan BOM untuk aplikasi spreadsheet."""

    def export(self, destination: str) -> bool:
        try:
            path = Path(destination)
            if path.exists():
                raise RepositoryError(f"Berkas {path} sudah ada dan tidak ditimpa.")
            with path.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(("Laporan", self.summary.label))
                writer.writerow(("Pemasukan", str(self.summary.total_income)))
                writer.writerow(("Pengeluaran", str(self.summary.total_expense)))
                writer.writerow(("Arus kas bersih", str(self.summary.net_cash_flow)))
                writer.writerow(())
                writer.writerow(
                    ("Waktu", "Jenis", "Nominal", "Kategori", "Catatan / rincian item")
                )
                writer.writerows(self._rows())
            return True
        except OSError as exc:
            raise RepositoryError(f"Gagal mengekspor CSV: {exc}") from exc


class PdfExporter(_ReportExporter):
    """Mengekspor ringkasan dan daftar transaksi menjadi PDF."""

    def export(self, destination: str) -> bool:
        try:
            path = Path(destination)
            if path.exists():
                raise RepositoryError(f"Berkas {path} sudah ada dan tidak ditimpa.")
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.styles import getSampleStyleSheet
            from reportlab.platypus import (
                SimpleDocTemplate,
                Spacer,
                Table,
                TableStyle,
                Paragraph,
            )

            styles = getSampleStyleSheet()
            document = SimpleDocTemplate(str(path), pagesize=A4)
            content = [
                Paragraph(f"Laporan {self.summary.label}", styles["Title"]),
                Paragraph(
                    f"Pemasukan: {self.summary.total_income} | "
                    f"Pengeluaran: {self.summary.total_expense} | "
                    f"Arus kas bersih: {self.summary.net_cash_flow}",
                    styles["Normal"],
                ),
                Spacer(1, 16),
            ]
            table = Table(
                [("Waktu", "Jenis", "Nominal", "Kategori", "Rincian")] + self._rows(),
                repeatRows=1,
                colWidths=(100, 55, 60, 65, 220),
            )
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#244a73")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ]
                )
            )
            content.append(table)
            document.build(content)
            return True
        except ImportError as exc:
            raise RepositoryError(
                "ReportLab belum terpasang; instal dependensi aplikasi untuk ekspor PDF."
            ) from exc
        except OSError as exc:
            raise RepositoryError(f"Gagal mengekspor PDF: {exc}") from exc
