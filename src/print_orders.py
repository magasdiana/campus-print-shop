
"""Print orders: their life cycle and the operation of UC1 Place Print Order.

The state machine of docs/3-behavior lives in ONE place: the TRANSITIONS table below.
"""

import math
from datetime import datetime, timezone


SUPPORTED_FORMATS = ("pdf", "docx", "jpg", "png")
PAYMENT_ANSWERS = ("confirmed", "declined", "no_answer")


class Invalid(Exception):
    """The request is wrong. The API answers 400 Bad Request."""


class NotAllowed(Exception):
    """A business rule says no. The API answers 409 Conflict."""


class NotFound(Exception):
    """No such customer or order. The API answers 404 Not Found."""


TRANSITIONS = {
    ("Submitted", "paymentConfirmed"): "Paid",
    ("Submitted", "cancel"): "Cancelled",
    ("Submitted", "expire"): "Cancelled",
    ("Paid", "cancel"): "Cancelled",
    ("Paid", "startPrinting"): "Printing",
    ("Printing", "markReady"): "Ready",
    ("Ready", "handOver"): "Collected",


    ("Paid", "paymentConfirmed"): "Paid",
    ("Printing", "paymentConfirmed"): "Printing",
    ("Ready", "paymentConfirmed"): "Ready",
    ("Collected", "paymentConfirmed"): "Collected",
    ("Cancelled", "paymentConfirmed"): "Cancelled",
}


def next_state(state, event):
    """The only place that decides whether an event is allowed in a state."""
    if (state, event) not in TRANSITIONS:
        raise NotAllowed(
            f"'{event}' is not allowed when the order is {state}"
        )

    return TRANSITIONS[(state, event)]


def sheets_needed(page_count, copies, is_double_sided):
    """A double-sided print needs half as many sheets as pages."""
    return copies * (
        math.ceil(page_count / 2) if is_double_sided else page_count
    )


def get(db, order_id):
    """Return an order with its print items and derived total price."""
    row = db.execute(
        "SELECT id, customer_id AS customerId, "
        "operator_id AS operatorId, created_at AS createdAt, status "
        "FROM print_orders WHERE id = ?",
        (order_id,)
    ).fetchone()

    if row is None:
        raise NotFound(f"no order {order_id}")

    order = dict(row)
    order["items"] = []
    total = 0.0

    for item in db.execute(
        "SELECT i.file_name, i.page_count, i.copies, "
        "f.name AS paper_format, i.is_color, i.is_double_sided, "
        "f.price_per_page "
        "FROM print_items i "
        "JOIN paper_formats f ON f.id = i.paper_format_id "
        "WHERE i.print_order_id = ? ORDER BY i.id",
        (order_id,)
    ):
        order["items"].append({
            "fileName": item["file_name"],
            "pageCount": item["page_count"],
            "copies": item["copies"],
            "paperFormat": item["paper_format"],
            "isColor": bool(item["is_color"]),
            "isDoubleSided": bool(item["is_double_sided"])
        })

        total += (
            item["copies"]
            * item["page_count"]
            * item["price_per_page"]
        )

    order["totalPrice"] = round(total, 2)

    return order


def _check_item(db, item):
    """Validate one print item. Extension 4a: empty file or unsupported format."""
    if not isinstance(item, dict):
        raise Invalid("every print item must be an object")

    name = str(item.get("fileName", "")).strip()
    pages = item.get("pageCount")
    copies = item.get("copies", 1)

    if not isinstance(pages, int) or isinstance(pages, bool) or pages < 1:
        raise Invalid(f"the file '{name}' is empty")

    extension = (
        name.rsplit(".", 1)[-1].lower()
        if "." in name else ""
    )

    if extension not in SUPPORTED_FORMATS:
        raise Invalid(
            f"the file '{name}' has an unsupported format; "
            f"supported: {', '.join(SUPPORTED_FORMATS)}"
        )

    if not isinstance(copies, int) or isinstance(copies, bool) or copies < 1:
        raise Invalid("copies must be at least 1")

    paper = db.execute(
        "SELECT * FROM paper_formats WHERE name = ?",
        (item.get("paperFormat"),)
    ).fetchone()

    if paper is None:
        raise Invalid(
            f"unknown paper format '{item.get('paperFormat')}'"
        )

    double_sided = bool(item.get("isDoubleSided", False))

    return {
        "file_name": name,
        "pages": pages,
        "copies": copies,
        "paper_id": paper["id"],
        "is_color": int(bool(item.get("isColor", False))),
        "is_double_sided": int(double_sided),
        "sheets": sheets_needed(pages, copies, double_sided)
    }


