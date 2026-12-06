"""Smoke test layar dan alur pencatatan melalui form desktop."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QMessageBox, QTabWidget

from finsmart.app import create_application
from finsmart.domain.account import CashAccount
from finsmart.domain.category import Category
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.category_repository import CategoryRepository


def test_aplikasi_memiliki_tiga_layar_dan_form_mencatat_uc03(
    tmp_path, monkeypatch
) -> None:
    app = QApplication.instance() or QApplication([])
    runtime = create_application([], str(tmp_path / "ui.sqlite"))
    accounts = AccountRepository(runtime.database)
    categories = CategoryRepository(runtime.database)
    accounts.add(CashAccount("cash", "Dompet", initial_balance=20_000))
    categories.add(Category("food", "Makanan"))
    tabs = runtime.window.centralWidget()
    assert isinstance(tabs, QTabWidget)
    assert tabs.count() == 3

    messages = []
    monkeypatch.setattr(
        QMessageBox, "information", lambda *_args: messages.append("saved")
    )
    monkeypatch.setattr(QMessageBox, "warning", lambda *_args: messages.append("error"))
    form = tabs.widget(1)
    form.refresh_choices()
    form.merchant_input.setText("Warung")
    form.items_table.item(0, 0).setText("Nasi")
    form.items_table.item(0, 1).setText("1")
    form.items_table.item(0, 2).setText("5000")
    form.save_transaction()

    assert messages == ["saved"]
    assert accounts.get_by_id("cash").balance == 15_000
    assert (
        len(
            runtime.database.connection.execute("SELECT * FROM transactions").fetchall()
        )
        == 1
    )
    runtime.database.close()
    app.processEvents()
