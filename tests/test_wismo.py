# Tests for Part C, on the real generated data plus small hand-made cases.
import os, sys, unittest
from datetime import datetime
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "wismo"))
import store
from replies import suggest_reply


class TestWismo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.conn = store.load()

    def test_about_1000_orders_and_sample_rows_kept(self):
        self.assertEqual(self.conn.execute("SELECT count(*) FROM orders").fetchone()[0], 1000)
        row = self.conn.execute("SELECT * FROM orders WHERE order_id='DB10231'").fetchone()
        self.assertEqual((row["awb"], row["total"]), ("DL883201", 540))

    def test_search_by_phone_order_id_and_awb_give_same_customer_newest_first(self):
        for q in ["9876500011", "+91 98765 00011", "DB10233", "db10233", "DL883201"]:
            how, orders = store.search(self.conn, q)
            self.assertEqual(orders[0]["customer_phone"], "9876500011", q)
            dates = [o["created_at"] for o in orders]
            self.assertEqual(dates, sorted(dates, reverse=True), q)

    def test_unknown_search_returns_nothing(self):
        self.assertEqual(store.search(self.conn, "XX000000"), (None, []))

    def test_empty_search_returns_nothing(self):
        # found by the code-reviewer agent: "" matched the empty AWB of packed orders
        for q in ["", "   "]:
            self.assertEqual(store.search(self.conn, q), (None, []))

    def test_open_ticket_messages_fit_the_matched_order(self):
        # found by the code-reviewer agent: "Delivery boy never came" on a packed order
        wrong = {"packed": ["delivered", "Delivery boy"], "returned": ["shows delivered"]}
        for t in store.open_tickets(self.conn):
            order = store.latest_order(self.conn, t["customer_phone"], t["created_at"])
            for word in wrong.get(order["status"], []):
                self.assertNotIn(word, t["message"], (t["ticket_id"], order["order_id"]))

    def test_ticket_is_matched_with_order_placed_before_it(self):
        # Asha also has a newer order (made by the generator) placed after ticket T501.
        order = store.latest_order(self.conn, "9876500011", "2026-11-26T11:00:00")
        self.assertEqual(order["order_id"], "DB10233")

    def test_stuck_rule(self):
        as_of = datetime(2026, 11, 27, 10, 0)
        order = {"status": "shipped", "shipped_at": "2026-11-19T09:00:00", "created_at": "2026-11-18T09:00:00"}
        self.assertTrue(store.is_stuck(order, as_of))                         # 8 days
        self.assertFalse(store.is_stuck(dict(order, shipped_at="2026-11-21T09:00:00"), as_of))  # 6 days
        self.assertFalse(store.is_stuck(dict(order, status="delivered"), as_of))
        self.assertTrue(store.is_stuck(dict(order, shipped_at=""), as_of))     # falls back to created_at

    def test_flags_find_customers_with_several_open_tickets(self):
        stuck, chasing = store.flags(self.conn)
        self.assertTrue(all(c["open_tickets"] > 1 for c in chasing))
        self.assertGreater(len(chasing), 0)
        self.assertTrue(all(o["status"] == "shipped" for o in stuck))

    def test_reply_for_each_status(self):
        base = dict(order_id="DB1", customer_name="Asha R", items="x", courier="Delhivery",
                    awb="DL1", pincode="560034", total=540, shipped_at="2026-11-21T10:00:00", created_at="")
        class Row(dict):
            def keys(self): return super().keys()
        self.assertIn("packed", suggest_reply(Row(base, status="packed")))
        self.assertIn("21 Nov", suggest_reply(Row(base, status="shipped")))
        self.assertIn("longer than usual", suggest_reply(Row(base, status="shipped"), stuck=True))
        self.assertIn("missing-package", suggest_reply(Row(base, status="delivered")))
        self.assertIn("₹540", suggest_reply(Row(base, status="returned")))
        # no shipped_at (the 4 sample rows): the date is left out, not guessed
        self.assertIn("shipped with Delhivery (tracking", suggest_reply(Row(base, status="shipped", shipped_at="")))
        self.assertIn("order ID", suggest_reply(None))


if __name__ == "__main__":
    unittest.main()
