"""Layanan penyiapan data keuangan pengguna."""

from uuid import uuid4

from finsmart.domain.account import BankAccount, CashAccount, EWalletAccount
from finsmart.domain.category import Category
from finsmart.domain.budget import Budget
from finsmart.domain.exceptions import ValidationError
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.budget_repository import BudgetRepository


class SetupService:
    """Membuat akun keuangan dan kategori."""

    def __init__(
        self,
        accounts: AccountRepository,
        categories: CategoryRepository,
        budgets: BudgetRepository | None = None,
    ) -> None:
        self.accounts = accounts
        self.categories = categories
        self.budgets = budgets or BudgetRepository(accounts.database, categories)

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

    def set_budget(self, category_id: str, limit: str) -> None:
        """Membuat atau memperbarui batas tanpa mengubah pemakaian."""
        category = self.categories.get_by_id(category_id)
        if category is None:
            raise ValidationError("Pilih kategori yang tersedia.")
        budget = self.budgets.get_by_category(category_id)
        if budget is None:
            self.budgets.add(Budget(uuid4().hex, category, limit))
        else:
            budget.set_monthly_limit(limit)
            self.budgets.update(budget)

    def reset_budget(self, category_id: str) -> None:
        """Mengosongkan pemakaian anggaran kategori."""
        budget = self.budgets.get_by_category(category_id)
        if budget is None:
            raise ValidationError("Kategori ini belum memiliki anggaran.")
        budget.reset_budget()
        self.budgets.update(budget)
