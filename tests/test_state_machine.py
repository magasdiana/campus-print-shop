
"""Tests that come from the state machine and the state-event table of docs/3-behavior.

Run:
    python -m unittest discover -s tests -v
"""

import sys
import unittest
from pathlib import Path

sys.path.insert(
    0,
    str(Path(__file__).resolve().parent.parent / "src")
)

import print_orders  # noqa: E402


class StateMachineTable(unittest.TestCase):
    """Tests allowed and refused state transitions."""

    def test_every_transition_of_the_diagram(self):
        # Main transitions from the state machine.
        self.assertEqual(
            print_orders.next_state("Submitted", "paymentConfirmed"),
            "Paid"
        )
        self.assertEqual(
            print_orders.next_state("Submitted", "cancel"),
            "Cancelled"
        )
        self.assertEqual(
            print_orders.next_state("Submitted", "expire"),
            "Cancelled"
        )
        self.assertEqual(
            print_orders.next_state("Paid", "cancel"),
            "Cancelled"
        )
        self.assertEqual(
            print_orders.next_state("Paid", "startPrinting"),
            "Printing"
        )
        self.assertEqual(
            print_orders.next_state("Printing", "markReady"),
            "Ready"
        )
        self.assertEqual(
            print_orders.next_state("Ready", "handOver"),
            "Collected"
        )

        # Finding F1: a late payment does not change Cancelled.
        self.assertEqual(
            print_orders.next_state("Cancelled", "paymentConfirmed"),
            "Cancelled"
        )

    def test_payment_confirmation_is_ignored_after_payment(self):
        # A repeated payment confirmation does not change the state.
        self.assertEqual(
            print_orders.next_state("Paid", "paymentConfirmed"),
            "Paid"
        )
        self.assertEqual(
            print_orders.next_state("Printing", "paymentConfirmed"),
            "Printing"
        )
        self.assertEqual(
            print_orders.next_state("Ready", "paymentConfirmed"),
            "Ready"
        )
        self.assertEqual(
            print_orders.next_state("Collected", "paymentConfirmed"),
            "Collected"
        )

    def test_finding_f1_a_late_payment_leaves_a_cancelled_order_cancelled(self):
        self.assertEqual(
            print_orders.next_state("Cancelled", "paymentConfirmed"),
            "Cancelled"
        )

    def test_finding_f2_printing_cannot_be_cancelled(self):
        with self.assertRaises(print_orders.NotAllowed):
            print_orders.next_state("Printing", "cancel")

    def test_br2_no_printing_before_payment(self):
        with self.assertRaises(print_orders.NotAllowed):
            print_orders.next_state("Submitted", "startPrinting")

    def test_every_other_pair_is_rejected(self):
        states = [
            "Submitted",
            "Paid",
            "Printing",
            "Ready",
            "Collected",
            "Cancelled"
        ]

        events = [
            "paymentConfirmed",
            "cancel",
            "expire",
            "startPrinting",
            "markReady",
            "handOver"
        ]

        allowed = set(print_orders.TRANSITIONS)

        # 8 state-machine transitions/ignore cases are defined in the table.
        self.assertEqual(len(allowed), 12)

        for state in states:
            for event in events:
                if (state, event) not in allowed:
                    with self.subTest(state=state, event=event):
                        with self.assertRaises(print_orders.NotAllowed):
                            print_orders.next_state(state, event)


if __name__ == "__main__":
    unittest.main()
