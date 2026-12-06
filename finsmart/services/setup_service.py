"""Layanan penyiapan data keuangan pengguna."""

from uuid import uuid4

from finsmart.domain.account import BankAccount, CashAccount, EWalletAccount
from finsmart.domain.category import Category
from finsmart.domain.exceptions import ValidationError
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.category_repository import CategoryRepository


class SetupService:
    """Membuat akun keuangan dan kategori."""

    def __init__(
        self, accounts: AccountRepository, categories: CategoryRepository
    ) -> None:
        self.accounts = accounts
        self.categories = categories

    def add_account(
        self, kind: str, name: str, balance: str, detail_one: str, detail_two: str
    ) -> None:
        """Memvalidasi dan menyimpan akun keuangan."""
        account_id = uuid4().hex
        if kind == "Tunai":
            account = CashAccount(account_id, name, detail_one, balance)
        elif kind == "Bank":
            account = BankAccount(account_id, name, detail_one, detail_two, balance)
        elif kind == "E-Wallet":
            account = EWalletAccount(account_id, name, detail_one, detail_two, balance)
        else:
            raise ValidationError("Jenis akun tidak dikenal.")
        self.accounts.add(account)

    def add_category(self, name: str) -> None:
        """Menyimpan kategori baru."""
        self.categories.add(Category(uuid4().hex, name))
