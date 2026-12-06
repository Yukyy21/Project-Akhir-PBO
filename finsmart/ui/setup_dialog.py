"""Dialog penambahan akun keuangan dan kategori."""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFormLayout,
    QLineEdit,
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
