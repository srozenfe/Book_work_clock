"""2026 Israeli self-employed incremental book-income estimate (ILS only).

Calculation based on:
- Israel Tax Authority 2026 earned-income tax brackets (March 30, 2026 update).
- National Insurance Institute 2026 self-employed rate table and 52% deduction.
- The user's explicitly chosen income-tax credit points.

Models an Israeli resident age 18–retirement, with only self-employed earned
income, registered as a self-employed contributor for the full year, no unusual
credits/deductions, and steady annual income. It is NOT a tax return, bill,
VAT settlement, withholding-tax calculation, or accountant substitute.
"""
from decimal import Decimal, ROUND_HALF_UP

CENTS = Decimal("0.01")
TAX_YEAR = 2026
VAT_PERCENT = Decimal("18")
CREDIT_POINT_VALUE = Decimal("2904")
ANNUAL_TAX_BRACKETS = (
    (Decimal("84120"), Decimal("0.10")),
    (Decimal("120720"), Decimal("0.14")),
    (Decimal("228000"), Decimal("0.20")),
    (Decimal("301200"), Decimal("0.31")),
    (Decimal("560280"), Decimal("0.35")),
    (Decimal("Infinity"), Decimal("0.47")),
)
NI_REDUCED_ANNUAL = Decimal("7703") * 12
NI_MAX_ANNUAL = Decimal("51910") * 12
NI_MIN_ANNUAL = Decimal("3442") * 12
NI_REDUCED_RATE = Decimal("0.0447")
NI_FULL_RATE = Decimal("0.1283")
HEALTH_REDUCED_RATE = Decimal("0.0323")
HEALTH_FULL_RATE = Decimal("0.0517")
NI_DEDUCTIBLE_FRACTION = Decimal("0.52")

SOURCE_TAX = "https://www.gov.il/BlobFolder/dynamiccollectorresultitem/employers-info-300326-1/he/IncomeTax_IncomeTaxEmployersInfo_employers-info-300326-1.pdf"
SOURCE_NI = "https://www.btl.gov.il/insurance/national%20insurance/type_list/self_employed/pages/rates.aspx"
SOURCE_NI_DEDUCTION = "https://www.btl.gov.il/insurance/national%20insurance/type_list/self_employed/pages/hishov.dmey.bituach.aspx"


def dec(value):
    return Decimal(str(value))


def shekels(value):
    return dec(value).quantize(CENTS, rounding=ROUND_HALF_UP)


def validate_profile(profile):
    if int(profile["tax_year"]) != TAX_YEAR:
        raise ValueError("The automatic statutory tax model supports 2026 only.")
    for key in ("annual_turnover", "annual_expenses", "credit_points"):
        if dec(profile[key]) < 0:
            raise ValueError(f"{key} cannot be negative.")
    rate = dec(profile["vat_rate"])
    if not 0 <= rate <= 100:
        raise ValueError("VAT rate must be between 0% and 100%.")
    if dec(profile["credit_points"]) > 100:
        raise ValueError("Please enter the actual number of tax-credit points.")


def annual_income_tax(taxable_income, credit_points):
    """2026 earned-income progressive rates net of tax-credit points."""
    taxable = max(dec(taxable_income), Decimal(0))
    lower = Decimal(0)
    due = Decimal(0)
    for upper, rate in ANNUAL_TAX_BRACKETS:
        portion = max(Decimal(0), min(taxable, upper) - lower)
        due += portion * rate
        lower = upper
        if taxable <= upper:
            break
    return max(Decimal(0), due - dec(credit_points) * CREDIT_POINT_VALUE)


def _insurance_on_base(assessment_base):
    base = min(max(dec(assessment_base), Decimal(0)), NI_MAX_ANNUAL)
    reduced = min(base, NI_REDUCED_ANNUAL)
    regular = max(base - reduced, Decimal(0))
    return (
        reduced * NI_REDUCED_RATE + regular * NI_FULL_RATE,
        reduced * HEALTH_REDUCED_RATE + regular * HEALTH_FULL_RATE,
    )


