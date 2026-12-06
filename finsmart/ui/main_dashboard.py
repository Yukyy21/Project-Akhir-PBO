"""Layar dashboard akun, net worth, dan peringatan budget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget

from finsmart.domain.enums import BudgetStatus
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.services.budget_engine import BudgetEngine
from finsmart.services.report_manager import FinancialReportManager


class MainDashboard(QWidget):
    """Menampilkan saldo akun dan alert budget yang selalu disertai teks."""

    def __init__(self, accounts: AccountRepository, budgets: BudgetRepository) -> None:
        super().__init__()
        self.accounts = accounts
        self.budgets = budgets
        self.net_worth_label = QLabel()
        self.account_list = QLabel()
        self.alert_list = QLabel()
        self.alert_list.setWordWrap(True)
        self.setObjectName("dashboard")
        self.setStyleSheet("""
            QWidget#dashboard { background: #f3f5f2; color: #1d302a; }
            QWidget#content { background: #f3f5f2; }
            QLabel { background: transparent; color: #1d302a; }
            QLabel#title { font-size: 25px; font-weight: 700; }
            QLabel#subtitle { color: #50635b; font-size: 13px; }
            QFrame#summary { background: #23483a; border-radius: 12px; }
            QFrame#summary QLabel { color: #ffffff; }
            QLabel#summaryCaption { font-size: 13px; }
            QLabel#netWorth { font-size: 30px; font-weight: 700; }
            QFrame#section { background: #ffffff; border: 1px solid #dbe3dd;
                             border-radius: 10px; }
            QLabel#sectionTitle { font-size: 16px; font-weight: 700; }
            QLabel#sectionBody { font-size: 14px; }
        """)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)
        content = QWidget()
        content.setObjectName("content")
        scroll.setWidget(content)
        layout = QVBoxLayout(content)
        layout.setContentsMargins(32, 28, 32, 32)
        layout.setSpacing(16)
        title = QLabel("Dashboard")
        title.setObjectName("title")
        subtitle = QLabel("Ringkasan keuangan dan anggaran Anda")
        subtitle.setObjectName("subtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        summary_card = QFrame()
        summary_card.setObjectName("summary")
        summary_layout = QVBoxLayout(summary_card)
        summary_layout.setContentsMargins(24, 20, 24, 22)
        caption = QLabel("Total kekayaan bersih")
        caption.setObjectName("summaryCaption")
        self.net_worth_label.setObjectName("netWorth")
        self.net_worth_label.setWordWrap(True)
        summary_layout.addWidget(caption)
        summary_layout.addWidget(self.net_worth_label)
        layout.addWidget(summary_card)

        self.account_list.setWordWrap(True)
        self.account_list.setObjectName("sectionBody")
        self.alert_list.setObjectName("sectionBody")
        for heading, body in (
            ("Akun", self.account_list),
            ("Status anggaran", self.alert_list),
        ):
            section = QFrame()
            section.setObjectName("section")
            section_layout = QVBoxLayout(section)
            section_layout.setContentsMargins(24, 20, 24, 20)
            section_layout.setSpacing(12)
            section_title = QLabel(heading)
            section_title.setObjectName("sectionTitle")
            section_layout.addWidget(section_title)
            section_layout.addWidget(body)
            layout.addWidget(section)
        layout.addStretch()
        self.refresh()

    def refresh(self) -> None:
        """Memuat ulang saldo dan status anggaran."""
        accounts = self.accounts.list_all()
        summary = FinancialReportManager(accounts=accounts).get_total_net_worth()
        self.net_worth_label.setText(f"Rp{summary:,.0f}")
        self.account_list.setText(
            "\n".join(account.get_account_details() for account in accounts)
            or "Belum ada akun."
        )
        lines: list[str] = []
        colors: list[str] = []
        engine = BudgetEngine()
        for budget in self.budgets.list_all():
            alert = engine.evaluate(budget)
            lines.append(alert.message)
            colors.append(
                "#b42318"
                if alert.status is BudgetStatus.EXCEEDED
                else "#8a6100" if alert.status is BudgetStatus.WARNING else "#26734d"
            )
        self.alert_list.setText("\n".join(lines) or "Belum ada peringatan budget.")
        severity = (
            "#b42318"
            if any(color == "#b42318" for color in colors)
            else "#8a6100" if any(color == "#8a6100" for color in colors) else "#26734d"
        )
        self.alert_list.setStyleSheet(f"color: {severity};")
        self.alert_list.setAlignment(Qt.AlignmentFlag.AlignLeft)
