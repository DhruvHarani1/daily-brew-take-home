# generate_data.py: grow the 4 sample orders to ~1,000 realistic orders, and the 2 sample
# tickets to ~80 tickets. Same random seed every time, so everyone gets the same data.
#
#   python wismo/generate_data.py                 -> wismo/data/orders.csv + tickets.csv
#   python wismo/generate_data.py --orders 100000 --out /tmp/big   (for the speed test)
#
# One column is added to the given schema: shipped_at (when the courier picked it up).
# The "shipped more than 7 days ago" flag needs it; created_at alone can't tell us that.
# The 4 sample orders keep an empty shipped_at (the sample didn't have it).
import argparse, csv, os, random
from datetime import datetime, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
AS_OF = datetime(2026, 11, 27, 10, 0)    # the data is a snapshot taken at this moment
START = datetime(2026, 9, 1)

FIRST = ("Aarav Aditi Akash Ananya Arjun Diya Ishaan Kavya Kabir Meera Neha Nikhil Pooja Priya "
         "Rahul Riya Rohan Sanya Saurabh Shreya Siddharth Sneha Tanvi Varun Vihaan Zoya Farhan "
         "Harpreet Lakshmi Karthik Divya Manoj Swati Imran Gaurav Nandini Yash Anjali Dev Ira").split()
PINCODES = ["560034", "400050", "110017", "380015", "382481", "600020", "700019", "500081",
            "411001", "122002", "201301", "302001", "226010", "682016", "395007", "452001"]
COURIERS = {"Delhivery": "DL", "BlueDart": "BD", "Ekart": "EK", "XpressBees": "XB"}
ITEMS = {"Cold Brew 6-pack": 540, "Hazelnut Cold Brew 6-pack": 600, "Beans 250g": 399,
         "Instant Coffee": 249}
# What customers write depends on where their order is.
MESSAGES = {
    "packed": ["Why is my order still packed?", "Please cancel my order", "Order kab ship hoga?"],
    "shipped": ["where is my order??", "Order kab aayega?", "Tracking hasn't moved in 4 days",
                "It's been a week, still not delivered", "mera order kahan hai"],
    "delivered": ["Order shows delivered but I didn't get it", "Delivery boy never came",
                  "Order shows delivered, but nothing came"],
    "returned": ["I never got my coffee, refund please", "Why was my order returned?"],
}


def pick_status(age_days, rng):
    """Older orders are mostly delivered; new ones are packed or shipped. A few get stuck."""
    if age_days < 1.5:
        return rng.choices(["packed", "shipped"], [80, 20])[0]
    if age_days < 3:
        return rng.choices(["packed", "shipped"], [20, 80])[0]
    if age_days < 9:
        return rng.choices(["shipped", "delivered", "returned"], [50, 46, 4])[0]
    if age_days < 25:
        return rng.choices(["delivered", "returned", "shipped"], [85, 7, 8])[0]  # 8% stuck in transit
    return rng.choices(["delivered", "returned"], [93, 7])[0]  # after ~3 weeks a parcel is delivered or comes back


def make_orders(n, rng):
    rows = list(csv.DictReader(open(f"{HERE}/data/orders_sample.csv", encoding="utf-8")))
    for r in rows:
        r["shipped_at"] = ""
    # customers: the 3 sample ones plus new ones; some will order many times
    customers = {r["customer_phone"]: r["customer_name"] for r in rows}
    while len(customers) < max(10, n // 3):
        phone = f"9{rng.randint(100000000, 999999999)}"
        customers.setdefault(phone, f"{rng.choice(FIRST)} {rng.choice('ABCDGJKMNPRSTV')}")
    phones = list(customers)
    pincode_of = {p: rng.choice(PINCODES) for p in phones}
    pincode_of.update({r["customer_phone"]: r["pincode"] for r in rows})
    used_awbs = {r["awb"] for r in rows}

    for i in range(len(rows), n):
        phone = rng.choice(phones)
        created = START + timedelta(seconds=rng.randint(0, int((AS_OF - START).total_seconds())))
        status = pick_status((AS_OF - created).total_seconds() / 86400, rng)
        basket = rng.sample(list(ITEMS), rng.choice([1, 1, 1, 2]))
        qty = {name: rng.choice([1, 1, 2, 3]) for name in basket}
        courier = awb = shipped_at = ""
        if status != "packed":
            courier = rng.choice(list(COURIERS))
            while not awb or awb in used_awbs:
                awb = f"{COURIERS[courier]}{rng.randint(100000, 999999)}"
            used_awbs.add(awb)
            shipped = created + timedelta(hours=rng.randint(10, 48))
            shipped_at = min(shipped, AS_OF).isoformat(timespec="seconds")
        rows.append({
            "order_id": f"DB{10231 + i}", "customer_phone": phone, "customer_name": customers[phone],
            "created_at": created.isoformat(timespec="seconds"), "status": status,
            "courier": courier, "awb": awb, "pincode": pincode_of[phone],
            "items": "; ".join(f"{name} x{qty[name]}" for name in basket),
            "total": sum(ITEMS[name] * qty[name] for name in basket), "shipped_at": shipped_at})
    return rows


def make_tickets(orders, n, rng):
    rows = list(csv.DictReader(open(f"{HERE}/data/tickets_sample.csv", encoding="utf-8")))
    recent = [o for o in orders if o["created_at"] >= "2026-11-10"]
    for i in range(len(rows), n):
        order = rng.choice(recent)
        created = datetime.fromisoformat(order["created_at"]) + timedelta(hours=rng.randint(24, 240))
        created = min(created, AS_OF - timedelta(minutes=rng.randint(5, 600))).isoformat(timespec="seconds")
        # The message must fit the order the support tool will show: the customer's newest
        # order placed before the ticket (it may be newer than the one we picked).
        shown = max((o for o in orders if o["customer_phone"] == order["customer_phone"]
                     and o["created_at"] <= created), key=lambda o: o["created_at"])
        rows.append({"ticket_id": f"T{501 + i}", "customer_phone": order["customer_phone"],
                     "created_at": created,
                     "channel": rng.choice(["whatsapp", "whatsapp", "email", "instagram"]),
                     "message": rng.choice(MESSAGES[shown["status"]]),
                     "status": rng.choices(["open", "closed"], [60, 40])[0]})
    # a few customers who chase us more than once (for the "more than 1 open ticket" flag)
    for t in rng.sample(rows[2:], 8):
        follow = dict(t, ticket_id=f"T{501 + len(rows)}", status="open",
                      message="Any update??? This is my second message",
                      created_at=min(datetime.fromisoformat(t["created_at"]) + timedelta(minutes=90),
                                     AS_OF).isoformat(timespec="seconds"))
        t["status"] = "open"
        rows.append(follow)
    return rows


def write(path, rows, fields):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--orders", type=int, default=1000)
    ap.add_argument("--tickets", type=int, default=80)
    ap.add_argument("--out", default=f"{HERE}/data")
    args = ap.parse_args()
    rng = random.Random(42)
    orders = make_orders(args.orders, rng)
    tickets = make_tickets(orders, args.tickets, rng)
    os.makedirs(args.out, exist_ok=True)
    write(f"{args.out}/orders.csv", orders, list(orders[0]))
    write(f"{args.out}/tickets.csv", tickets, list(tickets[0]))
    print(f"wrote {len(orders)} orders and {len(tickets)} tickets to {args.out}")
