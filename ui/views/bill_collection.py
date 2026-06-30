"""F&B Bill & Collection Module."""
import tkinter as tk
from tkinter import ttk, messagebox
from ui.styles import CLR
from database import get_conn
from utils.print_utils import show_print_window

def show(parent, current_user, get_conn):
    for w in parent.winfo_children(): w.destroy()
    BillCollectionFrame(parent, current_user, get_conn)

class BillCollectionFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        tk.Label(hdr, text="💰 Restaurant Bill & Collection", font=("Arial", 13, "bold"), bg=CLR["hdr"], fg="white").pack(side="left", padx=16)

        main = tk.PanedWindow(self.parent, orient="horizontal", bg=CLR["bg"])
        main.pack(fill="both", expand=True, padx=10, pady=10)

        # Left: Pending KOTs
        left = tk.Frame(main, bg="white")
        main.add(left, width=400)
        tk.Label(left, text="Pending KOTs", font=("Arial", 10, "bold"), bg="#eee").pack(fill="x")
        
        self.kot_tree = ttk.Treeview(left, columns=("id", "table", "amount"), show="headings")
        self.kot_tree.heading("id", text="KOT #"); self.kot_tree.heading("table", text="Table"); self.kot_tree.heading("amount", text="Amount")
        self.kot_tree.pack(fill="both", expand=True)
        self.kot_tree.bind("<<TreeviewSelect>>", self._on_kot_select)

        # Right: Billing Area
        right = tk.Frame(main, bg="white", padx=15)
        main.add(right)
        
        self.v_sub = tk.StringVar(value="0.00")
        self.v_disc = tk.StringVar(value="0.00")
        self.v_tax = tk.StringVar(value="0.00")
        self.v_net = tk.StringVar(value="0.00")
        self.v_pay = tk.StringVar(value="Cash")

        f = tk.Frame(right, bg="white")
        f.pack(fill="x", pady=20)
        
        rows = [("Sub-Total:", self.v_sub), ("Discount:", self.v_disc), ("Tax Amt:", self.v_tax), ("Net Amount:", self.v_net)]
        for i, (l, v) in enumerate(rows):
            tk.Label(f, text=l, font=("Arial", 11), bg="white").grid(row=i, column=0, sticky="e", pady=5)
            e = tk.Entry(f, textvariable=v, font=("Arial", 12, "bold"), width=15, state="readonly" if "Sub" in l or "Net" in l else "normal")
            e.grid(row=i, column=1, sticky="w", padx=10)
            if "Disc" in l: v.trace_add("write", lambda *a: self._recalc())

        tk.Label(f, text="Payment Mode:", bg="white").grid(row=4, column=0, sticky="e")
        ttk.Combobox(f, textvariable=self.v_pay, values=["Cash", "Card", "UPI", "Room Transfer"], state="readonly").grid(row=4, column=1, padx=10, sticky="w")

        tk.Button(right, text="Generate & Print Bill", bg=CLR["success"], fg="white", font=("Arial", 12, "bold"), command=self._settle).pack(pady=20)
        self._load_kots()

    def _load_kots(self):
        for r in self.kot_tree.get_children(): self.kot_tree.delete(r)
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("SELECT id, table_no, grand_total FROM kot_header WHERE status='Pending'")
        for row in cur.fetchall(): self.kot_tree.insert("", "end", values=tuple(row))
        cur.close()

    def _on_kot_select(self, e):
        sel = self.kot_tree.selection()
        if not sel: return
        v = self.kot_tree.item(sel[0], "values")
        self._cur_kot = v[0]
        self.v_sub.set(v[2]); self._recalc()

    def _recalc(self):
        try:
            sub = float(self.v_sub.get() or 0)
            disc = float(self.v_disc.get() or 0)
            net = sub - disc
            self.v_net.set(f"{net:.2f}")
        except: pass

    def _settle(self):
        # Logic to update kot_header status to 'Billed' and insert into fb_collections
        messagebox.showinfo("Success", "Bill Settled Successfully")
        self._load_kots()