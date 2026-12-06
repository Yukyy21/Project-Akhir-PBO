"""Pengelolaan pengguna lokal untuk admin."""

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QAbstractItemView,
)

from finsmart.domain.exceptions import FinSmartError
from finsmart.services.authentication_service import AuthenticationService


class UserManagementDialog(QDialog):
    """Menampilkan pengguna dan aksi pengelolaan admin."""

    def __init__(self, service: AuthenticationService, actor: str) -> None:
        super().__init__()
        self.service = service
        self.actor = actor
        self.setWindowTitle("Kelola pengguna")
        self.resize(480, 360)
        layout = QVBoxLayout(self)
        self.filter = QComboBox()
        self.filter.addItems(("Pengguna aktif", "Pengguna arsip"))
        self.filter.currentIndexChanged.connect(self.refresh)
        layout.addWidget(self.filter)
        self.table = QTableWidget(0, 2)
        self.table.setAlternatingRowColors(True)
        self.table.setHorizontalHeaderLabels(("Username", "Role"))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table)
        actions = QHBoxLayout()
        self.role = QComboBox()
        self.role.addItems(("user", "admin"))
        self.change = QPushButton("Ubah role")
        self.change.clicked.connect(self.change_role)
        self.remove = QPushButton("Hapus pengguna")
        self.remove.clicked.connect(self.archive_user)
        self.restore = QPushButton("Pulihkan pengguna")
        self.restore.setObjectName("primaryButton")
        self.restore.clicked.connect(self.restore_user)
        actions.addWidget(self.role)
        actions.addWidget(self.change)
        actions.addWidget(self.remove)
        actions.addWidget(self.restore)
        layout.addLayout(actions)
        self.refresh()

    def refresh(self) -> None:
        """Memuat daftar pengguna aktif."""
        try:
            active = self.filter.currentIndex() == 0
            users = self.service.list_users(self.actor, active)
        except FinSmartError as exc:
            QMessageBox.warning(self, "Gagal memuat pengguna", str(exc))
            return
        self.table.setRowCount(len(users))
        self.change.setEnabled(active)
        self.role.setEnabled(active)
        self.remove.setEnabled(active)
        self.restore.setText("Lihat pengguna arsip" if active else "Pulihkan pengguna")
        for row, (username, role) in enumerate(users):
            self.table.setItem(row, 0, QTableWidgetItem(username))
            self.table.setItem(row, 1, QTableWidgetItem(role))

    def selected_user(self) -> str | None:
        """Mengambil username dari baris yang dipilih."""
        row = self.table.currentRow()
        if row < 0:
            QMessageBox.warning(
                self, "Pilih pengguna", "Pilih pengguna terlebih dahulu."
            )
            return None
        return self.table.item(row, 0).text()

    def change_role(self) -> None:
        """Mengubah role pengguna terpilih."""
        username = self.selected_user()
        if username is None:
            return
        try:
            self.service.change_role(self.actor, username, self.role.currentText())
        except FinSmartError as exc:
            QMessageBox.warning(self, "Gagal mengubah role", str(exc))
            return
        self.refresh()

    def restore_user(self) -> None:
        """Memulihkan akun arsip dengan data keuangan semula."""
        if self.filter.currentIndex() == 0:
            self.filter.setCurrentIndex(1)
            return
        username = self.selected_user()
        if username is None:
            return
        try:
            self.service.restore_user(self.actor, username)
        except FinSmartError as exc:
            QMessageBox.warning(self, "Gagal memulihkan pengguna", str(exc))
            return
        self.refresh()
        QMessageBox.information(
            self, "Pengguna dipulihkan", f"{username} dapat kembali masuk sebagai user."
        )

    def archive_user(self) -> None:
        """Menonaktifkan pengguna setelah konfirmasi."""
        username = self.selected_user()
        if username is None:
            return
        answer = QMessageBox.question(
            self,
            "Hapus pengguna",
            f"Hapus akses {username}? Data keuangan akan tetap disimpan sebagai arsip.",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.archive_user(self.actor, username)
        except FinSmartError as exc:
            QMessageBox.warning(self, "Gagal menghapus pengguna", str(exc))
            return
        self.refresh()
