#!/usr/bin/env python3
"""Smoke test: insert KOT -> consolidate bill -> collect -> print DB rows."""
import os
import sys
from datetime import date

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from database.connection import get_conn
from database.fb_db import save_kot


def run():
    conn = get_conn()
    if not conn:
        print("get_conn() returned None")
        return
    cur = conn.cursor()

    # Ensure at least one menu item
    cur.execute("SELECT id FROM menu_items LIMIT 1")
    row = cur.fetchone()
    if row and row[0]:
        item_id = row[0]
    else:
        cur.execute("INSERT INTO menu_items (item_code, item_name, restaurant_rate) VALUES (?,?,?)", ('ITM-0001', 'Smoke Item', 100.0))
        item_id = cur.lastrowid
        conn.commit()

    header = (
        date.today().isoformat(),  # order_date
        'T-SMOKE',                 # table_no
        'SmokeGuest',              # guest_name
        'SmokeWaiter',             # waiter_name
        'Restaurant',              # order_type
        100.0,                     # total_amount
        0.0,                       # total_tax
        100.0,                     # grand_total
        1                          # taken_by
    )

    items = [{'id': item_id, 'qty': 1, 'rate': 100.0, 'amt': 100.0}]

    try:
        kid = save_kot(header, [{'id': item_id, 'qty': 1, 'rate': 100.0, 'amt': 100.0}])
        print("Saved KOT id:", kid)
    except Exception as e:
        print("Save failed:", e)
        return

    # Inspect pending order
    cur.execute("SELECT id, table_no, status, bill_id, grand_total FROM fb_orders WHERE id=?", (kid,))
    print("fb_orders row:", cur.fetchone())

    # Create bill similar to UI flow
    cur.execute("SELECT table_no FROM fb_orders WHERE id=?", (kid,))
    table = cur.fetchone()[0]

    cur.execute("INSERT INTO fb_bills (order_id, bill_date, table_no, sub_total, tax_amt, grand_total, status, created_by) VALUES (?,?,?,?,?,?, 'Open', ?)", (kid, date.today().isoformat(), table, 100.0, 0.0, 100.0, 1))
    bill_id = cur.lastrowid

    # Update orders to Billed
    cur.execute("UPDATE fb_orders SET bill_id=?, status='Billed' WHERE id=?", (bill_id, kid))

    # Insert bill items aggregated
    cur.execute("""
        INSERT INTO fb_bill_items (bill_id, item_name, qty, rate, amount)
        SELECT ?, mi.item_name, SUM(oi.quantity), oi.rate, SUM(oi.amount)
        FROM fb_order_items oi
        JOIN menu_items mi ON mi.id = oi.item_id
        WHERE oi.order_id IN (
            SELECT id FROM fb_orders WHERE bill_id = ?
        )
        GROUP BY mi.item_name, oi.rate
    """, (bill_id, bill_id))

    conn.commit()

    print("Bill Created:", bill_id)
    cur.execute("SELECT id, status, bill_id FROM fb_orders WHERE id=?", (kid,))
    print("fb_orders after bill:", cur.fetchone())
    cur.execute("SELECT id, status, grand_total FROM fb_bills WHERE id=?", (bill_id,))
    print("fb_bills row:", cur.fetchone())
    cur.execute("SELECT id, bill_id, item_name, qty, amount FROM fb_bill_items WHERE bill_id=?", (bill_id,))
    print("fb_bill_items:", cur.fetchall())

    # Simulate collection
    cur.execute("INSERT INTO fb_collections (bill_id, order_id, coll_date, coll_type, amount, created_by) VALUES (?,?,?,?,?,?)", (bill_id, kid, date.today().isoformat(), 'Cash', 100.0, 1))
    cur.execute("UPDATE fb_bills SET status='Paid' WHERE id=?", (bill_id,))
    conn.commit()

    cur.execute("SELECT id, status FROM fb_bills WHERE id=?", (bill_id,))
    print("fb_bills after collection:", cur.fetchone())
    cur.execute("SELECT id, bill_id, order_id, amount FROM fb_collections WHERE bill_id=?", (bill_id,))
    print("fb_collections:", cur.fetchall())


if __name__ == '__main__':
    run()
