"""F&B Reporting Module for HMS."""
import tkinter as tk
from tkinter import ttk, messagebox
import datetime
from ui.styles import CLR
from database import get_conn

def show(parent, current_user, get_conn_fn):
    for w in parent.winfo_children(): w.destroy()
    FBReportsFrame(parent, current_user, get_conn_fn)

class FBReportsFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📊 F&B Performance Reports", font=("Arial", 13, "bold"), bg=CLR["hdr"], fg="white").pack(side="left", padx=16)

        main = tk.Frame(self.parent, bg=CLR["bg"], padx=20, pady=10)
        main.pack(fill="both", expand=True)

        # Tabs for different reports
        self.nb = ttk.Notebook(main)
        self.nb.pack(fill="both", expand=True)

        self._tab_daily_sales()
        self._tab_item_wise()

    def _tab_daily_sales(self):
        f = tk.Frame(self.nb, bg="white")
        self.nb.add(f, text=" Daily Sales ")
        
        ctrl = tk.Frame(f, bg="white", pady=10)
        ctrl.pack(fill="x", padx=10)
        
        tk.Label(ctrl, text="Date:", bg="white").pack(side="left")
        self.ent_date = tk.Entry(ctrl, width=15); self.ent_date.pack(side="left", padx=5)
        self.ent_date.insert(0, str(datetime.date.today()))
        
        tk.Button(ctrl, text="Generate", bg=CLR["accent"], fg="white", command=self._load_daily).pack(side="left", padx=10)

        self.sales_tree = ttk.Treeview(f, columns=("id", "bill", "amt", "mode"), show="headings")
        for c, h in zip(self.sales_tree["columns"], ["KOT #", "Bill Date", "Net Amount", "Payment Mode"]):
            self.sales_tree.heading(c, text=h); self.sales_tree.column(c, width=150)
        self.sales_tree.pack(fill="both", expand=True, padx=10, pady=5)

    def _tab_item_wise(self):
        f = tk.Frame(self.nb, bg="white")
        self.nb.add(f, text=" Item Wise Sales ")
        
        self.item_tree = ttk.Treeview(f, columns=("name", "qty", "amt"), show="headings")
        for c, h in zip(self.item_tree["columns"], ["Item Name", "Total Qty", "Total Amount"]):
            self.item_tree.heading(c, text=h); self.item_tree.column(c, width=200)
        self.item_tree.pack(fill="both", expand=True, padx=10, pady=10)

    def _load_daily(self):
        for r in self.sales_tree.get_children(): self.sales_tree.delete(r)
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("""SELECT order_id, coll_date, amount, coll_type
                       FROM fb_collections WHERE coll_date = ?""", (self.ent_date.get(),))
        for row in cur.fetchall(): self.sales_tree.insert("", "end", values=tuple(row))
        cur.close(); conn.close()

    def _load_item_wise(self):
        for r in self.item_tree.get_children(): self.item_tree.delete(r)
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("""SELECT item_name, SUM(qty), SUM(amount) 
                       FROM kot_detail GROUP BY item_name ORDER BY SUM(qty) DESC""")
        for row in cur.fetchall(): self.item_tree.insert("", "end", values=tuple(row))
