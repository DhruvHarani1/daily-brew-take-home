# bench_search.py: is search still fast with 1 lakh (100,000) orders? Measure it, don't guess.
#   python wismo/bench_search.py
# Builds 100,000 orders in a temp folder, then times 1,000 phone and AWB lookups
# with the indexes, and again after dropping them (a full table scan each time).
import random, subprocess, sys, tempfile, time
import store

N = 100_000
tmp = tempfile.mkdtemp()
subprocess.run([sys.executable, f"{store.HERE}/generate_data.py", "--orders", str(N), "--out", tmp], check=True)
conn = store.load(tmp)
rows = conn.execute("SELECT customer_phone, awb FROM orders WHERE awb != ''").fetchall()
sample = random.Random(1).sample(rows, 1000)


def timed(label):
    start = time.perf_counter()
    for r in sample[:500]:
        store.search(conn, r["customer_phone"])
    for r in sample[500:]:
        store.search(conn, r["awb"])
    ms = (time.perf_counter() - start) / len(sample) * 1000
    print(f"{label}: {ms:.3f} ms per search (average of {len(sample)})")


print(f"{conn.execute('SELECT count(*) FROM orders').fetchone()[0]:,} orders loaded")
timed("with indexes   ")
conn.executescript("DROP INDEX idx_orders_phone; DROP INDEX idx_orders_awb;")
timed("without indexes")