def _check_stock(db, lines):
    """Extension 4b: refuse an order if there is not enough paper."""
    needed = {}

    for line in lines:
        paper_id = line["paper_id"]
        needed[paper_id] = needed.get(paper_id, 0) + line["sheets"]

    for paper_id, sheets in needed.items():
        paper = db.execute(
            "SELECT name, sheets_in_stock "
            "FROM paper_formats WHERE id = ?",
            (paper_id,)
        ).fetchone()

        if paper["sheets_in_stock"] < sheets:
            raise NotAllowed(
                f"not enough paper of format {paper['name']}: "
                f"the order needs {sheets} sheets, "
                f"{paper['sheets_in_stock']} left"
            )


def request_payment(amount, answer="confirmed"):
    """Simulate the external Payment Provider.

    The caller chooses its simulated response:
    confirmed, declined or no_answer.
    """
    return answer


def place_order(db, customer_id, items, payment_answer="confirmed", now=None):
    """UC1 Place Print Order, steps 4 to 8 of the main success scenario.

    Returns (order, outcome), where outcome is the simulated
    Payment Provider response: confirmed, declined or no_answer.
    """
    now = now or datetime.now(timezone.utc)

    if payment_answer not in PAYMENT_ANSWERS:
        raise Invalid(
            f"simulatePayment must be one of: {', '.join(PAYMENT_ANSWERS)}"
        )

    with db:
        customer = db.execute(
            "SELECT 1 FROM customers WHERE id = ?",
            (customer_id,)
        ).fetchone()

        if customer is None:
            raise NotFound("no such customer")

        if not isinstance(items, list) or not items:
            raise Invalid("an order needs at least one print item")

        lines = [_check_item(db, item) for item in items]

        # Extension 4b: check available paper before storing anything.
        _check_stock(db, lines)

        cursor = db.execute(
            "INSERT INTO print_orders "
            "(customer_id, created_at, status) "
            "VALUES (?, ?, 'Submitted')",
            (customer_id, now.isoformat())
        )

        order_id = cursor.lastrowid

        for line in lines:
            db.execute(
                "INSERT INTO print_items "
                "(print_order_id, paper_format_id, file_name, page_count, "
                "copies, is_color, is_double_sided) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    order_id,
                    line["paper_id"],
                    line["file_name"],
                    line["pages"],
                    line["copies"],
                    line["is_color"],
                    line["is_double_sided"]
                )
            )

    order = get(db, order_id)

    outcome = request_payment(order["totalPrice"], payment_answer)

    # Extension 7a and 7b: declined or no_answer.
    # The order remains Submitted and no payment is stored.
    if outcome == "confirmed":
        with db:
            new_status = next_state(
                order["status"],
                "paymentConfirmed"
            )

            db.execute(
                "UPDATE print_orders SET status = ? WHERE id = ?",
                (new_status, order_id)
            )

            db.execute(
                "INSERT INTO payments "
                "(print_order_id, amount, paid_at, transaction_number) "
                "VALUES (?, ?, ?, ?)",
                (
                    order_id,
                    order["totalPrice"],
                    now.isoformat(),
                    f"SIM-{order_id:06d}"
                )
            )

        order = get(db, order_id)

    return order, outcome
