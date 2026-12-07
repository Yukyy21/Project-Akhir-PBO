"""Dialog penambahan akun keuangan dan kategori."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QLineEdit,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from finsmart.domain.exceptions import FinSmartError
from finsmart.services.setup_service import SetupService


class AccountDialog(QDialog):
    """Form akun keuangan untuk pengguna aktif."""

    saved = Signal()

    def __init__(self, service: SetupService) -> None:
        super().__init__()
        self.service = service
        self.setWindowTitle("Tambah akun keuangan")
        self.setMinimumWidth(380)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.kind = QComboBox()
        self.kind.addItems(("Tunai", "Bank", "E-Wallet"))
        self.name = QLineEdit()
        self.balance = QLineEdit("0")
        self.detail_one = QLineEdit()
        self.detail_two = QLineEdit()
        form.addRow("Jenis", self.kind)
        form.addRow("Nama akun", self.name)
        form.addRow("Saldo awal (rupiah)", self.balance)
        form.addRow("Penyedia / lokasi", self.detail_one)
        form.addRow("Nomor rekening / telepon", self.detail_two)
        layout.addLayout(form)
        save = QPushButton("Simpan akun")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        self.kind.currentTextChanged.connect(self.update_fields)
        self.update_fields(self.kind.currentText())

    def update_fields(self, kind: str) -> None:
        """Menyesuaikan petunjuk dengan jenis akun."""
        self.detail_one.setPlaceholderText(
            "Dompet" if kind == "Tunai" else "Nama bank atau penyedia"
        )
        self.detail_two.setEnabled(kind != "Tunai")

    def save(self) -> None:
        """Menyimpan akun dan menampilkan kegagalan validasi."""
        try:
            self.service.add_account(
                self.kind.currentText(),
                self.name.text(),
                self.balance.text(),
                self.detail_one.text(),
                self.detail_two.text(),
            )
        except (FinSmartError, ValueError) as exc:
            QMessageBox.warning(self, "Akun tidak tersimpan", str(exc))
            return
        self.saved.emit()
        self.accept()


class CategoryDialog(QDialog):
    """Form untuk menambahkan kategori transaksi."""

    saved = Signal()

    def __init__(self, service: SetupService) -> None:
        super().__init__()
        self.service = service
        self.setWindowTitle("Tambah kategori")
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit()
        form.addRow("Nama kategori", self.name)
        layout.addLayout(form)
        save = QPushButton("Simpan kategori")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.save)
        layout.addWidget(save)

    def save(self) -> None:
        """Menyimpan kategori dan menampilkan kegagalan validasi."""
        try:
            self.service.add_category(self.name.text())
        except (FinSmartError, ValueError) as exc:
            QMessageBox.warning(self, "Kategori tidak tersimpan", str(exc))
            return
        self.saved.emit()
        self.accept()


class BudgetDialog(QDialog):
    """Mengatur batas dan pemakaian anggaran kategori."""

    saved = Signal()

    def __init__(self, service: SetupService) -> None:
        super().__init__()
        self.service = service
        self.setWindowTitle("Atur anggaran")
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        info = QLabel(
            "Pilih kategori dan isi batas bulanan. Pemakaian direset manual pada awal periode baru."
        )
        info.setWordWrap(True)
        layout.addWidget(info)
        form = QFormLayout()
        self.category = QComboBox()
        for category in service.categories.list_all():
            self.category.addItem(category.name, category.category_id)
        self.limit = QLineEdit()
        self.limit.setPlaceholderText("Contoh: 500000")
        form.addRow("Kategori", self.category)
        form.addRow("Batas (rupiah)", self.limit)
        layout.addLayout(form)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        save = QPushButton("Simpan batas")
        save.setObjectName("primaryButton")
        save.clicked.connect(self.save)
        layout.addWidget(save)
        reset = QPushButton("Reset pemakaian")
        reset.clicked.connect(self.reset)
        layout.addWidget(reset)
        self.category.currentIndexChanged.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        """Memuat batas dan pemakaian untuk kategori terpilih."""
        category_id = self.category.currentData()
        if category_id is None:
            self.limit.clear()
            self.status.setText(
                "Belum ada kategori. Tambahkan kategori melalui menu Kelola."
            )
            return
        try:
            budget = self.service.budgets.get_by_category(category_id)
        except FinSmartError as exc:
            QMessageBox.warning(self, "Anggaran tidak tersedia", str(exc))
            return
        self.limit.setText(str(budget.monthly_limit) if budget else "")
        self.status.setText(
            f"Pemakaian saat ini: Rp{budget.current_expense:,.2f}"
            if budget
            else "Belum ada anggaran untuk kategori ini."
        )

    def save(self) -> None:
        """Menyimpan batas kategori."""
        try:
            self.service.set_budget(self.category.currentData(), self.limit.text())
        except (FinSmartError, ValueError) as exc:
            QMessageBox.warning(self, "Anggaran tidak tersimpan", str(exc))
            return
        self.saved.emit()
        self.refresh()
        QMessageBox.information(
            self, "Anggaran tersimpan", "Batas anggaran berhasil disimpan."
        )

    def reset(self) -> None:
        """Mereset pemakaian setelah pengguna mengonfirmasi."""
        if (
            QMessageBox.question(
                self, "Reset pemakaian", "Reset pemakaian kategori ini menjadi nol?"
            )
            != QMessageBox.StandardButton.Yes
        ):
            return
        try:
            self.service.reset_budget(self.category.currentData())
        except (FinSmartError, ValueError) as exc:
            QMessageBox.warning(self, "Reset gagal", str(exc))
            return
        self.saved.emit()
        self.refresh()
