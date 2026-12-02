"""Explicit, editable cash-flow estimates for a book project.

This is NOT a personal tax assessment. Income tax and National Insurance
percentages are supplied by the user; actual liabilities depend on their
overall annual circumstances. All values refer to the same currency.
"""
from decimal import Decimal, ROUND_HALF_UP

CENT = Decimal("0.01")
DEFAULT_VAT_PERCENT = Decimal("18")
CURRENCIES = {"ILS": "₪", "USD": "$", "EUR": "€", "GBP": "£"}


def money(value):
    return Decimal(str(value)).quantize(CENT, rounding=ROUND_HALF_UP)


def estimate_book_finances(
    amount, *, includes_vat, vat_percent=18,
    income_tax_percent=0, national_insurance_percent=0,
    deductible_expenses=0, other_deductions=0, hours=0,
):
    """Return line-item amounts; income tax and insurance are simple estimates.

    VAT on deductible expenses (input-VAT credit) and annual credit/allowance
    rules are not computed. Deductible expenses reduce the estimation base;
    'other deductions' are cash deductions AFTER percentage-based taxes.
    """
    amount = money(amount)
    vat_rate = Decimal(str(vat_percent))
    income_rate = Decimal(str(income_tax_percent))
    insurance_rate = Decimal(str(national_insurance_percent))
    expenses = money(deductible_expenses)
    other = money(other_deductions)
    working_hours = Decimal(str(hours))
    if min(amount, expenses, other, working_hours) < 0:
        raise ValueError("Amounts, expenses and hours must be nonnegative")
    if not all(Decimal("0") <= r <= Decimal("100")
               for r in (vat_rate, income_rate, insurance_rate)):
        raise ValueError("Percentage values must be between 0 and 100")
    if includes_vat:
        gross = amount
        revenue = money(amount / (Decimal(1) + vat_rate / 100))
    else:
        revenue = amount
        gross = money(amount * (Decimal(1) + vat_rate / 100))
    vat = gross - revenue
    taxable_profit = max(Decimal("0.00"), revenue - expenses)
    income_tax = money(taxable_profit * income_rate / 100)
    insurance = money(taxable_profit * insurance_rate / 100)
    net = revenue - expenses - income_tax - insurance - other
    return {
        "received_incl_vat": gross,
        "revenue_excl_vat": revenue,
        "vat_collected": vat,
        "deductible_expenses": expenses,
        "taxable_estimate_base": taxable_profit,
        "income_tax": income_tax,
        "national_insurance": insurance,
        "other_deductions": other,
        "net": net,
        "hours": working_hours,
        "net_per_hour": money(net / working_hours) if working_hours else None,
        "revenue_per_hour": money(revenue / working_hours)
                            if working_hours else None,
    }


def total_finances(records):
    """Sum identically-denominated per-book records; never sum mixed currencies."""
    records = list(records)
    names = (
        "received_incl_vat", "revenue_excl_vat", "vat_collected",
        "deductible_expenses", "taxable_estimate_base",
        "income_tax", "national_insurance", "health_insurance", "other_deductions", "net",
    )
    totals = {key: sum((r.get(key, Decimal("0.00")) for r in records), Decimal("0.00"))
              for key in names}
    hours = sum((r["hours"] for r in records), Decimal("0"))
    totals["hours"] = hours
    totals["net_per_hour"] = money(totals["net"] / hours) if hours else None
    totals["revenue_per_hour"] = (
        money(totals["revenue_excl_vat"] / hours) if hours else None
    )
    return totals
