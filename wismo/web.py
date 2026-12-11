# web.py: a one-page web tool for the support team. Standard library only.
#   python wismo/web.py    then open http://localhost:8000
#
# "Send" does not really send anything (there is no WhatsApp/email hook-up here): it saves the
# edited reply to wismo/data/sent_replies.csv so you can see exactly what support would send.
import csv, html, os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, quote, urlparse
import store
from replies import suggest_reply

CONN = store.load()
AS_OF = store.snapshot_time(CONN)
SENT_LOG = os.path.join(store.HERE, "data", "sent_replies.csv")
e = html.escape

STYLE = """body{font-family:system-ui,sans-serif;max-width:960px;margin:auto;padding:12px;color:#222}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{border-bottom:1px solid #ddd;padding:6px;text-align:left}
.stuck{background:#ffe9e6}.badge{background:#c0392b;color:#fff;border-radius:4px;padding:1px 6px;font-size:12px}
.ticket{border:1px solid #ddd;border-radius:8px;padding:10px;margin:10px 0}textarea{width:100%;height:70px;font:inherit}
input[type=text]{width:60%;padding:6px}.ok{background:#e8f6ec;padding:8px;border-radius:6px}"""


def orders_table(orders):
    rows = "".join(
        f"<tr class='{'stuck' if store.is_stuck(o, AS_OF) else ''}'><td>{e(o['order_id'])}</td>"
        f"<td>{e(o['created_at'][:10])}</td><td>{e(o['status'])}"
        f"{' <span class=badge>stuck</span>' if store.is_stuck(o, AS_OF) else ''}</td>"
        f"<td>{e(o['courier'] or '-')}</td><td>{e(o['awb'] or '-')}</td><td>{e(o['items'])}</td>"
        f"<td>₹{e(str(o['total']))}</td></tr>" for o in orders)
    return ("<table><tr><th>Order</th><th>Date</th><th>Status</th><th>Courier</th><th>AWB</th>"
            f"<th>Items</th><th>Total</th></tr>{rows}</table>")


def page(params):
    q = params.get("q", [""])[0]
    parts = [f"<h1>Where is my order?</h1><p>Data as of {AS_OF:%d %b %Y %H:%M}</p>",
             "<form><input type=text name=q placeholder='Phone, order ID or AWB' "
             f"value='{e(q)}'> <button>Search</button></form>"]
    if "saved" in params:
        parts.append(f"<p class=ok>Reply for {e(params['saved'][0])} saved to sent_replies.csv.</p>")
    if q:
        how, orders = store.search(CONN, q)
        if orders:
            parts.append(f"<h2>{e(orders[0]['customer_name'])} ({e(orders[0]['customer_phone'])})</h2>"
                         f"<p>Found by {how}. {len(orders)} orders, newest first.</p>{orders_table(orders)}")
        else:
            parts.append(f"<p>No orders found for <b>{e(q)}</b>.</p>")

    stuck, chasing = store.flags(CONN, AS_OF)
    chasing_phones = {c["customer_phone"]: c["open_tickets"] for c in chasing}
    parts.append(f"<h2>Flags</h2><p><b>{len(stuck)}</b> orders shipped more than {store.STUCK_AFTER_DAYS} days "
                 f"ago and not delivered. <b>{len(chasing)}</b> customers have more than 1 open ticket.</p>"
                 f"<details><summary>Show stuck orders</summary>{orders_table(stuck)}</details>")

    parts.append("<h2>Open tickets</h2>")
    for t in store.open_tickets(CONN):
        order = store.latest_order(CONN, t["customer_phone"], t["created_at"])
        reply = suggest_reply(order, order is not None and store.is_stuck(order, AS_OF))
        badge = (f" <span class=badge>{chasing_phones[t['customer_phone']]} open tickets</span>"
                 if t["customer_phone"] in chasing_phones else "")
        latest = (f"Latest order: <a href='/?q={e(order['order_id'])}'>{e(order['order_id'])}</a> "
                  f"({e(order['status'])})" if order else "No order on this number")
        parts.append(
            f"<div class=ticket><b>{e(t['ticket_id'])}</b> · {e(t['channel'])} · {e(t['customer_phone'])}{badge}"
            f"<p>“{e(t['message'])}”</p><p>{latest}</p>"
            f"<form method=post action=/send><input type=hidden name=ticket_id value='{e(t['ticket_id'])}'>"
            f"<textarea name=reply>{e(reply)}</textarea><button>Send (save)</button></form></div>")
    return f"<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width'>" \
           f"<title>Where is my order?</title><style>{STYLE}</style>{''.join(parts)}"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        if url.path != "/":
            self.send_error(404)
            return
        body = page(parse_qs(url.query)).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        if urlparse(self.path).path != "/send":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        ticket_id, reply = form.get("ticket_id", [""])[0], form.get("reply", [""])[0]
        new_file = not os.path.exists(SENT_LOG)
        with open(SENT_LOG, "a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new_file:
                w.writerow(["ticket_id", "saved_at", "reply"])
            w.writerow([ticket_id, datetime.now().isoformat(timespec="seconds"), reply])
        self.send_response(303)
        self.send_header("Location", "/?saved=" + quote(ticket_id))
        self.end_headers()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    print(f"Open http://localhost:{port}  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
