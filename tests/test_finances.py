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
        self.store.update_finance(book_id, self.config(currency="USD"))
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


class PriorDatabaseMigrationTests(unittest.TestCase):
    def test_v037_book_and_session_survive_schema_upgrade(self):
        with tempfile.TemporaryDirectory() as temp:
            directory = Path(temp)
            dbfile = directory / "legacy.sqlite3"
            with sqlite3.connect(dbfile) as db:
                db.executescript("""
                    CREATE TABLE books (
                        id INTEGER PRIMARY KEY,
                        title TEXT NOT NULL,
                        document_path TEXT NOT NULL,
                        archived INTEGER NOT NULL DEFAULT 0,
                        payment REAL NOT NULL DEFAULT 0,
                        currency TEXT NOT NULL DEFAULT 'ILS'
                    );
                    CREATE TABLE sessions (
                        id INTEGER PRIMARY KEY,
                        book_id INTEGER NOT NULL,
                        started_at TEXT NOT NULL,
                        ended_at TEXT NOT NULL,
                        seconds REAL NOT NULL DEFAULT 0,
                        FOREIGN KEY(book_id) REFERENCES books(id)
                    );
                    INSERT INTO books (id,title,document_path,archived,payment,currency)
                        VALUES (17,'Original', 'original.docx', 1, 5900, 'ILS');
                    INSERT INTO sessions (id,book_id,started_at,ended_at,seconds)
                        VALUES (30,17,'2026-11-14T09:00:00+02:00',
                                '2026-11-14T10:00:00+02:00',3600);
                """)
            # sqlite3 context manager commits but does NOT close the connection.
            # Windows locks the file until this test database handle is closed.
            db.close()
            with patch.object(app, "APP_DIR", directory), patch.object(
                app, "DB_FILE", dbfile
            ):
                store = app.Store()
                try:
                    self.assertEqual(store.book_payment(17), (5900.0, "ILS"))
                    self.assertIsNone(store.book_finance(17)["vat_included"])
                    self.assertEqual(store.totals()[17], 3600)
                    self.assertEqual(len(store.history(17)), 1)
                    self.assertEqual(store.document_paths(17), ["original.docx"])
                    self.assertEqual(store.archived_books()[0][0], 17)
                finally:
                    store.db.close()


class FinancialDialogTests(unittest.TestCase):
    def test_payment_preview_updates_inclusive_vat_and_net(self):
        from PySide6.QtWidgets import QApplication
        from finance_ui import FinanceDialog
        qt_app = QApplication.instance() or QApplication([])
        config = dict(
            payment=5900, currency="ILS", vat_included=None, vat_rate=18,
            income_tax_percent=None, national_insurance_percent=None,
            deductible_expenses=0, other_deductions=0,
        )
        dialog = FinanceDialog(config, 10)
        self.assertIn("5,000.00", dialog.preview.text())
        self.assertIn("900.00", dialog.preview.text())
        dialog.income_tax.setValue(20)
        dialog.insurance.setValue(10)
        dialog.expenses.setValue(100)
        dialog.other.setValue(50)
        self.assertIn("3,380.00", dialog.preview.text())
        self.assertIn("338.00", dialog.preview.text())
        dialog.close()


if __name__ == "__main__":
    unittest.main()
