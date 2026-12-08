
"""UC1 Place Print Order: the operation, its extensions and the database behind it.

Run:
    python -m unittest discover -s tests -v
"""

import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "src")
)

import db as database
import print_orders


REPORT = {
    "fileName": "report.pdf",
    "pageCount": 10,
    "copies": 2,
    "paperFormat": "A4",
    "isColor": False,
    "isDoubleSided": True
}


class PlaceOrder(unittest.TestCase):

    def setUp(self):
        self.db = database.connect(":memory:", demo_data=True)
        self.addCleanup(self.db.close)

    def count(self, table):
        return self.db.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

    def test_main_success_scenario(self):
        order, outcome = print_orders.place_order(
            self.db, 1, [REPORT]
        )

        self.assertEqual(outcome, "confirmed")
        self.assertEqual(order["status"], "Paid")
        self.assertEqual(order["totalPrice"], 30.0)

        self.assertEqual(self.count("print_orders"), 1)
        self.assertEqual(self.count("print_items"), 1)
        self.assertEqual(self.count("payments"), 1)

    def test_extension_4a_empty_file_is_refused_and_nothing_is_stored(self):
        with self.assertRaises(print_orders.Invalid):
            print_orders.place_order(
                self.db,
                1,
                [dict(REPORT, pageCount=0)]
            )

        self.assertEqual(self.count("print_orders"), 0)
        self.assertEqual(self.count("print_items"), 0)
        self.assertEqual(self.count("payments"), 0)

    def test_extension_4a_unsupported_format_is_refused(self):
        with self.assertRaises(print_orders.Invalid):
            print_orders.place_order(
                self.db,
                1,
                [dict(REPORT, fileName="virus.exe")]
            )

        self.assertEqual(self.count("print_orders"), 0)
        self.assertEqual(self.count("print_items"), 0)

    def test_extension_4b_not_enough_paper_is_refused_and_nothing_is_stored(self):
        a3 = dict(
            REPORT,
            paperFormat="A3",
            pageCount=6,
            copies=2,
            isDoubleSided=False
        )

        with self.assertRaises(print_orders.NotAllowed):
            print_orders.place_order(
                self.db, 1, [a3]
            )

        self.assertEqual(self.count("print_orders"), 0)
        self.assertEqual(self.count("print_items"), 0)
        self.assertEqual(self.count("payments"), 0)

    def test_br1_an_order_needs_a_print_item(self):
        with self.assertRaises(print_orders.Invalid):
            print_orders.place_order(
                self.db, 1, []
            )

        self.assertEqual(self.count("print_orders"), 0)

    def test_extension_7a_declined_payment_leaves_the_order_submitted(self):
        order, outcome = print_orders.place_order(
            self.db, 1, [REPORT], "declined"
        )

        self.assertEqual(
            (outcome, order["status"]),
            ("declined", "Submitted")
        )

        self.assertEqual(self.count("print_orders"), 1)
        self.assertEqual(self.count("print_items"), 1)
        self.assertEqual(self.count("payments"), 0)

    def test_extension_7b_no_answer_leaves_the_order_submitted(self):
        order, outcome = print_orders.place_order(
            self.db, 1, [REPORT], "no_answer"
        )

        self.assertEqual(
            (outcome, order["status"]),
            ("no_answer", "Submitted")
        )

        self.assertEqual(self.count("print_orders"), 1)
        self.assertEqual(self.count("print_items"), 1)
        self.assertEqual(self.count("payments"), 0)


class StoredInARealDatabase(unittest.TestCase):

    def setUp(self):
        self.db = database.connect(":memory:", demo_data=True)
        self.addCleanup(self.db.close)

    def test_the_order_is_still_there_after_a_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder) / "test.db")

            db = database.connect(path, demo_data=True)

            try:
                order, _ = print_orders.place_order(
                    db, 1, [REPORT]
                )
                order_id = order["id"]
            finally:
                db.close()

            db = database.connect(path)

            try:
                stored_order = print_orders.get(db, order_id)

                self.assertEqual(stored_order["status"], "Paid")
                self.assertEqual(stored_order["id"], order_id)
                self.assertEqual(stored_order["totalPrice"], 30.0)
            finally:
                db.close()

    def test_the_database_itself_refuses_an_unknown_status(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                "INSERT INTO print_orders "
                "(customer_id, created_at, status) "
                "VALUES (1, 'x', 'Lost')"
            )

    def test_the_database_rejects_invalid_boolean_values(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute(
                """
                INSERT INTO print_items (
                    print_order_id,
                    paper_format_id,
                    file_name,
                    page_count,
                    copies,
                    is_color,
                    is_double_sided
                )
                VALUES (1, 1, 'report.pdf', 10, 1, 2, 0)
                """
            )


if __name__ == "__main__":
    unittest.main()
