"""Form pencatatan pengeluaran berbutir."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from uuid import uuid4

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import FinSmartError
from finsmart.domain.transaction import ExpenseTransaction
from finsmart.domain.transaction_item import TransactionItem
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.services.transaction_recording_service import TransactionRecordingService


class TransactionForm(QWidget):
    """Form itemized sederhana dengan penanganan error untuk pengguna."""

    transaction_saved = Signal()

    def __init__(
        self,
        accounts: AccountRepository,
        categories: CategoryRepository,
        budgets: BudgetRepository,
        recorder: TransactionRecordingService,
    ) -> None:
        super().__init__()
        self.accounts = accounts
        self.categories = categories
        self.budgets = budgets
        self.recorder = recorder
        self.account_box = QComboBox()
        self.category_box = QComboBox()
        self.merchant_input = QLineEdit()
        self.note_input = QLineEdit()
        self.items_table = QTableWidget(0, 4)
        self.items_table.setHorizontalHeaderLabels(
            ("Nama item", "Kuantitas", "Harga satuan", "Tipe")
        )
        self.items_table.setAlternatingRowColors(True)
        self.items_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.total_label = QLabel("Total: Rp0")
        self.total_label.setObjectName("totalLabel")
        form = QFormLayout()
        form.setSpacing(10)
        form.addRow("Akun", self.account_box)
        form.addRow("Kategori", self.category_box)
        form.addRow("Pedagang", self.merchant_input)
        form.addRow("Catatan", self.note_input)
        buttons = QHBoxLayout()
        add_button = QPushButton("Tambah item")
        add_button.clicked.connect(self.add_item_row)
        save_button = QPushButton("Simpan pengeluaran")
        save_button.setObjectName("primaryButton")
        save_button.clicked.connect(self.save_transaction)
        buttons.addWidget(add_button)
        buttons.addWidget(save_button)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 28)
        layout.setSpacing(14)
        title = QLabel("Pengeluaran")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Catat pembelian berdasarkan item dan akun yang digunakan.")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addLayout(form)
        layout.addWidget(QLabel("Rincian item"))
        layout.addWidget(self.items_table)
        layout.addWidget(self.total_label)
        layout.addLayout(buttons)
        self.items_table.itemChanged.connect(self._update_total)
        self.refresh_choices()
        self.add_item_row()

    def refresh_choices(self) -> None:
        """Memuat akun, kategori, dan budget yang tersedia."""
        self.account_box.clear()
        for account in self.accounts.list_all():
            self.account_box.addItem(account.account_name, account.account_id)
        self.category_box.clear()
        self.category_box.addItem("Tanpa kategori", None)
        for category in self.categories.list_all():
            self.category_box.addItem(category.name, category.category_id)

    def add_item_row(self) -> None:
        """Menambahkan baris item kosong yang dapat diisi."""
        row = self.items_table.rowCount()
        self.items_table.insertRow(row)
        for column, value in enumerate(("", "1", "0", ItemType.OTHER.value)):
            self.items_table.setItem(row, column, QTableWidgetItem(value))

    def _update_total(self, _item: QTableWidgetItem) -> None:
        total = Decimal("0")
        for row in range(self.items_table.rowCount()):
            try:
                qty = int(self.items_table.item(row, 1).text())
                price = Decimal(self.items_table.item(row, 2).text())
                total += qty * price
            except (InvalidOperation, ValueError, AttributeError):
                continue
        self.total_label.setText(f"Total: Rp{total:,.2f}")

    def save_transaction(self) -> None:
        """Validasi input melalui domain lalu simpan secara atomik."""
        try:
            account = self.accounts.get_by_id(self.account_box.currentData())
            if account is None:
                raise FinSmartError("Tambahkan akun sebelum mencatat pengeluaran.")
            category_id = self.category_box.currentData()
            category = (
                self.categories.get_by_id(category_id)
                if category_id is not None
                else None
            )
            items = []
            for row in range(self.items_table.rowCount()):
                name = self.items_table.item(row, 0).text().strip()
                if not name:
                    continue
                items.append(
                    TransactionItem(
                        f"item-{uuid4().hex}",
                        name,
                        ItemType(self.items_table.item(row, 3).text().strip().upper()),
                        int(self.items_table.item(row, 1).text()),
                        self.items_table.item(row, 2).text(),
                    )
                )
            transaction = ExpenseTransaction(
                f"txn-{uuid4().hex}",
                account=account,
                category=category,
                merchant_name=self.merchant_input.text(),
                note=self.note_input.text(),
                items=items,
            )
            budget = (
                self.budgets.get_by_category(category.category_id)
                if category is not None
                else None
            )
            alert = self.recorder.record_expense(transaction, budget)
            QMessageBox.information(
                self,
                "Pengeluaran tersimpan",
                alert.message if alert else "Pengeluaran berhasil dicatat.",
            )
            self.transaction_saved.emit()
            self.items_table.setRowCount(0)
            self.add_item_row()
        except (FinSmartError, ValueError, TypeError) as exc:
            QMessageBox.warning(self, "Tidak dapat menyimpan", str(exc))