def annual_contributions(profit):
    """Apply the NII 52%-of-NI adjustment using a convergent fixed-point.

    This is the steady-year approximation to the NII quarterly formula.
    Pension deductions, mixed salary, reserve service, and special statuses
    are out of scope. The minimum self-employed assessment base is used for
    positive income, when applicable.
    """
    profit = max(Decimal(0), dec(profit))
    if profit == 0:
        return Decimal(0), Decimal(0)
    base = profit
    for _ in range(100):
        assessment = min(
            NI_MAX_ANNUAL,
            max(NI_MIN_ANNUAL, base)
        )
        national, health = _insurance_on_base(assessment)
        next_base = max(Decimal(0), profit - NI_DEDUCTIBLE_FRACTION * national)
        if abs(next_base - base) < Decimal("0.0000001"):
            base = next_base
            break
        base = next_base
    base = min(NI_MAX_ANNUAL, max(NI_MIN_ANNUAL, base))
    return _insurance_on_base(base)


def annual_liabilities(profit, credit_points):
    profit = max(Decimal(0), dec(profit))
    national, health = annual_contributions(profit)
    taxable_income = max(Decimal(0), profit - NI_DEDUCTIBLE_FRACTION * national)
    return {
        "annual_income_tax": annual_income_tax(taxable_income, credit_points),
        "annual_national_insurance": national,
        "annual_health_insurance": health,
        "annual_assessment_base": taxable_income,
    }


def calculate_incremental_book(book_config, profile, hours=0):
    """Estimate take-home from a book using annual before/after liabilities.

    If turnover includes the tracked book, compare the current profit with
    profit LESS the book; otherwise compare current profit with profit PLUS it.
    Expenses entered at the annual level affect tax brackets but are never
    deducted again from book proceeds. Any per-book deductible expense is
    an *additional* cost and must not also be present in annual expenses.
    """
    validate_profile(profile)
    if book_config["currency"] != "ILS":
        raise ValueError("Israeli automatic tax estimates support ILS books only.")
    gross_entered = dec(book_config["payment"])
    if gross_entered < 0:
        raise ValueError("Book payment must not be negative.")
    vat_rate = dec(book_config["vat_rate"])
    if not 0 <= vat_rate <= 100:
        raise ValueError("VAT rate must be between 0 and 100.")
    if book_config["vat_included"] is None:
        raise ValueError("Please confirm whether the payment includes VAT.")
    if book_config["vat_included"]:
        invoice_gross = gross_entered
        book_revenue = gross_entered / (Decimal(1) + vat_rate / 100)
    else:
        book_revenue = gross_entered
        invoice_gross = gross_entered * (Decimal(1) + vat_rate / 100)
    book_expenses = dec(book_config.get("deductible_expenses", 0))
    other = dec(book_config.get("other_deductions", 0))
    if book_expenses < 0 or other < 0:
        raise ValueError("Book deductions must not be negative.")
    book_profit = book_revenue - book_expenses

    turnover = dec(profile["annual_turnover"])
    if profile["turnover_includes_vat"]:
        turnover /= Decimal(1) + dec(profile["vat_rate"]) / 100
    annual_profit = max(Decimal(0), turnover - dec(profile["annual_expenses"]))
    if profile["turnover_includes_books"]:
        before_profit = max(Decimal(0), annual_profit - book_profit)
        after_profit = annual_profit
    else:
        before_profit = annual_profit
        after_profit = max(Decimal(0), annual_profit + book_profit)
    before = annual_liabilities(before_profit, profile["credit_points"])
    after = annual_liabilities(after_profit, profile["credit_points"])
    tax = after["annual_income_tax"] - before["annual_income_tax"]
    national = after["annual_national_insurance"] - before["annual_national_insurance"]
    health = after["annual_health_insurance"] - before["annual_health_insurance"]
    net = book_profit - tax - national - health - other
    hours = dec(hours)
    if hours < 0:
        raise ValueError("Tracked hours cannot be negative.")
    return {
        "received_incl_vat": shekels(invoice_gross),
        "revenue_excl_vat": shekels(book_revenue),
        "vat_collected": shekels(invoice_gross - book_revenue),
        "deductible_expenses": shekels(book_expenses),
        "taxable_estimate_base": shekels(book_profit),
        "income_tax": shekels(tax),
        "national_insurance": shekels(national),
        "health_insurance": shekels(health),
        "other_deductions": shekels(other),
        "net": shekels(net),
        "hours": hours,
        "net_per_hour": shekels(net / hours) if hours else None,
        "revenue_per_hour": shekels(book_revenue / hours) if hours else None,
        "gross_per_hour": shekels(invoice_gross / hours) if hours else None,
        "tax_model": "Israel 2026 estimated annual incremental",
        "annual_expenses": shekels(profile["annual_expenses"]),
    }
