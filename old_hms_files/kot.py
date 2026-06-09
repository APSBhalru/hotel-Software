"""
kot.py  –  Hotel Management System
Kitchen Order Ticket (KOT) Complete Module
Flow: KOT → Food Bill → Collection → Journal Entry → Day Close
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date, datetime
import tempfile, os

CLR = {
    "hdr":     "#1B2A4A",
    "bg":      "#F4F6FA",
    "white":   "#FFFFFF",
    "dark":    "#2C3E50",
    "muted":   "#7F8FA6",
    "accent":  "#4A90D9",
    "success": "#27AE60",
    "danger":  "#E74C3C",
    "warning": "#F39C12",
    "border":  "#DDE3EE",
    "input":   "#FAFBFD",
    "green":   "#EAFAF1",
    "red":     "#FDEDEC",
    "yellow":  "#FEF9E7",
    "blue":    "#EBF5FB",
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    KOTFrame(parent, current_user, get_conn)


def get_hotel_info(get_conn):
    info = {"hotel_name": "My Hotel",
            "address": "", "phone": "",
            "gstin": ""}
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT key,value FROM hotel_info")
        for r in cur.fetchall():
            info[r[0]] = r[1]
        cur.close(); conn.close()
    except:
        pass
    return info


# ══════════════════════════════════════════════
#  Ensure accounting tables exist
# ══════════════════════════════════════════════
def ensure_account_tables(get_conn):
    conn = get_conn()
    if not conn:
        return
    try:
        cur = conn.cursor()

        # Chart of accounts
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            coa (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                code        TEXT UNIQUE NOT NULL,
                name        TEXT NOT NULL,
                type        TEXT NOT NULL,
                parent_id   INTEGER
                    REFERENCES coa(id),
                is_active   INTEGER DEFAULT 1
            )
        """)

        # Journal entries header
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            journal_entries (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                entry_date  TEXT NOT NULL,
                ref_type    TEXT,
                ref_id      INTEGER,
                narration   TEXT,
                created_by  INTEGER,
                created_at  TEXT DEFAULT
                    (CURRENT_TIMESTAMP)
            )
        """)

        # Journal entry lines
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            journal_lines (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                entry_id    INTEGER NOT NULL
                    REFERENCES
                    journal_entries(id),
                account_id  INTEGER NOT NULL
                    REFERENCES coa(id),
                debit       REAL DEFAULT 0,
                credit      REAL DEFAULT 0,
                narration   TEXT
            )
        """)

        # Debtors list (companies)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            debtors (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                name        TEXT UNIQUE NOT NULL,
                contact     TEXT,
                email       TEXT,
                address     TEXT,
                gstin       TEXT,
                credit_limit REAL DEFAULT 0,
                is_active   INTEGER DEFAULT 1
            )
        """)

        # Day close
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            day_close (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                close_date  TEXT UNIQUE NOT NULL,
                closed_by   INTEGER,
                closed_at   TEXT DEFAULT
                    (CURRENT_TIMESTAMP),
                remarks     TEXT
            )
        """)

        # Food bill collection
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            fb_collections (
                id          INTEGER PRIMARY KEY
                                AUTOINCREMENT,
                order_id    INTEGER NOT NULL
                    REFERENCES fb_orders(id),
                coll_date   TEXT DEFAULT
                    (CURRENT_DATE),
                coll_type   TEXT NOT NULL,
                amount      REAL NOT NULL,
                debtor_id   INTEGER
                    REFERENCES debtors(id),
                room_id     INTEGER
                    REFERENCES rooms(id),
                journal_id  INTEGER
                    REFERENCES
                    journal_entries(id),
                created_by  INTEGER,
                created_at  TEXT DEFAULT
                    (CURRENT_TIMESTAMP)
            )
        """)

        conn.commit()

        # Seed default COA
        cur.execute("SELECT COUNT(*) FROM coa")
        if cur.fetchone()[0] == 0:
            accounts = [
                ("1000","Cash Account",
                 "Asset"),
                ("1100","Debtors Control",
                 "Asset"),
                ("1200","Room Debtors",
                 "Asset"),
                ("2000","Food & Bev Income",
                 "Income"),
                ("2100","Room Rent Income",
                 "Income"),
                ("3000","Creditors",
                 "Liability"),
                ("4000","Salaries Expense",
                 "Expense"),
                ("4100","Utilities Expense",
                 "Expense"),
            ]
            cur.executemany(
                "INSERT INTO coa"
                " (code,name,type) VALUES"
                " (?,?,?)",
                accounts)
            conn.commit()

        cur.close(); conn.close()
    except Exception as e:
        print(f"Account tables error: {e}")


# ══════════════════════════════════════════════
#  Main KOT Frame
# ══════════════════════════════════════════════
class KOTFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = get_hotel_info(get_conn)
        ensure_account_tables(get_conn)
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent,
                       bg=CLR["hdr"],
                       height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr,
                 text="🍽️  KOT — Kitchen Order"
                      " Ticket",
                 font=("Arial", 13, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(side="left",
                        padx=16, pady=10)

        # Tab bar
        style = ttk.Style()
        style.configure(
            "KOT.TNotebook",
            background=CLR["bg"],
            borderwidth=0)
        style.configure(
            "KOT.TNotebook.Tab",
            padding=[14, 7],
            font=("Arial", 9, "bold"))
        style.map(
            "KOT.TNotebook.Tab",
            background=[("selected",
                         CLR["white"])],
            foreground=[("selected",
                         CLR["accent"])])

        self.nb = ttk.Notebook(
            self.parent,
            style="KOT.TNotebook")
        self.nb.pack(fill="both", expand=True)

        self._tab_kot()
        self._tab_food_bill()
        self._tab_collection()
        self._tab_day_close()

    # ══════════════════════════════════════════
    #  TAB 1 — KOT (New Order)
    # ══════════════════════════════════════════
    def _tab_kot(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="🍽️  New KOT")

        # Split: left=menu, right=order
        paned = tk.PanedWindow(
            outer,
            orient="horizontal",
            bg=CLR["bg"],
            sashwidth=5)
        paned.pack(fill="both", expand=True,
                   padx=8, pady=8)

        # ── LEFT: Menu ──────────────────────
        left = tk.Frame(paned, bg=CLR["white"],
                        highlightbackground=
                        CLR["border"],
                        highlightthickness=1)
        paned.add(left, minsize=380)

        # Order info bar
        info_bar = tk.Frame(left,
                            bg="#EBF3FB")
        info_bar.pack(fill="x",
                      padx=6, pady=6)

        tk.Label(info_bar,
                 text="Table/Room:",
                 font=("Arial", 9, "bold"),
                 bg="#EBF3FB",
                 fg=CLR["dark"]
                 ).pack(side="left", padx=6)

        self.kot_table_var = tk.StringVar()
        tk.Entry(info_bar,
                 textvariable=
                 self.kot_table_var,
                 font=("Arial", 10),
                 width=10,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=4, ipady=3)

        tk.Label(info_bar, text="Type:",
                 font=("Arial", 9, "bold"),
                 bg="#EBF3FB",
                 fg=CLR["dark"]
                 ).pack(side="left", padx=6)

        self.kot_type_var = tk.StringVar(
            value="Dine-in")
        ttk.Combobox(
            info_bar,
            textvariable=self.kot_type_var,
            values=["Dine-in",
                    "Room Service",
                    "Takeaway",
                    "Delivery"],
            state="readonly",
            font=("Arial", 9), width=11
        ).pack(side="left", padx=4)

        # Category tabs
        self.cat_frame = tk.Frame(
            left, bg=CLR["white"])
        self.cat_frame.pack(fill="x",
                            padx=6,
                            pady=(4, 2))

        self.active_cat = tk.StringVar(
            value="All")
        self._load_categories()

        # Search
        sf = tk.Frame(left, bg=CLR["white"])
        sf.pack(fill="x", padx=6, pady=2)
        tk.Label(sf, text="🔍",
                 bg=CLR["white"]
                 ).pack(side="left")
        self.menu_search = tk.StringVar()
        self.menu_search.trace("w",
            lambda *a: self._load_menu())
        tk.Entry(sf,
                 textvariable=
                 self.menu_search,
                 font=("Arial", 9),
                 width=22,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=4, fill="x",
                        expand=True)

        # Menu grid (scrollable)
        mc = tk.Canvas(left,
                       bg=CLR["white"],
                       highlightthickness=0)
        ms = ttk.Scrollbar(
            left, orient="vertical",
            command=mc.yview)
        mc.configure(yscrollcommand=ms.set)
        ms.pack(side="right", fill="y")
        mc.pack(fill="both", expand=True,
                padx=6, pady=4)

        self.menu_frame = tk.Frame(
            mc, bg=CLR["white"])
        mc_win = mc.create_window(
            (0, 0), window=self.menu_frame,
            anchor="nw")
        self.menu_frame.bind(
            "<Configure>",
            lambda e: mc.configure(
                scrollregion=
                mc.bbox("all")))
        mc.bind(
            "<Configure>",
            lambda e: mc.itemconfig(
                mc_win, width=e.width))

        self._load_menu()

        # ── RIGHT: KOT Bill ─────────────────
        right = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        paned.add(right, minsize=280)

        # KOT header
        tk.Label(right,
                 text="  🧾  KOT",
                 font=("Arial", 10, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x", ipady=5)

        self.kot_no_lbl = tk.Label(
            right,
            text="KOT# —",
            font=("Arial", 9),
            bg=CLR["white"],
            fg=CLR["muted"])
        self.kot_no_lbl.pack(
            anchor="w", padx=8, pady=2)

        # KOT items tree
        tf = tk.Frame(right, bg=CLR["white"])
        tf.pack(fill="both", expand=True,
                padx=4)

        cols   = ("item", "qty", "rate", "amt")
        hdrs   = ("Item", "Qty",
                  "Rate", "Amt")
        widths = (140, 40, 55, 60)

        s = ttk.Style()
        s.configure("KT.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24,
                    font=("Arial", 9))
        s.configure("KT.Treeview.Heading",
                    background="#2E4057",
                    foreground="white",
                    font=("Arial", 9, "bold"))

        self.kot_tree = ttk.Treeview(
            tf, columns=cols,
            show="headings",
            style="KT.Treeview",
            height=12)
        for c, h, w in zip(cols, hdrs,
                            widths):
            self.kot_tree.heading(c, text=h)
            self.kot_tree.column(
                c, width=w,
                anchor="w"
                if c == "item"
                else "center")

        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=self.kot_tree.yview)
        self.kot_tree.configure(
            yscrollcommand=vsb.set)
        self.kot_tree.pack(side="left",
                           fill="both",
                           expand=True)
        vsb.pack(side="right", fill="y")

        self.kot_tree.bind(
            "<Double-1>",
            self._remove_kot_item)

        # Totals
        tot_f = tk.Frame(
            right, bg="#F8F9FA",
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tot_f.pack(fill="x",
                   padx=4, pady=4)

        self.lbl_kot_sub = self._tot_row(
            tot_f, "Subtotal:", "₹0.00", 0)
        self.lbl_kot_cgst = self._tot_row(
            tot_f, "CGST 2.5%:", "₹0.00", 1)
        self.lbl_kot_sgst = self._tot_row(
            tot_f, "SGST 2.5%:", "₹0.00", 2)
        self.lbl_kot_total = self._tot_row(
            tot_f, "TOTAL:",
            "₹0.00", 3, bold=True)

        # Remarks
        rk = tk.Frame(right, bg=CLR["white"])
        rk.pack(fill="x", padx=4, pady=2)
        tk.Label(rk, text="Remarks:",
                 font=("Arial", 8, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(anchor="w")
        self.kot_remarks = tk.Entry(
            rk, font=("Arial", 9),
            bg=CLR["input"],
            relief="solid", bd=1)
        self.kot_remarks.pack(fill="x",
                               ipady=2)

        # KOT action buttons
        btn_bar = tk.Frame(
            right, bg="#E8EDF5",
            height=46)
        btn_bar.pack(fill="x",
                     side="bottom")
        btn_bar.pack_propagate(False)

        tk.Button(
            btn_bar,
            text="🖨️  Send to Kitchen",
            font=("Arial", 9, "bold"),
            bg=CLR["success"],
            fg="white",
            relief="flat", cursor="hand2",
            padx=12, pady=6,
            command=self._send_kot
        ).pack(side="right",
               padx=6, pady=6)

        tk.Button(
            btn_bar,
            text="🔄  Clear",
            font=("Arial", 9),
            bg=CLR["warning"],
            fg="white",
            relief="flat", cursor="hand2",
            padx=10, pady=6,
            command=self._clear_kot
        ).pack(side="right", pady=6)

        tk.Label(
            btn_bar,
            text="Item pe double-click = remove",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5",
            fg=CLR["muted"]
        ).pack(side="left", padx=8)

        # Internal KOT data
        self._kot_items = []
        self._new_kot_no()

    def _tot_row(self, parent, label, val,
                 row, bold=False):
        f = ("Arial", 9, "bold") \
            if bold else ("Arial", 9)
        tk.Label(parent, text=label,
                 font=f, bg="#F8F9FA",
                 fg=CLR["dark"], anchor="w"
                 ).grid(row=row, column=0,
                        sticky="w",
                        padx=8, pady=2)
        lbl = tk.Label(parent, text=val,
                       font=f, bg="#F8F9FA",
                       fg=CLR["success"]
                       if bold
                       else CLR["dark"],
                       anchor="e")
        lbl.grid(row=row, column=1,
                 sticky="e", padx=8, pady=2)
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)
        return lbl

    def _new_kot_no(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT MAX(id) FROM fb_orders")
            mx = cur.fetchone()[0]
            cur.close(); conn.close()
            next_no = (mx or 0) + 1
            self.kot_no_lbl.config(
                text=f"KOT# K-{next_no:04d}  "
                     f"│  {date.today()}")
        except:
            self.kot_no_lbl.config(
                text=f"KOT# K-NEW  "
                     f"│  {date.today()}")

    def _load_categories(self):
        for w in self.cat_frame.winfo_children():
            w.destroy()
        cats = ["All"]
        conn = self.get_conn()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT DISTINCT name "
                    "FROM menu_categories "
                    "ORDER BY name")
                cats += [r[0]
                         for r in
                         cur.fetchall()]
                cur.close(); conn.close()
            except:
                pass
        for cat in cats:
            bg = CLR["accent"] \
                if cat == \
                   self.active_cat.get() \
                else CLR["bg"]
            fg = "white" \
                if cat == \
                   self.active_cat.get() \
                else CLR["dark"]
            tk.Button(
                self.cat_frame,
                text=cat,
                font=("Arial", 8),
                bg=bg, fg=fg,
                relief="flat",
                cursor="hand2",
                padx=8, pady=4,
                command=lambda
                    c=cat: self._set_cat(c)
            ).pack(side="left",
                   padx=2, pady=2)

    def _set_cat(self, cat):
        self.active_cat.set(cat)
        self._load_categories()
        self._load_menu()

    def _load_menu(self):
        for w in \
                self.menu_frame.winfo_children():
            w.destroy()

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            sql = """
                SELECT mi.id, mi.item_name,
                       COALESCE(mi.price,0),
                       COALESCE(
                           mi.item_type,'Veg'),
                       COALESCE(mc.name,'')
                FROM menu_items mi
                LEFT JOIN menu_categories mc
                     ON mc.id=mi.category_id
                WHERE mi.available=TRUE
            """
            params = []
            cat = self.active_cat.get()
            if cat != "All":
                sql += " AND mc.name=%s"
                params.append(cat)
            search = self.menu_search.get()\
                .strip()
            if search:
                sql += (" AND LOWER"
                        "(mi.item_name)"
                        " LIKE %s")
                params.append(
                    f"%{search.lower()}%")
            sql += " ORDER BY mi.item_name"
            cur.execute(sql, params)
            items = cur.fetchall()
            cur.close(); conn.close()

            cols = 3
            for i, row in enumerate(items):
                # Safe unpack
                if len(row) < 5:
                    continue
                iid      = row[0]
                name     = str(row[1] or "")
                price    = float(row[2] or 0)
                itype    = str(row[3] or "Veg")
                cat_name = str(row[4] or "")

                r = i // cols
                c = i % cols
                color = CLR["green"] \
                    if itype == "Veg" \
                    else "#FDEDEC"
                dot = "🟢" \
                    if itype == "Veg" \
                    else "🔴"

                btn_f = tk.Frame(
                    self.menu_frame,
                    bg=color,
                    highlightbackground=
                    CLR["border"],
                    highlightthickness=1,
                    cursor="hand2",
                    width=115, height=64)
                btn_f.grid(row=r, column=c,
                           padx=3, pady=3,
                           sticky="nsew")
                btn_f.pack_propagate(False)
                self.menu_frame\
                    .columnconfigure(c,
                                     weight=1)

                tk.Label(
                    btn_f,
                    text=dot + " " +
                         name[:16],
                    font=("Arial", 8,
                          "bold"),
                    bg=color,
                    fg=CLR["dark"],
                    wraplength=110,
                    justify="center"
                ).pack(pady=(6, 0))

                tk.Label(
                    btn_f,
                    text=f"₹{price:.0f}",
                    font=("Arial", 9,
                          "bold"),
                    bg=color,
                    fg=CLR["accent"]
                ).pack()

                for w in [btn_f] + \
                         btn_f.winfo_children():
                    w.bind(
                        "<Button-1>",
                        lambda e,
                               n=name,
                               p=float(price):
                        self._add_item(n, p))

        except Exception as e:
            tk.Label(
                self.menu_frame,
                text=f"Error: {e}",
                bg=CLR["white"]
            ).pack()

    def _add_item(self, name, price):
        for item in self._kot_items:
            if item["name"] == name:
                item["qty"] += 1
                self._refresh_kot()
                return
        self._kot_items.append({
            "name": name,
            "qty":  1,
            "rate": price,
        })
        self._refresh_kot()

    def _remove_kot_item(self, event=None):
        sel = self.kot_tree.selection()
        if not sel:
            return
        idx = self.kot_tree.index(sel[0])
        if 0 <= idx < len(self._kot_items):
            self._kot_items.pop(idx)
            self._refresh_kot()

    def _refresh_kot(self):
        for r in self.kot_tree.get_children():
            self.kot_tree.delete(r)
        sub = 0.0
        for item in self._kot_items:
            amt = item["qty"] * item["rate"]
            sub += amt
            self.kot_tree.insert(
                "", "end", values=(
                    item["name"],
                    item["qty"],
                    f"₹{item['rate']:.2f}",
                    f"₹{amt:.2f}"))
        sgst = round(sub * 0.025, 2)
        total = round(sub + cgst + sgst, 2)

        self.lbl_kot_sub.config(
            text=f"₹{sub:.2f}")
        self.lbl_kot_cgst.config(
            text=f"₹{cgst:.2f}")
        self.lbl_kot_sgst.config(
            text=f"₹{sgst:.2f}")
        self.lbl_kot_total.config(
            text=f"₹{total:.2f}")

    def _send_kot(self):
        if not self._kot_items:
            messagebox.showwarning(
                "Empty KOT",
                "Menu se items select karein!")
            return
        table = self.kot_table_var.get()\
            .strip()
        if not table:
            messagebox.showwarning(
                "Table/Room",
                "Table ya Room number likhein!")
            return
        sub = sum(
            i["qty"] * i["rate"]
            for i in self._kot_items)
        cgst = round(sub * 0.025, 2)
        sgst = round(sub * 0.025, 2)
        total = round(sub + cgst + sgst, 2)

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO fb_orders
                    (table_no, order_type,
                     status, total_amount,
                     posted_to_folio,
                     taken_by,
                     order_date)
                VALUES (%s,%s,
                        'Pending',%s,
                        FALSE,%s,
                        CURRENT_TIMESTAMP)
                RETURNING id
            """, (table,
                  self.kot_type_var.get(),
                  total,
                  self.user["id"]))
            order_id = cur.fetchone()[0]

            for item in self._kot_items:
                # Get menu item id
                cur.execute(
                    "SELECT id FROM menu_items"
                    " WHERE item_name=%s",
                    (item["name"],))
                row = cur.fetchone()
                if not row:
                    continue
                item_id = row[0]
                amt = item["qty"]*item["rate"]
                cur.execute("""
                    INSERT INTO fb_order_items
                        (order_id, item_id,
                         quantity, rate,
                         amount)
                    VALUES (%s,%s,%s,%s,%s)
                """, (order_id, item_id,
                      item["qty"],
                      item["rate"], amt))

            conn.commit()
            cur.close(); conn.close()

            # Print KOT
            self._print_kot_slip(
                order_id, table,
                self.kot_type_var.get(),
                total)

            messagebox.showinfo(
                "✅ KOT Sent!",
                f"KOT# K-{order_id:04d}\n"
                f"Table: {table}\n"
                f"Items: {len(self._kot_items)}"
                f"\nTotal: ₹{total:.2f}\n\n"
                f"Kitchen ko bhej diya!")

            self._clear_kot()
            # Refresh food bill tab
            self._load_food_orders()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _clear_kot(self):
        self._kot_items = []
        self._refresh_kot()
        self.kot_table_var.set("")
        self.kot_remarks.delete(0, tk.END)
        self._new_kot_no()

    def _print_kot_slip(self, order_id,
                         table, otype,
                         total):
        W = 32
        lines = []
        lines.append("=" * W)
        lines.append("KITCHEN ORDER TICKET")
        lines.append(
            self.hotel.get(
                "hotel_name", "Hotel")
            .center(W))
        lines.append("=" * W)
        lines.append(
            f"KOT# : K-{order_id:04d}")
        lines.append(
            f"Date : {date.today()}")
        lines.append(
            f"Time : "
            f"{datetime.now().strftime('%H:%M')}")
        lines.append(
            f"Table: {table}")
        lines.append(
            f"Type : {otype}")
        lines.append("-" * W)
        lines.append(
            f"{'Item':<18}"
            f"{'Qty':>4}"
            f"{'Amt':>8}")
        lines.append("-" * W)
        for item in self._kot_items:
            amt = item["qty"] * item["rate"]
            nm = item["name"][:17]
            lines.append(
                f"{nm:<18}"
                f"{item['qty']:>4}"
                f"{amt:>8.2f}")
        lines.append("=" * W)
        lines.append(
            f"{'TOTAL':>22}:{total:>8.2f}")
        lines.append("=" * W)
        lines.append(
            "** FOR KITCHEN USE ONLY **")

        text = "\n".join(lines)
        _print_text(text,
                    f"KOT K-{order_id:04d}",
                    self.parent)

    # ══════════════════════════════════════════
    #  TAB 2 — Food Bill
    # ══════════════════════════════════════════
    def _tab_food_bill(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="🧾  Food Bill")

        # Filter
        ff = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=10,
                pady=(8, 4))

        self.fb_status_filter = tk.StringVar(
            value="All")
        for val, lbl in [
                ("All",      "All"),
                ("Pending",  "⏳ Pending"),
                ("Served",   "✅ Served"),
                ("Billed",   "🧾 Billed"),
                ("Cancelled","❌ Cancelled")]:
            tk.Radiobutton(
                ff, text=lbl,
                variable=self.fb_status_filter,
                value=val,
                font=("Arial", 9),
                bg=CLR["white"],
                fg=CLR["dark"],
                activebackground=CLR["white"],
                cursor="hand2",
                command=self._load_food_orders
            ).pack(side="left", padx=8,
                   pady=7)

        tk.Button(ff, text="🔄 Refresh",
                  font=("Arial", 9),
                  bg=CLR["accent"],
                  fg="white",
                  relief="flat",
                  cursor="hand2",
                  padx=10, pady=3,
                  command=self._load_food_orders
                  ).pack(side="right",
                         padx=8, pady=6)

        # Summary
        sb = tk.Frame(outer, bg="#EBF3FB",
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        sb.pack(fill="x", padx=10,
                pady=(0, 4))

        self.lbl_fb_pend = tk.Label(
            sb, text="⏳ Pending: 0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["warning"],
            padx=14, pady=5)
        self.lbl_fb_pend.pack(side="left")

        self.lbl_fb_served = tk.Label(
            sb, text="✅ Served: 0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["success"],
            padx=14, pady=5)
        self.lbl_fb_served.pack(side="left")

        self.lbl_fb_total = tk.Label(
            sb, text="Total: ₹0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["accent"],
            padx=14, pady=5)
        self.lbl_fb_total.pack(side="left")

        # Two panel layout
        paned = tk.PanedWindow(
            outer,
            orient="horizontal",
            bg=CLR["bg"],
            sashwidth=5)
        paned.pack(fill="both", expand=True,
                   padx=8, pady=(0, 4))

        # Left: orders list
        lf = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        paned.add(lf, minsize=420)

        tk.Label(lf,
                 text="  Orders List",
                 font=("Arial", 9, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x", ipady=4)

        cols   = ("id", "time", "table",
                  "type", "total", "status")
        hdrs   = ("KOT#", "Time",
                  "Table/Room",
                  "Type",
                  "Total ₹", "Status")
        widths = (70, 100, 100, 90, 85, 80)

        s = ttk.Style()
        s.configure("FB2.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24,
                    font=("Arial", 9))
        s.configure("FB2.Treeview.Heading",
                    background="#2E4057",
                    foreground="white",
                    font=("Arial", 9, "bold"))
        s.map("FB2.Treeview",
              background=[("selected",
                           "#D6EAF8")],
              foreground=[("selected",
                           CLR["dark"])])

        self.fb_tree = ttk.Treeview(
            lf, columns=cols,
            show="headings",
            style="FB2.Treeview")
        for c, h, w in zip(cols, hdrs,
                            widths):
            self.fb_tree.heading(c, text=h)
            self.fb_tree.column(
                c, width=w,
                anchor="center")

        self.fb_tree.tag_configure(
            "Pending",
            background=CLR["yellow"],
            foreground="#7D6608")
        self.fb_tree.tag_configure(
            "Served",
            background=CLR["green"],
            foreground="#1E8449")
        self.fb_tree.tag_configure(
            "Billed",
            background=CLR["blue"],
            foreground="#1A5276")
        self.fb_tree.tag_configure(
            "Cancelled",
            background=CLR["red"],
            foreground="#922B21")

        vsb = ttk.Scrollbar(
            lf, orient="vertical",
            command=self.fb_tree.yview)
        self.fb_tree.configure(
            yscrollcommand=vsb.set)
        self.fb_tree.pack(
            side="left", fill="both",
            expand=True)
        vsb.pack(side="right", fill="y")

        self.fb_tree.bind(
            "<<TreeviewSelect>>",
            self._on_fb_select)

        # Right: items + actions
        right = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        paned.add(right, minsize=260)

        tk.Label(right,
                 text="  Order Items",
                 font=("Arial", 9, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x", ipady=4)

        s2 = ttk.Style()
        s2.configure("FI.Treeview",
                     background=CLR["white"],
                     fieldbackground=
                     CLR["white"],
                     rowheight=22,
                     font=("Arial", 9))
        s2.configure("FI.Treeview.Heading",
                     background="#2E4057",
                     foreground="white",
                     font=("Arial", 9, "bold"))

        self.fi_tree = ttk.Treeview(
            right,
            columns=("item", "qty",
                     "rate", "amt"),
            show="headings",
            style="FI.Treeview",
            height=8)
        for c, h, w in zip(
                ("item", "qty",
                 "rate", "amt"),
                ("Item", "Qty",
                 "Rate", "Amt"),
                (140, 40, 60, 60)):
            self.fi_tree.heading(c, text=h)
            self.fi_tree.column(
                c, width=w,
                anchor="w"
                if c == "item"
                else "center")
        self.fi_tree.pack(
            fill="x", padx=4, pady=4)

        # Bill summary
        bf = tk.Frame(right, bg="#F8F9FA",
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        bf.pack(fill="x", padx=4)
        self.lbl_bi_sub  = self._tot_row2(
            bf, "Subtotal:", "₹0", 0)
        self.lbl_bi_cgst = self._tot_row2(
            bf, "CGST 2.5%:", "₹0", 1)
        self.lbl_bi_sgst = self._tot_row2(
            bf, "SGST 2.5%:", "₹0", 2)
        self.lbl_bi_tot  = self._tot_row2(
            bf, "TOTAL:", "₹0", 3,
            bold=True)

        # Action buttons
        ab = tk.Frame(right, bg=CLR["bg"])
        ab.pack(fill="x", padx=4, pady=4)

        tk.Button(
            ab, text="✅  Mark Served",
            font=("Arial", 9, "bold"),
            bg=CLR["success"], fg="white",
            relief="flat", cursor="hand2",
            pady=5,
            command=self._mark_served
        ).pack(fill="x", pady=1)

        tk.Button(
            ab, text="💰  Collect Payment",
            font=("Arial", 9, "bold"),
            bg=CLR["accent"], fg="white",
            relief="flat", cursor="hand2",
            pady=5,
            command=self._open_collection
        ).pack(fill="x", pady=1)

        tk.Button(
            ab, text="🖨️  Print Bill",
            font=("Arial", 9),
            bg="#8E44AD", fg="white",
            relief="flat", cursor="hand2",
            pady=5,
            command=self._print_food_bill
        ).pack(fill="x", pady=1)

        tk.Button(
            ab, text="❌  Cancel Order",
            font=("Arial", 9),
            bg=CLR["danger"], fg="white",
            relief="flat", cursor="hand2",
            pady=5,
            command=self._cancel_order
        ).pack(fill="x", pady=1)

        self._load_food_orders()

    def _tot_row2(self, parent, label,
                  val, row, bold=False):
        f = ("Arial", 9, "bold") \
            if bold else ("Arial", 9)
        tk.Label(parent, text=label,
                 font=f, bg="#F8F9FA",
                 fg=CLR["dark"],
                 anchor="w"
                 ).grid(row=row, column=0,
                        sticky="w",
                        padx=6, pady=1)
        lbl = tk.Label(parent, text=val,
                       font=f,
                       bg="#F8F9FA",
                       fg=CLR["success"]
                       if bold
                       else CLR["dark"],
                       anchor="e")
        lbl.grid(row=row, column=1,
                 sticky="e",
                 padx=6, pady=1)
        parent.columnconfigure(0, weight=1)
        parent.columnconfigure(1, weight=1)
        return lbl

    def _load_food_orders(self):
        for r in self.fb_tree.get_children():
            self.fb_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            f = self.fb_status_filter.get()
            sql = """
                SELECT o.id,
                    TO_CHAR(o.order_date, 'HH24:MI'),
                    COALESCE(o.table_no,
                     'Rm-'||
                     CAST(o.room_id
                          AS TEXT),
                     'T/A'),
                    o.order_type,
                    o.total_amount,
                    o.status
                FROM fb_orders o
                WHERE DATE(o.order_date)
                      = CURRENT_DATE
            """
            params = []
            if f != "All":
                sql += " AND o.status=%s"
                params.append(f)
            sql += " ORDER BY o.id DESC"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            pend = serv = 0
            tot  = 0.0
            for row in rows:
                st = row[5]
                self.fb_tree.insert(
                    "", "end",
                    values=row,
                    tags=(st,))
                if st == "Pending":
                    pend += 1
                elif st == "Served":
                    serv += 1
                try:
                    tot += float(
                        row[4] or 0)
                except:
                    pass

            self.lbl_fb_pend.config(
                text=f"⏳ Pending: {pend}")
            self.lbl_fb_served.config(
                text=f"✅ Served: {serv}")
            self.lbl_fb_total.config(
                text=f"Total: ₹{tot:,.0f}")

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _on_fb_select(self, event=None):
        sel = self.fb_tree.selection()
        if not sel:
            return
        vals = self.fb_tree.item(
            sel[0], "values")
        order_id = vals[0]
        if not order_id:
            return
        self._load_order_items(order_id)

    def _load_order_items(self, order_id):
        for r in self.fi_tree.get_children():
            self.fi_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT mi.item_name,
                       oi.quantity,
                       oi.rate,
                       oi.amount
                FROM fb_order_items oi
                JOIN menu_items mi
                     ON mi.id=oi.item_id
                WHERE oi.order_id=%s
            """, (order_id,))
            items = cur.fetchall()
            cur.close(); conn.close()

            sub = 0.0
            for item in items:
                self.fi_tree.insert(
                    "", "end",
                    values=item)
                sub += float(
                    item[3] or 0)

            cgst = round(sub * 0.025, 2)
            sgst = round(sub * 0.025, 2)
            tot  = round(
                sub + cgst + sgst, 2)

            self.lbl_bi_sub.config(
                text=f"₹{sub:.2f}")
            self.lbl_bi_cgst.config(
                text=f"₹{cgst:.2f}")
            self.lbl_bi_sgst.config(
                text=f"₹{sgst:.2f}")
            self.lbl_bi_tot.config(
                text=f"₹{tot:.2f}")

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _get_selected_order(self):
        sel = self.fb_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select",
                "Pehle ek order"
                " select karein")
            return None
        vals = self.fb_tree.item(
            sel[0], "values")
        # Check enough columns
        if not vals or len(vals) < 6:
            messagebox.showwarning(
                "Select",
                "Valid order select karein")
            return None
        # Check not empty row
        if (not vals[0]
                or str(vals[0]).strip() == ""
                or str(vals[0]) == "—"):
            messagebox.showwarning(
                "Select",
                "Valid order select karein")
            return None
        return vals

    def _mark_served(self):
        vals = self._get_selected_order()
        if not vals:
            return
        oid    = vals[0]
        status = vals[5]
        if status in ("Billed", "Cancelled"):
            messagebox.showinfo(
                "Info",
                f"Order {status} hai — "
                f"change nahi ho sakta!")
            return
        if not messagebox.askyesno(
                "Confirm",
                f"KOT# K-{oid:>04} ko\n"
                f"'Served' mark karein?"):
            return
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE fb_orders "
                "SET status='Served' "
                "WHERE id=%s",
                (oid,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo(
                "✅ Done",
                f"KOT# K-{oid:>04} → Served!")
            self._load_food_orders()
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _cancel_order(self):
        vals = self._get_selected_order()
        if not vals:
            return
        oid    = vals[0]
        status = vals[5]
        if status == "Billed":
            messagebox.showinfo(
                "Info",
                "Billed order cancel "
                "nahi ho sakta!")
            return
        if not messagebox.askyesno(
                "⚠️ Cancel Order",
                f"KOT# K-{oid:>04} cancel "
                f"karein?\nYeh undo nahi hoga!",
                icon="warning"):
            return
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE fb_orders "
                "SET status='Cancelled' "
                "WHERE id=%s",
                (oid,))
            conn.commit()
            cur.close(); conn.close()
            self._load_food_orders()
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _open_collection(self):
        vals = self._get_selected_order()
        if not vals:
            return

        try:
            oid    = int(vals[0])
            table  = str(vals[2])
            total  = float(
                str(vals[4]).replace(
                    ",","").replace(
                    "₹","") or 0)
            status = str(vals[5])
        except (IndexError, ValueError) as e:
            messagebox.showwarning(
                "Error",
                f"Order data error: {e}\n"
                "Dobara select karein")
            return

        if status == "Billed":
            messagebox.showinfo(
                "Already Collected",
                "Is order ka payment"
                " pehle se collect"
                " ho chuka hai!")
            return
        if status == "Cancelled":
            messagebox.showinfo(
                "Cancelled",
                "Cancelled order ka"
                " payment nahi ho"
                " sakta!")
            return
        if status == "Pending":
            if not messagebox.askyesno(
                    "⚠️ Warning",
                    "Order abhi 'Pending'"
                    " hai.\nKitchen ne serve"
                    " nahi kiya.\n\n"
                    "Phir bhi collect"
                    " karein?"):
                return

        CollectionWindow(
            self.parent,
            self.user,
            self.get_conn,
            self.hotel,
            order_id=oid,
            table=table,
            total=total,
            on_done=self._load_food_orders)

    def _print_food_bill(self):
        vals = self._get_selected_order()
        if not vals:
            return
        oid = vals[0]
        self._generate_food_bill(oid)

    def _generate_food_bill(self, order_id):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT o.id, o.order_date,
                       COALESCE(o.table_no,
                        'Room-'||
                        CAST(o.room_id
                             AS TEXT)),
                       o.order_type,
                       o.total_amount,
                       o.status
                FROM fb_orders o
                WHERE o.id=%s
            """, (order_id,))
            order = cur.fetchone()

            cur.execute("""
                SELECT mi.item_name,
                       oi.quantity,
                       oi.rate,
                       oi.amount
                FROM fb_order_items oi
                JOIN menu_items mi
                     ON mi.id=oi.item_id
                WHERE oi.order_id=%s
            """, (order_id,))
            items = cur.fetchall()
            cur.close(); conn.close()

            h = self.hotel
            W = 42
            sub  = float(order[4] or 0)
            cgst = round(sub*0.025, 2)
            sgst = round(sub*0.025, 2)
            tot  = round(sub+cgst+sgst, 2)

            lines = []
            lines.append("=" * W)
            lines.append(
                h.get("hotel_name",
                      "Hotel").center(W))
            lines.append(
                h.get("address",
                      "").center(W))
            if h.get("phone"):
                lines.append(
                    f"Ph: {h['phone']}"
                    .center(W))
            if h.get("gstin"):
                lines.append(
                    f"GSTIN: {h['gstin']}"
                    .center(W))
            lines.append("=" * W)
            lines.append(
                "FOOD BILL".center(W))
            lines.append("-" * W)
            lines.append(
                f"Bill # : FB-"
                f"{order_id:04d}")
            lines.append(
                f"Date   : "
                f"{str(order[1])[:16]}")
            lines.append(
                f"Table  : {order[2]}")
            lines.append(
                f"Type   : {order[3]}")
            lines.append("-" * W)
            lines.append(
                f"{'Item':<22}"
                f"{'Qty':>4}"
                f"{'Rate':>7}"
                f"{'Amt':>7}")
            lines.append("-" * W)
            for item in items:
                nm = str(item[0])[:20]
                lines.append(
                    f"{nm:<22}"
                    f"{item[1]:>4}"
                    f"{float(item[2]):>7.2f}"
                    f"{float(item[3]):>7.2f}")
            lines.append("-" * W)
            lines.append(
                f"{'Subtotal':<32}"
                f"{sub:>8.2f}")
            lines.append(
                f"{'CGST @ 2.5%':<32}"
                f"{cgst:>8.2f}")
            lines.append(
                f"{'SGST @ 2.5%':<32}"
                f"{sgst:>8.2f}")
            lines.append("=" * W)
            lines.append(
                f"{'GRAND TOTAL':<32}"
                f"{tot:>8.2f}")
            lines.append("=" * W)
            lines.append(
                "Thank you!".center(W))

            _print_text(
                "\n".join(lines),
                f"Food Bill FB-{order_id:04d}",
                self.parent)

        except Exception as e:
            messagebox.showerror(
                "Error", str(e))

    # ══════════════════════════════════════════
    #  TAB 3 — Day Close
    # ══════════════════════════════════════════
    def _tab_day_close(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="🌙  Day Close")

        tk.Label(outer,
                 text="  🌙  Day Close",
                 font=("Arial", 11, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x",
                        padx=12,
                        ipady=6,
                        pady=(8, 0))

        # Pending check
        check_f = tk.Frame(
            outer, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        check_f.pack(fill="x",
                     padx=12, pady=8)

        tk.Label(check_f,
                 text="Pre-Close Checks",
                 font=("Arial", 10, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(anchor="w",
                        padx=12,
                        pady=(8, 4))

        self.lbl_pend_check = tk.Label(
            check_f,
            text="Checking...",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_pend_check.pack(
            anchor="w", padx=20, pady=4)

        self.lbl_served_check = tk.Label(
            check_f,
            text="Checking...",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_served_check.pack(
            anchor="w", padx=20, pady=4)

        self.lbl_unbilled = tk.Label(
            check_f,
            text="Checking...",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_unbilled.pack(
            anchor="w", padx=20,
            pady=(4, 10))

        tk.Button(check_f,
                  text="🔍 Run Check",
                  font=("Arial", 9),
                  bg=CLR["accent"],
                  fg="white",
                  relief="flat",
                  cursor="hand2",
                  padx=12, pady=4,
                  command=self._run_checks
                  ).pack(anchor="w",
                         padx=12,
                         pady=(0, 10))

        # Day summary
        sum_f = tk.Frame(
            outer, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        sum_f.pack(fill="x",
                   padx=12, pady=(0, 8))

        tk.Label(sum_f,
                 text="Today's Summary",
                 font=("Arial", 10, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(anchor="w",
                        padx=12,
                        pady=(8, 4))

        self.lbl_day_orders = tk.Label(
            sum_f, text="Orders: —",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_day_orders.pack(
            anchor="w", padx=20)

        self.lbl_day_col = tk.Label(
            sum_f,
            text="Collections: —",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_day_col.pack(
            anchor="w", padx=20)

        self.lbl_day_cash = tk.Label(
            sum_f, text="Cash: ₹—",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_day_cash.pack(
            anchor="w", padx=20)

        self.lbl_day_credit = tk.Label(
            sum_f, text="Credit: ₹—",
            font=("Arial", 10),
            bg=CLR["white"],
            fg=CLR["dark"])
        self.lbl_day_credit.pack(
            anchor="w", padx=20,
            pady=(0, 10))

        # Remarks
        rk_f = tk.Frame(outer, bg=CLR["bg"])
        rk_f.pack(fill="x", padx=12)
        tk.Label(rk_f, text="Remarks:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["bg"],
                 fg=CLR["dark"]
                 ).pack(anchor="w")
        self.dc_remarks = tk.Entry(
            rk_f, font=("Arial", 10),
            bg=CLR["input"],
            relief="solid", bd=1)
        self.dc_remarks.pack(fill="x",
                             ipady=4)

        # Bottom bar
        btn_bar = tk.Frame(
            outer, bg="#E8EDF5",
            height=46)
        btn_bar.pack(side="bottom",
                     fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(
            btn_bar,
            text="🌙  Close Day",
            font=("Arial", 10, "bold"),
            bg=CLR["danger"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=18, pady=6,
            command=self._close_day
        ).pack(side="right",
               padx=8, pady=6)

        tk.Button(
            btn_bar,
            text="🔍  Refresh",
            font=("Arial", 9),
            bg=CLR["accent"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._run_checks
        ).pack(side="right", pady=6)

        tk.Label(
            btn_bar,
            text="Pending KOT hone par "
                 "day close nahi hoga!",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5",
            fg=CLR["muted"]
        ).pack(side="left", padx=10)

        self._run_checks()

    def _run_checks(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Pending KOTs
            cur.execute("""
                SELECT COUNT(*) FROM fb_orders
                WHERE status='Pending'
                  AND DATE(order_date)
                      =CURRENT_DATE
            """)
            pend = cur.fetchone()[0]

            # Served (not billed)
            cur.execute("""
                SELECT COUNT(*) FROM fb_orders
                WHERE status='Served'
                  AND posted_to_folio=FALSE
                  AND DATE(order_date)
                      =CURRENT_DATE
            """)
            serv = cur.fetchone()[0]

            # Unbilled collections
            cur.execute("""
                SELECT COUNT(*) FROM fb_orders
                WHERE status NOT IN
                      ('Billed','Cancelled')
                  AND DATE(order_date)
                      =CURRENT_DATE
            """)
            unbilled = cur.fetchone()[0]

            # Today summary
            cur.execute("""
                SELECT COUNT(*),
                       SUM(total_amount)
                FROM fb_orders
                WHERE DATE(order_date)
                      =CURRENT_DATE
            """)
            r = cur.fetchone()
            tot_orders = r[0] or 0
            tot_amt    = float(r[1] or 0)

            cur.execute("""
                SELECT
                    SUM(CASE WHEN coll_type=
                             'Cash'
                             THEN amount
                             ELSE 0 END),
                    SUM(CASE WHEN coll_type
                             !='Cash'
                             THEN amount
                             ELSE 0 END)
                FROM fb_collections
                WHERE DATE(coll_date)
                      =CURRENT_DATE
            """)
            cr = cur.fetchone()
            cash   = float(cr[0] or 0)
            credit = float(cr[1] or 0)

            cur.close(); conn.close()

            # Update labels
            if pend > 0:
                self.lbl_pend_check.config(
                    text=f"  ❌  {pend} "
                         f"Pending KOT(s) "
                         f"hain — Pehle "
                         f"Serve karein!",
                    fg=CLR["danger"])
            else:
                self.lbl_pend_check.config(
                    text="  ✅  Koi Pending "
                         "KOT nahi",
                    fg=CLR["success"])

            if serv > 0:
                self.lbl_served_check.config(
                    text=f"  ⚠️  {serv} "
                         f"Served KOT(s) "
                         f"ka payment "
                         f"pending hai!",
                    fg=CLR["warning"])
            else:
                self.lbl_served_check.config(
                    text="  ✅  Sab served "
                         "orders billed hain",
                    fg=CLR["success"])

            if unbilled > 0:
                self.lbl_unbilled.config(
                    text=f"  ⚠️  {unbilled} "
                         f"orders abhi "
                         f"billed nahi hain",
                    fg=CLR["warning"])
            else:
                self.lbl_unbilled.config(
                    text="  ✅  Sab orders "
                         "settle hain",
                    fg=CLR["success"])

            self.lbl_day_orders.config(
                text=f"  Orders: "
                     f"{tot_orders}  "
                     f"(₹{tot_amt:,.2f})")
            self.lbl_day_cash.config(
                text=f"  Cash: "
                     f"₹{cash:,.2f}")
            self.lbl_day_credit.config(
                text=f"  Credit/Room/Co: "
                     f"₹{credit:,.2f}")
            self.lbl_day_col.config(
                text=f"  Collections: "
                     f"₹{cash+credit:,.2f}")

            return pend

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))
            return 99

    def _close_day(self):
        pend = self._run_checks()
        if pend is None:
            return
        if pend > 0:
            messagebox.showerror(
                "❌  Cannot Close Day",
                f"{pend} Pending KOT(s) hain!\n\n"
                f"Jab tak sab KOT Serve ya\n"
                f"Cancel na hon, Day Close\n"
                f"nahi ho sakta!\n\n"
                f"Food Bill tab mein jao\n"
                f"aur KOT serve karo.")
            return

        today = str(date.today())
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id FROM day_close "
                "WHERE close_date=%s",
                (today,))
            if cur.fetchone():
                messagebox.showinfo(
                    "Already Closed",
                    f"{today} pehle se "
                    f"close ho chuka hai!")
                cur.close(); conn.close()
                return
            cur.close(); conn.close()
        except:
            pass

        if not messagebox.askyesno(
                "🌙 Confirm Day Close",
                f"Date: {today}\n\n"
                f"Aaj ka din close karna "
                f"chahte hain?\n"
                f"Yeh action undo nahi hogi!",
                icon="warning"):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO day_close
                    (close_date, closed_by,
                     remarks)
                VALUES (%s,%s,%s)
            """, (today,
                  self.user["id"],
                  self.dc_remarks.get()))
            conn.commit()
            cur.close(); conn.close()

            messagebox.showinfo(
                "✅ Day Closed!",
                f"Date {today}\n"
                f"Successfully closed!\n\n"
                f"Good Night! 🌙")
            self._run_checks()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    # Collection tab placeholder
    def _tab_collection(self):
        pass


# ══════════════════════════════════════════════
#  Collection Window
# ══════════════════════════════════════════════
def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("480x600")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()-480)//2
    y = (win.winfo_screenheight()-600)//2
    win.geometry(f"480x600+{x}+{y}")
    win.bind("<Escape>",
             lambda e: win.destroy())

    tk.Label(win,
             text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["hdr"],
             fg="white"
             ).pack(fill="x", ipady=8)

    txt = tk.Text(
        win,
        font=("Courier New", 9),
        bg="#FFFFF0",
        fg="#111",
        relief="flat",
        padx=10, pady=8)
    txt.pack(fill="both", expand=True,
             padx=6, pady=6)
    txt.insert("1.0", text)
    txt.config(state="disabled")

    bf = tk.Frame(win, bg="#E8EDF5",
                  height=46)
    bf.pack(fill="x", side="bottom")
    bf.pack_propagate(False)

    def do_print():
        try:
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt",
                delete=False,
                encoding="utf-8")
            tmp.write(text)
            path = tmp.name
            tmp.close()
            import platform, subprocess
            if platform.system() == "Windows":
                subprocess.run(
                    ["notepad.exe",
                     "/p", path],
                    timeout=10)
            else:
                subprocess.run(
                    ["lpr", path])
            messagebox.showinfo(
                "Print",
                "Printer ko bheja!",
                parent=win)
        except Exception as e:
            try:
                import subprocess
                subprocess.Popen(
                    ["notepad.exe", path])
                messagebox.showinfo(
                    "Print",
                    "Notepad mein khula.\n"
                    "Ctrl+P karein.",
                    parent=win)
            except:
                messagebox.showinfo(
                    "Print",
                    "Manually print karein.",
                    parent=win)

    tk.Button(bf,
              text="🖨️  Print",
              font=("Arial", 10, "bold"),
              bg=CLR["success"],
              fg="white",
              relief="flat",
              cursor="hand2",
              padx=16, pady=6,
              command=do_print
              ).pack(side="right",
                     padx=8, pady=6)

    tk.Button(bf, text="✖  Close",
              font=("Arial", 9),
              bg=CLR["danger"],
              fg="white",
              relief="flat",
              cursor="hand2",
              padx=12, pady=6,
              command=win.destroy
              ).pack(side="right", pady=6)

    tk.Label(bf,
             text="ESC = Close  "
                  "| Ctrl+P = Print",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5",
             fg=CLR["muted"]
             ).pack(side="left", padx=10)

    win.bind("<Control-p>",
             lambda e: do_print())


class CollectionWindow:
    """Food Bill Collection Window"""

    def __init__(self, parent, user,
                 get_conn, hotel,
                 order_id, table,
                 total, on_done):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = hotel
        self.order_id = order_id
        self.table    = table
        self.total    = float(total or 0)
        self.on_done  = on_done
        self._map     = {}
        self._res_map = {}
        self._build()

    def _build(self):
        win = tk.Toplevel(self.parent)
        win.title(
            "Collection — "
            f"KOT K-{self.order_id:04d}")
        win.geometry("500x500")
        win.configure(bg=CLR["bg"])
        win.grab_set()
        win.resizable(False, False)
        win.update_idletasks()
        x = (win.winfo_screenwidth()-500)//2
        y = (win.winfo_screenheight()-500)//2
        win.geometry(f"500x500+{x}+{y}")
        win.bind("<Escape>",
                 lambda e: win.destroy())
        self.win = win

        # Header
        tk.Label(win,
                 text="Collection — "
                      f"KOT K-"
                      f"{self.order_id:04d}",
                 font=("Arial",12,"bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x", ipady=8)

        body = tk.Frame(win, bg=CLR["bg"])
        body.pack(fill="both", expand=True,
                  padx=14, pady=8)

        # Order info
        info = tk.Frame(
            body, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        info.pack(fill="x", pady=(0,8))

        rows_data = [
            ("Bill",
             f"FB-{self.order_id:04d}"),
            ("Table/Room", self.table),
            ("Amount",
             f"Rs.{self.total:,.2f}"),
        ]
        for r, (l, v) in enumerate(rows_data):
            tk.Label(info, text=l+":",
                     font=("Arial",9,"bold"),
                     bg=CLR["white"],
                     fg=CLR["dark"],
                     width=10, anchor="w"
                     ).grid(row=r, column=0,
                            padx=10, pady=3,
                            sticky="w")
            tk.Label(info, text=str(v),
                     font=("Arial",10,"bold"),
                     bg=CLR["white"],
                     fg=CLR["accent"],
                     anchor="w"
                     ).grid(row=r, column=1,
                            sticky="w", pady=3)

        # Mode selection
        mode_f = tk.LabelFrame(
            body,
            text="  Payment Mode",
            font=("Arial",9,"bold"),
            bg=CLR["white"],
            fg=CLR["accent"])
        mode_f.pack(fill="x", pady=(0,6))

        self.v_mode = tk.StringVar(value="Cash")

        modes = [
            ("Cash",  "💵 Cash"),
            ("Bank",  "🏦 Bank"),
            ("Party", "🏢 Party Ledger"),
            ("Room",  "🏨 Room Transfer"),
        ]
        for val, txt in modes:
            tk.Radiobutton(
                mode_f, text=txt,
                variable=self.v_mode,
                value=val,
                font=("Arial",10,"bold"),
                bg=CLR["white"],
                activebackground=CLR["white"],
                cursor="hand2",
                command=self._load_dropdown
            ).pack(anchor="w",
                   padx=12, pady=2)

        # Dropdown row
        dr = tk.Frame(body, bg=CLR["bg"])
        dr.pack(fill="x", pady=(0,6))

        self.v_lbl = tk.StringVar(
            value="Select:")
        tk.Label(dr,
                 textvariable=self.v_lbl,
                 font=("Arial",10,"bold"),
                 bg=CLR["bg"],
                 fg=CLR["dark"],
                 width=14, anchor="w"
                 ).pack(side="left")

        self.v_sel = tk.StringVar()
        self.cb = ttk.Combobox(
            dr,
            textvariable=self.v_sel,
            state="readonly",
            font=("Arial",10),
            width=30)
        self.cb.pack(side="left", padx=4)

        # Guest info label
        self.v_guest = tk.StringVar()
        tk.Label(body,
                 textvariable=self.v_guest,
                 font=("Arial",9),
                 bg=CLR["bg"],
                 fg=CLR["success"]
                 ).pack(anchor="w",
                        pady=(0,4))

        # Amount
        amt_f = tk.Frame(body, bg=CLR["bg"])
        amt_f.pack(fill="x", pady=(0,6))
        tk.Label(amt_f,
                 text="Amount Rs.:",
                 font=("Arial",10,"bold"),
                 bg=CLR["bg"],
                 fg=CLR["dark"]
                 ).pack(side="left",
                        padx=(0,8))
        self.v_amt = tk.StringVar(
            value=f"{self.total:.2f}")
        tk.Entry(amt_f,
                 textvariable=self.v_amt,
                 font=("Arial",11,"bold"),
                 bg=CLR["input"],
                 relief="solid", bd=2,
                 width=14
                 ).pack(side="left",
                        ipady=4)

        # Journal preview
        self.v_jnl = tk.StringVar(value="")
        tk.Label(body,
                 textvariable=self.v_jnl,
                 font=("Courier New",9),
                 bg="#FFFFF0",
                 fg="#111",
                 justify="left",
                 anchor="w",
                 relief="solid", bd=1,
                 padx=6, pady=4
                 ).pack(fill="x")

        # Bottom buttons
        bf = tk.Frame(win, bg="#E8EDF5",
                      height=46)
        bf.pack(fill="x", side="bottom")
        bf.pack_propagate(False)

        tk.Button(
            bf, text="Collect & Post",
            font=("Arial",10,"bold"),
            bg=CLR["success"], fg="white",
            relief="flat", cursor="hand2",
            padx=16, pady=6,
            command=self._collect
        ).pack(side="right",
               padx=8, pady=7)

        tk.Button(
            bf, text="Cancel",
            font=("Arial",9),
            bg=CLR["danger"], fg="white",
            relief="flat", cursor="hand2",
            padx=12, pady=6,
            command=win.destroy
        ).pack(side="right", pady=7)

        # Load initial dropdown
        self._load_dropdown()

    def _load_dropdown(self):
        """Mode change par dropdown refresh."""
        mode = self.v_mode.get()
        self._map = {}
        self._res_map = {}
        self.v_guest.set("")

        conn = self.get_conn()
        if not conn:
            self.cb["values"] = []
            return

        try:
            cur = conn.cursor()

            if mode == "Cash":
                self.v_lbl.set("Cash Ledger:")
                cur.execute("""
                    SELECT id,
                           code||' - '||name
                    FROM coa
                    WHERE is_active=TRUE
                      AND (
                        LOWER(name) LIKE
                            '%cash%'
                        OR type='Asset')
                    ORDER BY code
                """)

            elif mode == "Bank":
                self.v_lbl.set("Bank Account:")
                cur.execute("""
                    SELECT id,
                           code||' - '||name
                    FROM coa
                    WHERE is_active=TRUE
                      AND (
                        LOWER(name) LIKE
                            '%bank%'
                        OR type='Asset')
                    ORDER BY code
                """)

            elif mode == "Party":
                self.v_lbl.set("Party Ledger:")
                cur.execute("""
                    SELECT id,
                           code||' - '||name
                    FROM coa
                    WHERE is_active=TRUE
                    ORDER BY type, code
                """)

            elif mode == "Room":
                self.v_lbl.set("Select Room:")
                cur.execute("""
                    SELECT r.id,
                        rm.room_number||
                        ' - '||
                        g.first_name||
                        ' '||g.last_name
                    FROM reservations r
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    JOIN guests g
                         ON g.id=r.guest_id
                    WHERE r.status=
                          'CheckedIn'
                    ORDER BY rm.room_number
                """)
                rows = cur.fetchall()
                cur.close(); conn.close()

                self._res_map = {
                    r[1]: r[0]
                    for r in rows}
                vals = list(
                    self._res_map.keys())
                self.cb["values"] = vals
                if vals:
                    self.cb.current(0)
                    self.v_guest.set(
                        "CheckedIn: "
                        + vals[0])
                else:
                    self.v_guest.set(
                        "Koi CheckedIn"
                        " guest nahi!")
                self._update_jnl()
                return

            rows = cur.fetchall()
            cur.close(); conn.close()

            self._map = {
                r[1]: r[0]
                for r in rows}
            vals = list(self._map.keys())
            self.cb["values"] = vals

            # Smart default
            if vals:
                def_val = None
                for v in vals:
                    vl = v.lower()
                    if (mode == "Cash"
                            and "cash" in vl):
                        def_val = v; break
                    elif (mode == "Bank"
                            and "bank" in vl):
                        def_val = v; break
                    elif (mode == "Party"
                            and "sundry"
                            in vl):
                        def_val = v; break
                if def_val:
                    self.v_sel.set(def_val)
                else:
                    self.cb.current(0)

            self._update_jnl()

        except Exception as e:
            messagebox.showerror(
                "Load Error", str(e))

    def _update_jnl(self):
        """Journal preview update."""
        mode = self.v_mode.get()
        sel  = self.v_sel.get()
        try:
            amt = float(
                self.v_amt.get()
                .replace(",","") or 0)
        except:
            amt = self.total

        if mode == "Room":
            txt = (
                "Room Transfer:\n"
                + f"  {sel}\n"
                + f"  FB-{self.order_id:04d}"
                + f"  Rs.{amt:,.2f}\n"
                + "  Checkout bill mein"
                  " add hoga")
        else:
            acc = sel[:30] if sel else "?"
            txt = (
                "Journal:\n"
                + f"  Dr: {acc}\n"
                + f"      Rs.{amt:,.2f}\n"
                + "  Cr: F&B Income\n"
                + f"      Rs.{amt:,.2f}")
        self.v_jnl.set(txt)

    def _collect(self):
        """Collection process karo."""
        mode = self.v_mode.get()
        sel  = self.v_sel.get()

        if not sel:
            messagebox.showwarning(
                "Select",
                "Account select karein!",
                parent=self.win)
            return

        try:
            amt = float(
                self.v_amt.get()
                .replace(",",""))
        except:
            messagebox.showwarning(
                "Amount",
                "Valid amount likhein!",
                parent=self.win)
            return

        if amt <= 0:
            messagebox.showwarning(
                "Amount",
                "Amount 0 se zyada!",
                parent=self.win)
            return

        if not messagebox.askyesno(
                "Confirm",
                f"KOT K-{self.order_id:04d}\n"
                f"Mode: {mode}\n"
                f"Rs.{amt:,.2f}\n"
                "Collect karein?",
                parent=self.win):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            if mode == "Room":
                res_id = self._res_map.get(sel)
                if res_id:
                    from datetime import date
                    desc = (
                        f"Food Bill"
                        f" FB-"
                        f"{self.order_id:04d}"
                        f" | {date.today()}"
                        f" | Rs.{amt:,.2f}")
                    cur.execute("""
                        INSERT INTO
                        folio_charges(
                        reservation_id,
                        charge_date,
                        description,
                        amount,
                        charge_type,
                        added_by)
                        VALUES(%s,
                        CURRENT_DATE,
                        %s,%s,'F&B',%s)
                    """, (res_id, desc,
                          amt,
                          self.user["id"]))

                cur.execute(
                    "UPDATE fb_orders"
                    " SET status='Billed',"
                    " posted_to_folio=TRUE"
                    " WHERE id=%s",
                    (self.order_id,))
                conn.commit()
                cur.close(); conn.close()

                messagebox.showinfo(
                    "Done!",
                    "Room mein transfer!\n"
                    "Checkout bill mein"
                    " add hoga.",
                    parent=self.win)

            else:
                acc_id = self._map.get(sel)

                # F&B Income account
                cur.execute("""
                    SELECT id FROM coa
                    WHERE type='Income'
                    AND (code='2000'
                    OR code='3010'
                    OR LOWER(name)
                       LIKE '%food%')
                    ORDER BY code LIMIT 1
                """)
                r = cur.fetchone()
                fb_id = r[0] if r else None

                narr = (
                    f"Food Bill"
                    f" FB-"
                    f"{self.order_id:04d}"
                    f" {mode}")

                cur.execute("""
                    INSERT INTO
                    journal_entries(
                    entry_date,
                    ref_type,ref_id,
                    narration,created_by)
                    VALUES(CURRENT_DATE,
                    'FB',%s,%s,%s)
                    RETURNING id
                """, (self.order_id,
                      narr,
                      self.user["id"]))
                jid = cur.fetchone()[0]

                if acc_id:
                    cur.execute("""
                        INSERT INTO
                        journal_lines(
                        entry_id,account_id,
                        debit,credit,
                        narration)
                        VALUES(%s,%s,
                        %s,0,%s)
                    """, (jid,acc_id,
                          amt,narr))

                if fb_id:
                    cur.execute("""
                        INSERT INTO
                        journal_lines(
                        entry_id,account_id,
                        debit,credit,
                        narration)
                        VALUES(%s,%s,
                        0,%s,%s)
                    """, (jid,fb_id,
                          amt,narr))

                try:
                    cur.execute("""
                        INSERT INTO
                        fb_collections(
                        order_id,coll_type,
                        amount,journal_id,
                        created_by)
                        VALUES(%s,%s,
                        %s,%s,%s)
                    """, (self.order_id,
                          mode,amt,jid,
                          self.user["id"]))
                except Exception:
                    pass

                cur.execute(
                    "UPDATE fb_orders"
                    " SET status='Billed',"
                    " posted_to_folio=TRUE"
                    " WHERE id=%s",
                    (self.order_id,))

                conn.commit()
                cur.close(); conn.close()

                messagebox.showinfo(
                    "Done!",
                    f"Rs.{amt:,.2f} Collected!"
                    f"\nMode: {mode}"
                    f"\nJournal #{jid}",
                    parent=self.win)

            self.win.destroy()
            self.on_done()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e),
                parent=self.win)