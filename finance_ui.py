"""PySide6 income/expense dialogs. Book values remain in the local database."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QHBoxLayout, QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QHeaderView,
)
from finances import estimate_book_finances, total_finances, CURRENCIES


def display_money(amount, currency="ILS"):
    symbol = CURRENCIES.get(currency, currency + " ")
    return f"{symbol}{amount:,.2f}"


class FinanceDialog(QDialog):
    """Enter invoiced payment and user-provided effective tax assumptions."""

    def __init__(self, config, hours, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Book payment, VAT and estimated net earnings")
        self.resize(660, 680)
        self.hours = hours
        self.previous_rates_unconfigured = (
            config["vat_included"] is None
            or config["income_tax_percent"] is None
            or config["national_insurance_percent"] is None
        )
        self.currency = QComboBox()
        self.currency.addItems(("ILS", "USD", "EUR", "GBP"))
        self.currency.setCurrentText(config["currency"])

        self.amount = self.spin(config["payment"], 0, 999999999)
        self.vat_mode = QComboBox()
        self.vat_mode.addItem("Amount includes VAT (e.g. ₪5,900)", True)
        self.vat_mode.addItem("Amount excludes VAT (e.g. ₪5,000)", False)
        if config["vat_included"] is False:
            self.vat_mode.setCurrentIndex(1)

        self.vat = self.spin(config["vat_rate"], 0, 100, percent=True)
        self.income_tax = self.spin(
            config["income_tax_percent"] or 0, 0, 100, percent=True
        )
        self.insurance = self.spin(
            config["national_insurance_percent"] or 0, 0, 100, percent=True
        )
        self.expenses = self.spin(
            config["deductible_expenses"], 0, 999999999
        )
        self.other = self.spin(
            config["other_deductions"], 0, 999999999
        )

        root = QVBoxLayout(self)
        instructions = QLabel(
            "Enter the book's total agreed/received payment. "
            "If the amount already includes VAT, select the first option. "
            "Enter your own estimated tax and insurance percentages."
        )
        instructions.setWordWrap(True)
        root.addWidget(instructions)
        if self.previous_rates_unconfigured:
            migration_notice = QLabel(
                "Your earlier payment was saved without VAT/tax details. "
                "This screen has NOT assumed how that old amount was taxed. "
                "Please verify the VAT basis and enter estimated tax rates."
            )
            migration_notice.setWordWrap(True)
            migration_notice.setStyleSheet(
                "color: #805000; font-weight: bold; padding: 8px;"
            )
            root.addWidget(migration_notice)
        form = QFormLayout()
        form.addRow("Book payment amount:", self.amount)
        form.addRow("Currency:", self.currency)
        form.addRow("VAT input:", self.vat_mode)
        form.addRow("VAT rate (מע״מ):", self.vat)
        form.addRow("Estimated income tax rate (%):", self.income_tax)
        form.addRow("Estimated National Insurance + health (%):", self.insurance)
        form.addRow("Deductible work expenses (before VAT):", self.expenses)
        form.addRow("Other cash deductions:", self.other)
        root.addLayout(form)

        self.preview = QLabel("")
        self.preview.setWordWrap(True)
        self.preview.setTextFormat(Qt.TextFormat.PlainText)
        self.preview.setStyleSheet(
            "background: #edf2fa; padding: 12px; border-radius: 8px;"
            " font-size: 13px;"
        )
        root.addWidget(self.preview)

        note = QLabel(
            "Estimate only, not a tax assessment. Income tax and National "
            "Insurance depend on your annual earnings and circumstances. "
            "Expenses reduce the simplified tax base; other deductions are "
            "subtracted after taxes. Input-VAT credits and annual tax credits "
            "are not calculated. Use 0% only when appropriate to your situation."
        )
        note.setWordWrap(True)
        note.setStyleSheet("color: #56647a; font-size: 11px;")
        root.addWidget(note)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        root.addWidget(buttons)

        for control in (
            self.amount, self.vat, self.income_tax, self.insurance,
            self.expenses, self.other,
        ):
            control.valueChanged.connect(self.update_preview)
        self.vat_mode.currentIndexChanged.connect(self.update_preview)
        self.currency.currentIndexChanged.connect(self.update_preview)
        self.update_preview()

    @staticmethod
    def spin(value, minimum, maximum, percent=False):
        field = QDoubleSpinBox()
        field.setDecimals(2)
        field.setRange(minimum, maximum)
        field.setValue(float(value or 0))
        field.setSingleStep(1)
        if percent:
            field.setSuffix(" %")
        return field

    def values(self):
        return {
            "payment": self.amount.value(),
            "currency": self.currency.currentText(),
            "vat_included": self.vat_mode.currentData(),
            "vat_rate": self.vat.value(),
            "income_tax_percent": self.income_tax.value(),
            "national_insurance_percent": self.insurance.value(),
            "deductible_expenses": self.expenses.value(),
            "other_deductions": self.other.value(),
        }

    def update_preview(self, *_):
        values = self.values()
        amounts = estimate_book_finances(
            values["payment"], includes_vat=values["vat_included"],
            vat_percent=values["vat_rate"],
            income_tax_percent=values["income_tax_percent"],
            national_insurance_percent=values["national_insurance_percent"],
            deductible_expenses=values["deductible_expenses"],
            other_deductions=values["other_deductions"],
            hours=self.hours,
        )
        currency = values["currency"]
        rows = (
            ("Total invoice incl. VAT", "received_incl_vat"),
            ("VAT component", "vat_collected"),
            ("Revenue excl. VAT", "revenue_excl_vat"),
            ("Deductible expenses", "deductible_expenses"),
            ("Estimated income tax", "income_tax"),
            ("Estimated National Insurance + health", "national_insurance"),
            ("Other deductions", "other_deductions"),
            ("ESTIMATED NET", "net"),
        )
        text = "\n".join(
            f"{label}: {display_money(amounts[key], currency)}"
            for label, key in rows
        )
        hourly = (
            display_money(amounts["net_per_hour"], currency) + "/hour"
            if amounts["net_per_hour"] is not None else
            "N/A (no tracked work yet)"
        )
        self.preview.setText(
            f"{text}\nTracked: {self.hours:.2f} hours\n"
            f"ESTIMATED NET / HOUR: {hourly}"
        )


class FinanceReportDialog(QDialog):
    """Book-by-book report including archive, with totals per currency."""

    HEADERS = [
        "Book", "Status", "Currency", "Gross incl VAT", "VAT",
        "Revenue excl VAT", "Expenses", "Income tax", "Nat. Insurance",
        "Other", "Estimated net", "Hours", "Net / hour",
    ]

    def __init__(self, rows, parent=None):
        super().__init__(parent)
        self.setWindowTitle("All books — income and estimated net report")
        self.resize(1250, 680)
        root = QVBoxLayout(self)
        info = QLabel(
            "Active and archived books are included. Each book requires saved "
            "VAT and tax settings to appear in estimated totals. "
            "Different currencies are NEVER added together."
        )
        info.setWordWrap(True)
        root.addWidget(info)
        table = QTableWidget(len(rows), len(self.HEADERS))
        table.setHorizontalHeaderLabels(self.HEADERS)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.ResizeToContents
        )
        table.horizontalHeader().setStretchLastSection(True)
        totals_by_currency = {}
        excluded_by_currency = {}
        for i, (title, archived, config, hours, finance) in enumerate(rows):
            currency = config["currency"]
            if finance is None:
                excluded_by_currency[currency] = (
                    excluded_by_currency.get(currency, 0) + 1
                )
                values = [
                    title, "Archived" if archived else "Active", currency,
                    "Not configured", "—", "—", "—", "—", "—", "—", "—",
                    f"{hours:.2f}", "—",
                ]
            else:
                totals_by_currency.setdefault(currency, []).append(finance)
                values = [
                    title, "Archived" if archived else "Active", currency,
                    display_money(finance["received_incl_vat"], currency),
                    display_money(finance["vat_collected"], currency),
                    display_money(finance["revenue_excl_vat"], currency),
                    display_money(finance["deductible_expenses"], currency),
                    display_money(finance["income_tax"], currency),
                    display_money(finance["national_insurance"], currency),
                    display_money(finance["other_deductions"], currency),
                    display_money(finance["net"], currency),
                    f"{finance['hours']:.2f}",
                    (display_money(finance["net_per_hour"], currency)
                     if finance["net_per_hour"] is not None else "—"),
                ]
            for j, value in enumerate(values):
                table.setItem(i, j, QTableWidgetItem(str(value)))
        root.addWidget(table)
        lines = []
        for currency, finances in sorted(totals_by_currency.items()):
            totals = total_finances(finances)
            hourly = (
                display_money(totals["net_per_hour"], currency)
                if totals["net_per_hour"] is not None else "N/A"
            )
            lines.append(
                f"{currency} · {len(finances)} configured books · "
                f"Incl VAT {display_money(totals['received_incl_vat'], currency)}  |  "
                f"VAT {display_money(totals['vat_collected'], currency)}  |  "
                f"Revenue excl VAT {display_money(totals['revenue_excl_vat'], currency)}  |  "
                f"Expenses {display_money(totals['deductible_expenses'], currency)}  |  "
                f"Income tax {display_money(totals['income_tax'], currency)}  |  "
                f"National Insurance {display_money(totals['national_insurance'], currency)}  |  "
                f"Other {display_money(totals['other_deductions'], currency)}  |  "
                f"Estimated net {display_money(totals['net'], currency)}  |  "
                f"Hours {totals['hours']:.2f}  |  Net/hr {hourly}"
            )
        for currency, count in sorted(excluded_by_currency.items()):
            lines.append(
                f"{currency}: {count} book(s) excluded until payment/tax "
                "settings are saved"
            )
        if not lines:
            lines.append("No book payments configured yet.")
        summary = QLabel("\n".join(lines))
        summary.setWordWrap(True)
        summary.setStyleSheet(
            "background: #edf2fa; padding: 12px; border-radius: 8px;"
        )
        root.addWidget(summary)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        root.addWidget(close)
