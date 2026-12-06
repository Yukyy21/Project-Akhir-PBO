"""Dialog masuk dan pendaftaran pengguna lokal."""

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
)

from finsmart.domain.exceptions import RepositoryError, ValidationError
from finsmart.services.authentication_service import AuthenticationService


class LoginDialog(QDialog):
    def __init__(self, store: AuthenticationService) -> None:
        super().__init__()
        self.store = store
        self.database_path: str | None = None
        self.setWindowTitle("Masuk ke FinSmart")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 28, 28, 28)
        title = QLabel("FinSmart")
        title.setObjectName("pageTitle")
        layout.addWidget(title)
        layout.addWidget(QLabel("Masuk atau buat akun untuk mengelola keuangan Anda."))
        form = QFormLayout()
        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Minimal 8 karakter saat mendaftar")
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.password.returnPressed.connect(self.login)
        form.addRow("Username", self.username)
        form.addRow("Kata sandi", self.password)
        layout.addLayout(form)
        buttons = QHBoxLayout()
        register = QPushButton("Daftar")
        register.clicked.connect(self.register)
        login = QPushButton("Masuk")
        login.setObjectName("primaryButton")
        login.setDefault(True)
        login.clicked.connect(self.login)
        buttons.addWidget(register)
        buttons.addWidget(login)
        layout.addLayout(buttons)

    def register(self) -> None:
        try:
            self.store.register(self.username.text(), self.password.text())
        except (ValidationError, RepositoryError) as exc:
            QMessageBox.warning(self, "Pendaftaran gagal", str(exc))
            return
        QMessageBox.information(
            self, "Pendaftaran berhasil", "Akun dibuat. Silakan masuk."
        )
        self.password.clear()
        self.password.setFocus()

    def login(self) -> None:
        try:
            self.database_path = self.store.authenticate(
                self.username.text(), self.password.text()
            )
        except RepositoryError as exc:
            QMessageBox.warning(self, "Login gagal", str(exc))
            return
        if self.database_path is None:
            QMessageBox.warning(self, "Login gagal", "Username atau kata sandi salah.")
            self.password.clear()
            return
        self.accept()
