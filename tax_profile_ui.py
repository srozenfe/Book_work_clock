"""Annual Israeli 2026 tax-profile settings and changeable expenses."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QLabel, QVBoxLayout,
)
from israel_tax import (
    TAX_YEAR, validate_profile, calculate_incremental_book,
    SOURCE_NI, SOURCE_NI_DEDUCTION, SOURCE_TAX,
)


class TaxProfileDialog(QDialog):
    """One global 2026 estimation profile, with editable annual expenses."""

    def __init__(self, profile, parent=None):
        super().__init__(parent)
        self.setWindowTitle("2026 tax profile — annual turnover and expenses")
        self.setMinimumWidth(670)
        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint
        )
        layout = QVBoxLayout(self)
        intro = QLabel(
            "The 2026 income-tax and National Insurance rates are built in. "
            "The tax profile applies to all ILS books. Annual deductible "
            "expenses start at ₪0 and can be changed later."
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)
        form = QFormLayout()
        self.turnover = self.spin(profile["annual_turnover"])
        self.expenses = self.spin(profile["annual_expenses"])
        self.points = self.spin(profile["credit_points"], 0, 100, decimals=2)
        self.vat_rate = self.spin(profile["vat_rate"], 0, 100, decimals=2)
        self.incl_vat = QCheckBox(
            "The annual turnover figure already includes VAT"
        )
        self.incl_vat.setChecked(bool(profile["turnover_includes_vat"]))
        self.includes_books = QCheckBox(
            "Annual turnover already includes Book Work Clock book payments"
        )
        self.includes_books.setChecked(bool(profile["turnover_includes_books"]))
        form.addRow("Tax year:", QLabel(str(TAX_YEAR)))
        form.addRow("Annual business turnover (₪):", self.turnover)
        form.addRow("Annual deductible expenses (₪):", self.expenses)
        form.addRow("", self.incl_vat)
        form.addRow("", self.includes_books)
        form.addRow("VAT rate (%):", self.vat_rate)
        form.addRow("Income-tax credit points:", self.points)
        layout.addLayout(form)
        details = QLabel(
            "Profile assumed: Israeli resident woman, age 48, three children "
            "aged 16, 14 and 9; self-employed only. Initial credit points "
            "8.75, which you can correct according to tax eligibility. "
            "Expenses are ANNUAL business expenses, before recoverable VAT. "
            "Do not also enter the same costs as per-book expenses. "
            "If the ₪200,000 turnover already includes book invoices, "
            "leave the 'already includes' option checked to avoid double counting."
        )
        details.setWordWrap(True)
        layout.addWidget(details)
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.preview.setStyleSheet(
            "background: #edf2fa; color: #1d2d45; padding: 12px;"
        )
        layout.addWidget(self.preview)
        warning = QLabel(
            "ESTIMATE ONLY. The model excludes salaried/other income, pensions, "
            "pension/education-fund tax deductions, supplementary credits, "
            "VAT on expenses, special National Insurance statuses and "
            "year-end reconciliation. Confirm figures with an accountant."
        )
        warning.setWordWrap(True)
        warning.setStyleSheet("color: #805000; font-size: 11px;")
        layout.addWidget(warning)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        for widget in (self.turnover, self.expenses, self.points, self.vat_rate):
            widget.valueChanged.connect(self.update_preview)
        for widget in (self.incl_vat, self.includes_books):
            widget.toggled.connect(self.update_preview)
        self.update_preview()

    @staticmethod
    def spin(value, minimum=0, maximum=999999999, decimals=2):
        widget = QDoubleSpinBox()
        widget.setDecimals(decimals)
        widget.setRange(minimum, maximum)
        widget.setValue(float(value))
        return widget

    def values(self):
        return {
            "tax_year": TAX_YEAR,
            "annual_turnover": self.turnover.value(),
            "annual_expenses": self.expenses.value(),
            "turnover_includes_vat": self.incl_vat.isChecked(),
            "turnover_includes_books": self.includes_books.isChecked(),
            "credit_points": self.points.value(),
            "vat_rate": self.vat_rate.value(),
        }

    def update_preview(self, *_):
        try:
            profile = self.values()
            sample = calculate_incremental_book(
                {
                    "currency": "ILS", "payment": 5900,
                    "vat_rate": 18, "vat_included": True,
                    "deductible_expenses": 0, "other_deductions": 0,
                },
                profile, hours=10,
            )
        except (ValueError, ArithmeticError) as exc:
            self.preview.setText(str(exc))
            return
        self.preview.setText(
            "Illustration: ₪5,900 invoice including 18% VAT; 10 tracked hours.\n"
            f"VAT: ₪{sample['vat_collected']:,.2f}    "
            f"Revenue before VAT: ₪{sample['revenue_excl_vat']:,.2f}\n"
            f"Additional income tax: ₪{sample['income_tax']:,.2f}    "
            f"National Insurance: ₪{sample['national_insurance']:,.2f}    "
            f"Health: ₪{sample['health_insurance']:,.2f}\n"
            f"Estimated net from book: ₪{sample['net']:,.2f}    "
            f"Net/hour: ₪{sample['net_per_hour']:,.2f}"
        )

    def save(self):
        try:
            validate_profile(self.values())
        except ValueError as exc:
            from PySide6.QtWidgets import QMessageBox
            QMessageBox.warning(self, "Invalid tax profile", str(exc))
            return
        self.accept()
