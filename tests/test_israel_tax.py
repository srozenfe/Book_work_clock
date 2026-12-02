"""2026 Israeli tax-profile regression tests (no network or real user data)."""
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import book_work_clock as app
from israel_tax import (
    calculate_incremental_book, annual_contributions, annual_liabilities,
    validate_profile, TAX_YEAR,
)


def example_profile(**overrides):
    profile = {
        "tax_year": 2026,
        "annual_turnover": 200000,
        "annual_expenses": 0,
        "turnover_includes_vat": False,
        "turnover_includes_books": True,
        "credit_points": 8.75,
        "vat_rate": 18,
    }
    profile.update(overrides)
    return profile


def example_book(**overrides):
    config = {
        "payment": 5900,
        "currency": "ILS",
        "vat_included": True,
        "vat_rate": 18,
        "deductible_expenses": 0,
        "other_deductions": 0,
    }
    config.update(overrides)
    return config


class TaxCalculationTests(unittest.TestCase):
    def test_example_5900_and_zero_expenses(self):
        result = calculate_incremental_book(example_book(), example_profile(), 10)
        self.assertEqual(result["received_incl_vat"], Decimal("5900.00"))
        self.assertEqual(result["vat_collected"], Decimal("900.00"))
        self.assertEqual(result["revenue_excl_vat"], Decimal("5000.00"))
        self.assertEqual(result["annual_expenses"], Decimal("0.00"))
        self.assertAlmostEqual(float(result["income_tax"]), 937.46, places=1)
        self.assertAlmostEqual(float(result["national_insurance"]), 601.38, places=1)
        self.assertAlmostEqual(float(result["health_insurance"]), 242.33, places=1)
        self.assertAlmostEqual(float(result["net"]), 3218.83, places=1)
        self.assertAlmostEqual(float(result["gross_per_hour"]), 590, places=2)
        self.assertAlmostEqual(float(result["net_per_hour"]), 321.88, places=1)

    def test_annual_expenses_default_can_be_updated_later(self):
        before = calculate_incremental_book(example_book(), example_profile(), 10)
        after = calculate_incremental_book(
            example_book(), example_profile(annual_expenses=20000), 10
        )
        self.assertEqual(before["annual_expenses"], Decimal("0.00"))
        self.assertEqual(after["annual_expenses"], Decimal("20000.00"))
        self.assertGreater(after["net"], before["net"])
        self.assertEqual(after["received_incl_vat"], before["received_incl_vat"])

    def test_annual_expenses_do_not_directly_reduce_one_book_revenue(self):
        result = calculate_incremental_book(
            example_book(), example_profile(annual_expenses=12000), 8
        )
        self.assertEqual(result["revenue_excl_vat"], Decimal("5000.00"))
        self.assertEqual(result["deductible_expenses"], Decimal("0.00"))

    def test_turnover_can_be_marked_vat_inclusive(self):
        excl_vat_turnover = example_profile(
            annual_turnover=200000,
            turnover_includes_vat=False
        )
        inclusive_turnover = example_profile(
            annual_turnover=236000,
            turnover_includes_vat=True
        )
        first = calculate_incremental_book(example_book(), excl_vat_turnover, 4)
        second = calculate_incremental_book(example_book(), inclusive_turnover, 4)
        self.assertEqual(first["net"], second["net"])

    def test_book_can_be_excluded_from_baseline_annual_turnover(self):
        base = calculate_incremental_book(
            example_book(), example_profile(turnover_includes_books=True), 4
        )
        added = calculate_incremental_book(
            example_book(), example_profile(turnover_includes_books=False), 4
        )
        self.assertEqual(base["revenue_excl_vat"], added["revenue_excl_vat"])
        self.assertAlmostEqual(float(base["net"]), float(added["net"]), places=1)

    def test_profile_year_and_negative_expenses_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "2026"):
            validate_profile(example_profile(tax_year=2027))
        with self.assertRaisesRegex(ValueError, "annual_expenses"):
            validate_profile(example_profile(annual_expenses=-1))

    def test_national_insurance_includes_health_as_separate_component(self):
        national, health = annual_contributions(200000)
        self.assertGreater(national, health)
        self.assertGreater(health, 0)

    def test_zero_hours_is_safe(self):
        result = calculate_incremental_book(example_book(), example_profile(), 0)
        self.assertIsNone(result["net_per_hour"])
        self.assertIsNone(result["gross_per_hour"])


class ProfileDatabaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        folder = Path(tmp.name)
        p1 = patch.object(app, "APP_DIR", folder)
        p2 = patch.object(app, "DB_FILE", folder / "test.sqlite3")
        p1.start(); p2.start()
        self.addCleanup(p2.stop)
        self.addCleanup(p1.stop)
        self.store = app.Store()
        self.addCleanup(self.store.db.close)

    def test_first_launch_defaults_to_zero_annual_expenses(self):
        profile = self.store.tax_profile()
        self.assertEqual(profile["annual_expenses"], 0)
        self.assertEqual(profile["annual_turnover"], 200000)
        self.assertEqual(profile["tax_year"], 2026)
        self.assertEqual(profile["credit_points"], 8.75)
        self.assertFalse(profile["turnover_includes_vat"])

    def test_editing_expenses_is_persisted_without_touching_book_history(self):
        book_id, _ = self.store.add_book(
            "My Book", [r"C:\\Books\\Manuscript.docx"]
        )
        self.store.update_finance(
            book_id,
            dict(example_book(), income_tax_percent=0,
                 national_insurance_percent=0),
        )
        record = self.store.start_segment(book_id)
        self.store.save_segment(record, 600.0)
        before = self.store.calculate_finance(self.store.book_finance(book_id), 1)
        profile = self.store.tax_profile()
        profile["annual_expenses"] = 20000
        self.store.update_tax_profile(profile)
        after = self.store.calculate_finance(self.store.book_finance(book_id), 1)
        self.assertEqual(self.store.tax_profile()["annual_expenses"], 20000)
        self.assertGreater(after["net"], before["net"])
        self.assertEqual(self.store.get_session(record)[1], book_id)
        self.assertEqual(self.store.book_finance(book_id)["payment"], 5900)

    def test_old_book_payment_without_vat_confirmation_not_misclassified(self):
        book_id, _ = self.store.add_book("Old", [r"C:\\Books\\old.docx"])
        self.store.update_payment(book_id, 5900, "ILS")
        self.assertIsNone(
            self.store.calculate_finance(self.store.book_finance(book_id), 3)
        )


if __name__ == "__main__":
    unittest.main()
