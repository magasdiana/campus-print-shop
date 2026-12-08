
"""The API container of the print shop.

Run: python3 src/api.py

POST /print-orders is the message of the sequence diagram
in docs/3-behavior.

Responses:
201 - order created and payment confirmed
400 - invalid request
404 - customer or order not found
409 - business rule violation
402 - payment declined
202 - Payment Provider did not answer

GET /print-orders/<id> only reads an order.
"""

import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

import db as database
import print_orders


class Api(BaseHTTPRequestHandler):
    db = None

    def do_GET(self):
        path = urlsplit(self.path).path
        match = re.fullmatch(r"/print-orders/(\d+)", path)

        if not match:
            return self.answer(404, {"error": "no such address"})

        try:
            order = print_orders.get(self.db, int(match[1]))
            return self.answer(200, order)

        except print_orders.NotFound as missing:
            return self.answer(404, {"error": str(missing)})

    def do_POST(self):
        path = urlsplit(self.path).path

        if path != "/print-orders":
            return self.answer(404, {"error": "no such address"})

        body = self.read_json()

        if body is None:
            return self.answer(400, {"error": "request body must be a valid JSON object"})

        if "customerId" not in body or "items" not in body:
            return self.answer(
                400,
                {"error": "customerId and items are required"}
            )

        customer_id = body["customerId"]

        if (
            not isinstance(customer_id, int)
            or isinstance(customer_id, bool)
            or customer_id < 1
        ):
            return self.answer(
                400,
                {"error": "customerId must be a positive integer"}
            )

        if not isinstance(body["items"], list):
            return self.answer(
                400,
                {"error": "items must be a list"}
            )

        try:
            order, outcome = print_orders.place_order(
                self.db,
                customer_id,
                body["items"],
                body.get("simulatePayment", "confirmed")
            )

        except print_orders.Invalid as problem:
            return self.answer(400, {"error": str(problem)})

        except print_orders.NotAllowed as rule:
            return self.answer(409, {"error": str(rule)})

        except print_orders.NotFound as missing:
            return self.answer(404, {"error": str(missing)})

        if outcome == "confirmed":
            return self.answer(201, order)

        if outcome == "declined":
            return self.answer(
                402,
                {
                    "error": (
                        "the payment was declined; "
                        "the order stays Submitted, pay again"
                    ),
                    "order": order
                }
            )

        return self.answer(
            202,
            {
                "message": (
                    "the Payment Provider did not answer; "
                    "the order stays Submitted, check its status later"
                ),
                "order": order
            }
        )

    def read_json(self):
        try:
            content_length = int(
                self.headers.get("Content-Length", 0)
            )
            raw = self.rfile.read(content_length)
            body = json.loads(raw or b"{}")

            return body if isinstance(body, dict) else None

        except (ValueError, json.JSONDecodeError):
            return None

    def answer(self, status, body):
        data = json.dumps(
            body,
            ensure_ascii=False,
            indent=2
        ).encode("utf-8")

        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def serve(db, port=8000):
    Api.db = db
    return HTTPServer(("127.0.0.1", port), Api)


if __name__ == "__main__":
    db = database.connect("print_shop.db", demo_data=True)
    server = serve(db)

    print(
        "Print shop API: "
        "POST http://localhost:8000/print-orders "
        "(stop with Ctrl+C)"
    )

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        db.close()
