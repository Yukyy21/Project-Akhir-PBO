"""Layar laporan multi-periode dengan grafik tren."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFormLayout,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from finsmart.domain.exceptions import FinSmartError
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.transaction_repository import TransactionRepository
from finsmart.services.period_strategy import (
    DailyPeriod,
    MonthlyPeriod,
    TotalPeriod,
    YearlyPeriod,
)
from finsmart.services.report_manager import FinancialReportManager
from finsmart.services.exporters import CsvExporter, PdfExporter


class ReportView(QWidget):
    """Menyajikan ringkasan teks dan grafik untuk periode terpilih."""

    def __init__(
        self, accounts: AccountRepository, transactions: TransactionRepository
    ) -> None:
        super().__init__()
        self.accounts = accounts
        self.transactions = transactions
        self.period_box = QComboBox()
        self.period_box.addItems(("Harian", "Bulanan", "Tahunan", "Total"))
        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(date.today())
        self.year_input = QSpinBox()
        self.year_input.setRange(1, 9998)
        self.year_input.setValue(date.today().year)
        self.summary_label = QLabel()
        self.summary_label.setWordWrap(True)
        self.figure = Figure(figsize=(7, 3))
        self.canvas = FigureCanvasQTAgg(self.figure)
        show_button = QPushButton("Tampilkan laporan")
        show_button.setObjectName("primaryButton")
        show_button.clicked.connect(self.refresh)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 28)
        layout.setSpacing(14)
        title = QLabel("Laporan keuangan")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Pilih periode untuk melihat ringkasan dan tren pengeluaran.")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        filters = QFormLayout()
        filters.setSpacing(10)
        filters.addRow("Periode", self.period_box)
        filters.addRow("Tanggal / bulan", self.date_input)
        filters.addRow("Tahun", self.year_input)
        layout.addLayout(filters)
        layout.addWidget(show_button)
        export_buttons = QHBoxLayout()
        csv_button = QPushButton("Ekspor CSV")
        csv_button.clicked.connect(lambda: self.export_report("csv"))
        pdf_button = QPushButton("Ekspor PDF")
        pdf_button.clicked.connect(lambda: self.export_report("pdf"))
        export_buttons.addWidget(csv_button)
        export_buttons.addWidget(pdf_button)
        layout.addLayout(export_buttons)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.canvas)
        self.refresh()

    def refresh(self) -> None:
        """Menghitung ringkasan periode dan menggambar tren yang tersedia."""
        try:
            manager = FinancialReportManager(
                accounts=self.accounts.list_all(),
                transactions=self.transactions.list_all(),
            )
            summary = manager.get_summary(self._selected_period())
            self.summary_label.setText(manager.format_summary(summary))
            self.figure.clear()
            axis = self.figure.add_subplot(111)
            if summary.by_day:
                days = sorted(summary.by_day)
                axis.plot(
                    [day.isoformat() for day in days],
                    [float(summary.by_day[day]) for day in days],
                    marker="o",
                    label="Pengeluaran harian",
                )
            elif summary.by_month:
                axis.bar(
                    [str(month) for month in sorted(summary.by_month)],
                    [
                        float(summary.by_month[month])
                        for month in sorted(summary.by_month)
                    ],
                    label="Pengeluaran",
                )
            axis.set_title("Tren pengeluaran")
            axis.set_ylabel("Rupiah")
            if not summary.by_day and not summary.by_month:
                axis.text(
                    0.5,
                    0.5,
                    "Belum ada data tren untuk periode ini.",
                    ha="center",
                    va="center",
                    transform=axis.transAxes,
                )
            axis.legend() if summary.by_day or summary.by_month else None
            self.canvas.draw()
        except FinSmartError as exc:
            QMessageBox.warning(self, "Laporan tidak tersedia", str(exc))

    def _selected_period(
        self,
    ) -> DailyPeriod | MonthlyPeriod | YearlyPeriod | TotalPeriod:
        selected = self.period_box.currentText()
        selected_date = self.date_input.date().toPython()
        if selected == "Harian":
            return DailyPeriod(selected_date)
        if selected == "Bulanan":
            return MonthlyPeriod(selected_date.year, selected_date.month)
        if selected == "Tahunan":
            return YearlyPeriod(self.year_input.value())
        return TotalPeriod()

    def export_report(self, format_name: str) -> None:
        """Mengekspor transaksi dan ringkasan periode yang dipilih."""
        label = "CSV (*.csv)" if format_name == "csv" else "PDF (*.pdf)"
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan laporan",
            f"laporan.{format_name}",
            label,
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if not filename:
            return
        path = Path(filename)
        if path.suffix.lower() != f".{format_name}":
            path = path.with_name(path.name + f".{format_name}")
        if path.exists():
            QMessageBox.warning(
                self,
                "Berkas sudah ada",
                "Pilih nama berkas lain agar laporan yang ada tidak tertimpa.",
            )
            return
        try:
            transactions = self.transactions.list_all()
            period = self._selected_period()
            manager = FinancialReportManager(
                accounts=self.accounts.list_all(), transactions=transactions
            )
            summary = manager.get_summary(period)
            selected_transactions = [
                item for item in transactions if period.contains(item.timestamp)
            ]
            exporter = (
                CsvExporter(summary, selected_transactions)
                if format_name == "csv"
                else PdfExporter(summary, selected_transactions)
            )
            exporter.export(str(path))
        except (FinSmartError, OSError, ValueError) as exc:
            QMessageBox.warning(self, "Ekspor gagal", str(exc))
            return
        QMessageBox.information(self, "Ekspor berhasil", f"Laporan disimpan di {path}.")
