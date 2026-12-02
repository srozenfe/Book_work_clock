"""Regression tests for VAT, user-supplied tax estimates, and income totals."""
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import book_work_clock as app
from finances import estimate_book_finances, total_finances


class CalculationTests(unittest.TestCase):
    def test_5900_including_18_percent_vat_is_5000_before_tax(self):
        finance = estimate_book_finances(
            5900, includes_vat=True, vat_percent=18, hours=10,
        )
        self.assertEqual(finance["received_incl_vat"], Decimal("5900.00"))
        self.assertEqual(finance["vat_collected"], Decimal("900.00"))
        self.assertEqual(finance["revenue_excl_vat"], Decimal("5000.00"))
        self.assertEqual(finance["net"], Decimal("5000.00"))
        self.assertEqual(finance["net_per_hour"], Decimal("500.00"))

    def test_5000_before_vat_is_5900_gross(self):
        finance = estimate_book_finances(
            5000, includes_vat=False, vat_percent=18, hours=5,
        )
        self.assertEqual(finance["received_incl_vat"], Decimal("5900.00"))
        self.assertEqual(finance["vat_collected"], Decimal("900.00"))
        self.assertEqual(finance["net_per_hour"], Decimal("1000.00"))

    def test_expenses_reduce_estimation_base_but_other_costs_are_post_tax(self):
        finance = estimate_book_finances(
            5900, includes_vat=True, vat_percent=18,
            income_tax_percent=20, national_insurance_percent=10,
            deductible_expenses=100, other_deductions=50, hours=10,
        )
        self.assertEqual(finance["taxable_estimate_base"], Decimal("4900.00"))
        self.assertEqual(finance["income_tax"], Decimal("980.00"))
        self.assertEqual(finance["national_insurance"], Decimal("490.00"))
        self.assertEqual(finance["net"], Decimal("3380.00"))
        self.assertEqual(finance["net_per_hour"], Decimal("338.00"))

    def test_zero_vat_and_no_hours(self):
        finance = estimate_book_finances(
            2000, includes_vat=True, vat_percent=0, hours=0,
        )
        self.assertEqual(finance["vat_collected"], Decimal("0.00"))
        self.assertIsNone(finance["net_per_hour"])

    def test_totals_are_weighted_by_total_hours_not_average_hourly_rates(self):
        one = estimate_book_finances(
            1180, includes_vat=True, vat_percent=18, hours=10
        )
        two = estimate_book_finances(
            2360, includes_vat=True, vat_percent=18, hours=5
        )
        totals = total_finances([one, two])
        self.assertEqual(totals["received_incl_vat"], Decimal("3540.00"))
        self.assertEqual(totals["vat_collected"], Decimal("540.00"))
        self.assertEqual(totals["revenue_excl_vat"], Decimal("3000.00"))
        self.assertEqual(totals["hours"], Decimal("15"))
        self.assertEqual(totals["net_per_hour"], Decimal("200.00"))

    def test_negative_net_is_visible_not_clamped(self):
        finance = estimate_book_finances(
            100, includes_vat=False, vat_percent=18,
            other_deductions=200, hours=1,
        )
        self.assertEqual(finance["net"], Decimal("-100.00"))
        self.assertEqual(finance["net_per_hour"], Decimal("-100.00"))

    def test_invalid_rates_and_negative_amounts_rejected(self):
        with self.assertRaises(ValueError):
            estimate_book_finances(100, includes_vat=True, vat_percent=101)
        with self.assertRaises(ValueError):
            estimate_book_finances(-100, includes_vat=True)


class FinancialDatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        directory = Path(self.tmp.name)
        for name, value in (("APP_DIR", directory),
                            ("DB_FILE", directory / "test.sqlite3")):
            patcher = patch.object(app, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.store = app.Store()
        self.addCleanup(self.store.db.close)

    def config(self, payment=5900, currency="ILS", includes=True):
        return {
            "payment": payment,
            "currency": currency,
            "vat_included": includes,
            "vat_rate": 18,
            "income_tax_percent": 20,
            "national_insurance_percent": 10,
            "deductible_expenses": 100,
            "other_deductions": 50,
        }

    def test_existing_payments_have_no_assumed_vat_or_tax_rates(self):
        book_id, _ = self.store.add_book("Old", [r"C:\\Files\\old.docx"])
        self.store.update_payment(book_id, 5900, "ILS")
        settings = self.store.book_finance(book_id)
        self.assertEqual(settings["payment"], 5900)
        self.assertIsNone(settings["vat_included"])
        self.assertIsNone(settings["income_tax_percent"])
        self.assertIsNone(settings["national_insurance_percent"])
        self.assertIsNone(self.store.calculate_finance(settings, 5))

    def test_saving_finance_and_archive_retains_net_and_history(self):
        book_id, _ = self.store.add_book("Book", [r"C:\\Files\\new.docx"])
        self.store.update_finance(book_id, self.config())
        from datetime import timezone
        start = datetime(2026, 11, 14, 10, tzinfo=timezone.utc)
        self.store.add_manual(
            book_id, start, start + timedelta(hours=10), "Editing"
        )
        self.store.archive_book(book_id)
        rows = self.store.finance_rows()
        self.assertEqual(len(rows), 1)
        title, archived, config, hours, amounts = rows[0]
        self.assertTrue(archived)
        self.assertEqual(hours, 10)
        self.assertEqual(amounts["net"], Decimal("3380.00"))
        self.assertEqual(amounts["net_per_hour"], Decimal("338.00"))
        self.store.restore_book(book_id)
        self.assertFalse(self.store.finance_rows()[0][1])
        self.assertEqual(self.store.book_finance(book_id), config)

    def test_zero_effective_tax_rates_count_as_configured(self):
        book_id, _ = self.store.add_book("Free", [r"C:\\Files\\f.pdf"])
        settings = self.config(payment=1180)
        settings["income_tax_percent"] = 0
        settings["national_insurance_percent"] = 0
        self.store.update_finance(book_id, settings)
        self.assertIsNotNone(
            self.store.calculate_finance(self.store.book_finance(book_id), 2)
        )

    def test_invoice_changes_preserve_book_session_and_archive_ids(self):
        book_id, _ = self.store.add_book("One", [r"C:\\Files\\file.pdf"])
        self.store.update_finance(book_id, self.config())
        session_id = self.store.start_segment(book_id)
        self.store.save_segment(session_id, 3600)
        amended = self.config(payment=2360, includes=False)
        self.store.update_finance(book_id, amended)
        self.assertEqual(
            self.store.calculate_finance(
                self.store.book_finance(book_id), 1
            )["received_incl_vat"], Decimal("2784.80")
        )
        self.assertEqual(self.store.get_session(session_id)[1], book_id)

    def test_migration_of_old_schema_with_existing_data_is_non_destructive(self):
        # Simulate app v0.3.7 database, including existing book payment.
        self.store.db.execute(
            """INSERT INTO books(title,document_path,payment,currency)
               VALUES('Legacy','legacy.docx',5900,'ILS')"""
        )
        self.store.db.commit()
        book_id = self.store.db.execute(
            "SELECT id FROM books WHERE title='Legacy'"
        ).fetchone()[0]
        self.store.ensure_payment_schema()
        self.store.ensure_payment_schema()
        self.assertEqual(self.store.book_payment(book_id), (5900.0, "ILS"))
        self.assertIsNone(self.store.book_finance(book_id)["vat_included"])


if __name__ == "__main__":
    unittest.main()
