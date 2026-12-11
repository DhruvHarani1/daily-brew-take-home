# cli.py: the same tool in the terminal.
#   python wismo/cli.py search 9876500011     (phone, order ID or AWB)
#   python wismo/cli.py tickets               (open tickets + suggested replies)
#   python wismo/cli.py flags                 (stuck shipments, customers chasing us)
import argparse
from datetime import datetime
import store
from replies import suggest_reply


def main():
    ap = argparse.ArgumentParser(description="Where is my order? tool for the support team")
    ap.add_argument("command", choices=["search", "tickets", "flags"])
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--as-of", help="treat this time as 'now', e.g. 2026-11-27T10:00 (default: newest time in the data)")
    args = ap.parse_args()
    conn = store.load()
    as_of = datetime.fromisoformat(args.as_of) if args.as_of else store.snapshot_time(conn)

    if args.command == "search":
        how, orders = store.search(conn, args.query)
        if not orders:
            print("No orders found for", repr(args.query))
            return
        print(f"{orders[0]['customer_name']} ({orders[0]['customer_phone']}), found by {how}: {len(orders)} orders, newest first")
        for o in orders:
            flag = "  <-- STUCK" if store.is_stuck(o, as_of) else ""
            print(f"  {o['order_id']}  {o['created_at'][:10]}  {o['status']:9}  {o['courier'] or '-':10}  "
                  f"{o['awb'] or '-':9}  ₹{o['total']:<5} {o['items']}{flag}")

    elif args.command == "tickets":
        for t in store.open_tickets(conn):
            order = store.latest_order(conn, t["customer_phone"], t["created_at"])
            print(f"\n{t['ticket_id']}  {t['channel']}  {t['customer_phone']}: \"{t['message']}\"")
            if order:
                print(f"  latest order: {order['order_id']} ({order['status']})")
            print("  suggested reply:", suggest_reply(order, order is not None and store.is_stuck(order, as_of)))

    else:
        stuck, chasing = store.flags(conn, as_of)
        print(f"As of {as_of:%d %b %Y %H:%M}")
        print(f"\nShipped more than {store.STUCK_AFTER_DAYS} days ago, not delivered: {len(stuck)}")
        for o in stuck:
            print(f"  {o['order_id']}  {o['courier']} {o['awb']}  shipped {(o['shipped_at'] or o['created_at'])[:10]}  {o['customer_name']}")
        print(f"\nCustomers with more than 1 open ticket: {len(chasing)}")
        for c in chasing:
            print(f"  {c['customer_phone']}: {c['open_tickets']} open tickets")


if __name__ == "__main__":
    main()
