"""Ported HMS module — adapted for modular SQLite HMS."""
from database import get_conn
from ui.styles import CLR
"""
billing.py  –  Hotel Management System
Complete Billing Module:
1. Food Bill + Pending KOT management
2. Transfer Food Bill to Room
3. Check-Out Bill with 3 options:
   - Only Room Rent
   - Only Food/Room Service
   - Both (Room + Food)
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime
import tempfile, os



def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    BillingFrame(parent, current_user, get_conn)


# ─────────────────────────────────────────────────────────────────────────────
def get_hotel_info(get_conn):
    info = {
        "hotel_name":     "My Hotel",
        "address":        "123, Main Road",
        "phone":          "+91 99999 99999",
        "email":          "info@hotel.com",
        "gstin":          "",
        "check_out_time": "11:00",
    }
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute("SELECT key, value FROM hotel_info")
        for row in cur.fetchall():
            info[row[0]] = row[1]
        cur.close(); conn.close()
    except:
        pass
    return info


# ─────────────────────────────────────────────────────────────────────────────
class BillingFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = get_hotel_info(get_conn)
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent,
                       bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="💰  Billing & Food Transfer",
                 font=("Arial", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]
                 ).pack(side="left", padx=16, pady=10)

        style = ttk.Style()
        style.configure("BL.TNotebook",
                        background=CLR["content_bg"],
                        borderwidth=0)
        style.configure("BL.TNotebook.Tab",
                        padding=[14, 7],
                        font=("Arial", 9, "bold"))
        style.map("BL.TNotebook.Tab",
                  background=[("selected", CLR["white"])],
                  foreground=[("selected", CLR["accent"])])

        self.nb = ttk.Notebook(
            self.parent, style="BL.TNotebook")
        self.nb.pack(fill="both", expand=True)

        self._tab_food_bill()
        self._tab_transfer()
        self._tab_checkout()

    # ══════════════════════════════════════════════════════════════════
    #  TAB 1 — Food Bill + Pending KOT
    # ══════════════════════════════════════════════════════════════════
    def _tab_food_bill(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="🍽️  Food Bill & KOT")

        # ── Top filter ────────────────────────────────────────────
        ff = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=(8, 4))

        tk.Label(ff, text="Filter:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["text_dark"]
                 ).pack(side="left", padx=(10, 4), pady=7)

        self.fb_filter = tk.StringVar(value="All")
        for val, lbl in [("All",     "All Orders"),
                         ("Pending", "⏳ Pending KOT"),
                         ("Served",  "✅ Served"),
                         ("Billed",  "🧾 Billed")]:
            tk.Radiobutton(
                ff, text=lbl,
                variable=self.fb_filter, value=val,
                font=("Arial", 9),
                bg=CLR["white"], fg=CLR["text_dark"],
                activebackground=CLR["white"],
                cursor="hand2",
                command=self._load_food_orders
            ).pack(side="left", padx=8)

        tk.Button(ff, text="🔄 Refresh",
                  font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=10, pady=3,
                  command=self._load_food_orders
                  ).pack(side="right", padx=10, pady=5)

        # ── Two panel layout ──────────────────────────────────────
        paned = tk.PanedWindow(outer,
                               orient="horizontal",
                               bg=CLR["content_bg"],
                               sashwidth=6)
        paned.pack(fill="both", expand=True,
                   padx=12, pady=(0, 4))

        # LEFT — Orders list
        left = tk.Frame(paned, bg=CLR["white"],
                        highlightbackground=CLR["border"],
                        highlightthickness=1)
        paned.add(left, minsize=420)

        tk.Label(left,
                 text="  Orders / KOT List",
                 font=("Arial", 9, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"]
                 ).pack(fill="x", ipady=4)

        cols   = ("id", "time", "table",
                  "type", "amount", "status")
        hdrs   = ("Order#", "Time", "Table/Room",
                  "Type", "Amount ₹", "Status")
        widths = (65, 80, 100, 90, 80, 80)

        s = ttk.Style()
        s.configure("FB.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24, font=("Arial", 9))
        s.configure("FB.Treeview.Heading",
                    background="#2E4057",
                    foreground=CLR["white"],
                    font=("Arial", 9, "bold"))
        s.map("FB.Treeview",
              background=[("selected", "#D6EAF8")],
              foreground=[("selected", CLR["text_dark"])])

        self.fb_tree = ttk.Treeview(
            left, columns=cols,
            show="headings", style="FB.Treeview")
        for c, h, w in zip(cols, hdrs, widths):
            self.fb_tree.heading(c, text=h)
            self.fb_tree.column(c, width=w,
                                anchor="center")

        # Status colors
        self.fb_tree.tag_configure(
            "Pending", background="#FEF9E7",
            foreground="#E67E22")
        self.fb_tree.tag_configure(
            "Served",  background="#EAFAF1",
            foreground="#1E8449")
        self.fb_tree.tag_configure(
            "Billed",  background="#EBF5FB",
            foreground="#1A5276")
        self.fb_tree.tag_configure(
            "Cancelled", background="#FDEDEC",
            foreground="#922B21")

        vsb = ttk.Scrollbar(left, orient="vertical",
                            command=self.fb_tree.yview)
        self.fb_tree.configure(yscrollcommand=vsb.set)
        self.fb_tree.pack(side="left", fill="both",
                          expand=True)
        vsb.pack(side="right", fill="y")
        self.fb_tree.bind("<<TreeviewSelect>>",
                          self._on_fb_select)

        # RIGHT — Items + Actions
        right = tk.Frame(paned, bg=CLR["white"],
                         highlightbackground=CLR["border"],
                         highlightthickness=1)
        paned.add(right, minsize=300)

        tk.Label(right,
                 text="  Order Items",
                 font=("Arial", 9, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"]
                 ).pack(fill="x", ipady=4)

        self.fb_items_tree = ttk.Treeview(
            right,
            columns=("item", "qty", "rate", "amt"),
            show="headings",
            style="FB.Treeview",
            height=8)
        for c, h, w in zip(
                ("item", "qty", "rate", "amt"),
                ("Item", "Qty", "Rate", "Amount"),
                (160,    50,    70,     70)):
            self.fb_items_tree.heading(c, text=h)
            self.fb_items_tree.column(
                c, width=w,
                anchor="w" if c == "item" else "center")
        self.fb_items_tree.pack(
            fill="x", padx=6, pady=(4, 0))

        # Bill summary
        self.fb_summary = tk.Frame(
            right, bg="#F8F9FA",
            highlightbackground=CLR["border"],
            highlightthickness=1)
        self.fb_summary.pack(
            fill="x", padx=6, pady=4)

        self.lbl_sub  = self._sum_row(
            self.fb_summary, "Subtotal:", "₹0.00", 0)
        self.lbl_cgst = self._sum_row(
            self.fb_summary, "CGST 2.5%:", "₹0.00", 1)
        self.lbl_sgst = self._sum_row(
            self.fb_summary, "SGST 2.5%:", "₹0.00", 2)
        self.lbl_gtot = self._sum_row(
            self.fb_summary, "Grand Total:",
            "₹0.00", 3, bold=True)

        # Action buttons
        ab = tk.Frame(right, bg=CLR["content_bg"])
        ab.pack(fill="x", padx=6, pady=4)

        tk.Button(ab, text="✅  Mark Served",
                  font=("Arial", 9, "bold"),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=8, pady=5,
                  command=self._mark_served
                  ).pack(fill="x", pady=2)

        tk.Button(ab, text="🔄  Transfer to Room",
                  font=("Arial", 9, "bold"),
                  bg=CLR["warning"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=8, pady=5,
                  command=lambda: self.nb.select(1)
                  ).pack(fill="x", pady=2)

        tk.Button(ab,
                  text="🖨️  Print Food Bill",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=8, pady=5,
                  command=self._print_food_bill
                  ).pack(fill="x", pady=2)

        tk.Button(ab, text="❌  Cancel Order",
                  font=("Arial", 9),
                  bg=CLR["danger"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=8, pady=5,
                  command=self._cancel_order
                  ).pack(fill="x", pady=2)

        self._load_food_orders()

    def _sum_row(self, parent, label, val,
                 row, bold=False):
        f = ("Arial", 9, "bold") if bold \
            else ("Arial", 9)
        tk.Label(parent, text=label, font=f,
                 bg="#F8F9FA",
                 fg=CLR["text_dark"], anchor="w"
                 ).grid(row=row, column=0,
                        sticky="w", padx=8, pady=2)
        lbl = tk.Label(parent, text=val, font=f,
                       bg="#F8F9FA",
                       fg=CLR["success"] if bold
                       else CLR["text_dark"],
                       anchor="e")
        lbl.grid(row=row, column=1,
                 sticky="e", padx=8, pady=2)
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
            f = self.fb_filter.get()

            sql = """
                SELECT o.id,
                       TO_CHAR(o.order_date,
                           'DD-Mon HH24:MI'),
                       COALESCE(o.table_no,
                           'Room-'||
                           CAST(o.room_id AS TEXT),
                           'Takeaway'),
                       o.order_type,
                       o.total_amount,
                       o.status
                FROM   fb_orders o
                WHERE  DATE(o.order_date) = CURRENT_DATE
            """
            if f != "All":
                sql += " AND o.status = %s"
                params = [f]
            else:
                params = []

            sql += " ORDER BY o.order_date DESC"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            for row in rows:
                status = row[5]
                self.fb_tree.insert(
                    "", "end",
                    values=tuple(row),
                    tags=(status,))

            if not rows:
                self.fb_tree.insert(
                    "", "end",
                    values=("", "", "— Koi order nahi —",
                            "", "", ""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _on_fb_select(self, event=None):
        sel = self.fb_tree.selection()
        if not sel:
            return
        vals     = self.fb_tree.item(sel[0], "values")
        order_id = vals[0]
        if not order_id or order_id == "":
            return
        self._load_fb_items(order_id)

    def _load_fb_items(self, order_id):
        for r in self.fb_items_tree.get_children():
            self.fb_items_tree.delete(r)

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
                FROM   fb_order_items oi
                JOIN   menu_items mi
                           ON mi.id = oi.item_id
                WHERE  oi.order_id = %s
                ORDER  BY mi.item_name
            """, (order_id,))
            items = cur.fetchall()
            cur.close(); conn.close()

            subtotal = 0.0
            for item in items:
                self.fb_items_tree.insert(
                    "", "end", values=item)
                subtotal += float(item[3] or 0)

            cgst = round(subtotal * 2.5 / 100, 2)
            sgst = round(subtotal * 2.5 / 100, 2)
            gtot = round(subtotal + cgst + sgst, 2)

            self.lbl_sub.config(
                text=f"₹{subtotal:,.2f}")
            self.lbl_cgst.config(
                text=f"₹{cgst:,.2f}")
            self.lbl_sgst.config(
                text=f"₹{sgst:,.2f}")
            self.lbl_gtot.config(
                text=f"₹{gtot:,.2f}")

        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _get_selected_order(self):
        sel = self.fb_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select",
                "Pehle ek order select karein")
            return None
        vals = self.fb_tree.item(sel[0], "values")
        if not vals[0] or vals[0] == "":
            return None
        return vals

    def _mark_served(self):
        vals = self._get_selected_order()
        if not vals:
            return
        order_id = vals[0]
        status   = vals[5]

        if status == "Billed":
            messagebox.showinfo(
                "Info", "Yeh order pehle se Billed hai!")
            return

        if not messagebox.askyesno(
                "Confirm",
                f"Order #{order_id} ko\n"
                f"'Served' mark karein?"):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE fb_orders SET status='Served' "
                "WHERE id=%s",
                (order_id,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo(
                "✅ Done",
                f"Order #{order_id} → Served!")
            self._load_food_orders()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _cancel_order(self):
        vals = self._get_selected_order()
        if not vals:
            return
        order_id = vals[0]
        status   = vals[5]

        if status == "Billed":
            messagebox.showinfo(
                "Info",
                "Billed order cancel nahi ho sakta!")
            return

        if not messagebox.askyesno(
                "⚠️ Confirm Cancel",
                f"Order #{order_id} cancel karein?\n"
                f"Yeh action undo nahi hoga!",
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
                "WHERE id=%s", (order_id,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo(
                "Done",
                f"Order #{order_id} cancelled.")
            self._load_food_orders()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _print_food_bill(self):
        vals = self._get_selected_order()
        if not vals:
            return
        order_id = vals[0]
        text = self._build_food_bill_text(order_id)
        if text:
            _show_print_window(
                text,
                f"Food Bill - Order #{order_id}",
                self.parent, self.hotel)

    def _build_food_bill_text(self, order_id):
        conn = self.get_conn()
        if not conn:
            return None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT o.id,
                       o.order_date,
                       COALESCE(o.table_no,
                           'Room-'||
                           CAST(o.room_id AS TEXT)),
                       o.order_type,
                       o.total_amount,
                       o.status
                FROM   fb_orders o
                WHERE  o.id = %s
            """, (order_id,))
            order = cur.fetchone()

            cur.execute("""
                SELECT mi.item_name,
                       oi.quantity,
                       oi.rate, -- This is from fb_order_items, not menu_items
                       oi.amount
                FROM   fb_order_items oi
                JOIN   menu_items mi
                           ON mi.id = oi.item_id
                WHERE  oi.order_id = %s
            """, (order_id,))
            items = cur.fetchall()
            cur.close(); conn.close()

            h = self.hotel
            W = 44

            subtotal = float(order[4] or 0)
            cgst     = round(subtotal * 2.5 / 100, 2)
            sgst     = round(subtotal * 2.5 / 100, 2)
            grand    = round(subtotal + cgst + sgst, 2)

            lines = []
            lines.append("=" * W)
            lines.append(h["hotel_name"].center(W))
            lines.append(
                h.get("address", "").center(W))
            lines.append(
                f"Ph: {h.get('phone','')}".center(W))
            if h.get("gstin"):
                lines.append(
                    f"GSTIN: {h['gstin']}".center(W))
            lines.append("=" * W)
            lines.append("FOOD BILL".center(W))
            lines.append("-" * W)
            lines.append(
                f"Bill # : FB-{order[0]:04d}")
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
                f"{'Rate':>8}"
                f"{'Amt':>8}")
            lines.append("-" * W)

            for item in items:
                name = str(item[0])[:20]
                qty  = item[1]
                rate = float(item[2] or 0)
                amt  = float(item[3] or 0)
                lines.append(
                    f"{name:<22}"
                    f"{qty:>4}"
                    f"{rate:>8.2f}"
                    f"{amt:>8.2f}")

            lines.append("-" * W)
            lines.append(
                f"{'Subtotal':<32}"
                f"{subtotal:>8.2f}")
            lines.append(
                f"{'CGST @ 2.5%':<32}"
                f"{cgst:>8.2f}")
            lines.append(
                f"{'SGST @ 2.5%':<32}"
                f"{sgst:>8.2f}")
            lines.append("=" * W)
            lines.append(
                f"{'GRAND TOTAL':<32}"
                f"{grand:>8.2f}")
            lines.append("=" * W)
            lines.append(
                "Thank you! Visit Again".center(W))
            return "\n".join(lines)

        except Exception as e:
            messagebox.showerror("Error", str(e))
            return None

    # ══════════════════════════════════════════════════════════════════
    #  TAB 2 — Transfer Food Bill to Room
    # ══════════════════════════════════════════════════════════════════
    def _tab_transfer(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="🔄  Transfer to Room")

        tk.Label(outer,
                 text="  Food Bill → Room Account Transfer",
                 font=("Arial", 10, "bold"),
                 bg=CLR["accent"], fg=CLR["white"]
                 ).pack(fill="x", ipady=6, padx=12,
                        pady=(10, 0))

        # ── Select Order ──────────────────────────────────────────
        sec1 = tk.LabelFrame(
            outer,
            text="  Step 1 — Select Food Order",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["accent"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        sec1.pack(fill="x", padx=12, pady=(8, 4))

        cols   = ("id", "time", "table",
                  "amount", "status")
        hdrs   = ("Order#", "Time",
                  "Table/Room", "Amount ₹", "Status")
        widths = (65, 110, 120, 90, 90)

        s = ttk.Style()
        s.configure("TR.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24, font=("Arial", 9))
        s.configure("TR.Treeview.Heading",
                    background="#2E4057",
                    foreground=CLR["white"],
                    font=("Arial", 9, "bold"))

        self.tr_order_tree = ttk.Treeview(
            sec1, columns=cols,
            show="headings",
            style="TR.Treeview",
            height=5)
        for c, h, w in zip(cols, hdrs, widths):
            self.tr_order_tree.heading(c, text=h)
            self.tr_order_tree.column(
                c, width=w, anchor="center")

        vsb = ttk.Scrollbar(
            sec1, orient="vertical",
            command=self.tr_order_tree.yview)
        self.tr_order_tree.configure(
            yscrollcommand=vsb.set)
        self.tr_order_tree.pack(
            side="left", fill="x",
            expand=True, padx=6, pady=6)
        vsb.pack(side="right", fill="y", pady=6)

        tk.Button(sec1, text="🔄 Refresh Orders",
                  font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=8, pady=3,
                  command=self._load_tr_orders
                  ).pack(padx=6, pady=6)

        # ── Select Room ───────────────────────────────────────────
        sec2 = tk.LabelFrame(
            outer,
            text="  Step 2 — Select Guest Room",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["accent"])
        sec2.pack(fill="x", padx=12, pady=(4, 4))

        rf = tk.Frame(sec2, bg=CLR["white"])
        rf.pack(fill="x", padx=8, pady=8)

        tk.Label(rf, text="Room Number:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["text_dark"]
                 ).pack(side="left", padx=(0, 6))

        self.tr_room_var = tk.StringVar()
        self.tr_room_cb  = ttk.Combobox(
            rf, textvariable=self.tr_room_var,
            state="readonly",
            font=("Arial", 10), width=16)
        self.tr_room_cb.pack(side="left", padx=4)
        self.tr_room_cb.bind(
            "<<ComboboxSelected>>",
            self._on_tr_room_change)

        self.lbl_tr_guest = tk.Label(
            rf, text="",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["success"])
        self.lbl_tr_guest.pack(
            side="left", padx=12)

        # ── Note ──────────────────────────────────────────────────
        sec3 = tk.LabelFrame(
            outer,
            text="  Step 3 — Note",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["accent"])
        sec3.pack(fill="x", padx=12, pady=(4, 4))

        nf = tk.Frame(sec3, bg=CLR["white"])
        nf.pack(fill="x", padx=8, pady=8)

        tk.Label(nf, text="Reason:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["text_dark"]
                 ).pack(side="left", padx=(0, 6))

        self.tr_note_var = tk.StringVar(
            value="Room service charge")
        tk.Entry(nf,
                 textvariable=self.tr_note_var,
                 font=("Arial", 10), width=40,
                 bg=CLR["input_bg"],
                 relief="solid", bd=1
                 ).pack(side="left", padx=4)

        # ── Transfer button ───────────────────────────────────────
        btn_bar = tk.Frame(outer, bg="#E8EDF5",
                           highlightbackground=CLR["border"],
                           highlightthickness=1,
                           height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar,
                  text="✅  Transfer to Room Account",
                  font=("Arial", 10, "bold"),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=18, pady=6,
                  command=self._do_transfer
                  ).pack(side="right",
                         padx=8, pady=6)

        tk.Label(
            btn_bar,
            text="Food bill room folio mein add ho jayega"
                 " — check-out per settle hoga",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5", fg=CLR["text_light"]
        ).pack(side="left", padx=12)

        self._load_tr_orders()
        self._load_tr_rooms()

    def _load_tr_orders(self):
        for r in self.tr_order_tree.get_children():
            self.tr_order_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT o.id,
                       TO_CHAR(o.order_date,
                           'DD-Mon HH24:MI'),
                       COALESCE(o.table_no,
                           'Dine-In'),
                       o.total_amount,
                       o.status
                FROM   fb_orders o
                WHERE  o.status IN ('Served','Pending')
                  AND  o.posted_to_folio = FALSE
                  AND  DATE(o.order_date) = CURRENT_DATE
                ORDER  BY o.order_date DESC
            """)
            rows = cur.fetchall()
            cur.close(); conn.close()
            for row in rows:
                self.tr_order_tree.insert(
                    "", "end", values=row)
            if not rows:
                self.tr_order_tree.insert(
                    "", "end",
                    values=("", "",
                            "— Transfer ke liye koi order nahi —",
                            "", ""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _load_tr_rooms(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT rm.room_number,
                       g.first_name||' '||g.last_name,
                       r.id
                FROM   reservations r
                JOIN   guests g  ON g.id  = r.guest_id
                JOIN   rooms  rm ON rm.id = r.room_id
                WHERE  r.status = 'CheckedIn'
                ORDER  BY rm.room_number
            """)
            rows = cur.fetchall()
            cur.close(); conn.close()

            self._tr_room_map = {
                r[0]: (r[1], r[2]) for r in rows}
            self.tr_room_cb["values"] = list(
                self._tr_room_map.keys())
            if self._tr_room_map:
                self.tr_room_cb.current(0)
                self._on_tr_room_change()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _on_tr_room_change(self, event=None):
        room = self.tr_room_var.get()
        if room in self._tr_room_map:
            guest, res_id = self._tr_room_map[room]
            self.lbl_tr_guest.config(
                text=f"👤 {guest}  (Res #{res_id})")

    def _do_transfer(self):
        # Get selected order
        sel = self.tr_order_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select",
                "Pehle ek food order select karein")
            return
        order_vals = self.tr_order_tree.item(
            sel[0], "values")
        order_id   = order_vals[0]
        order_amt  = order_vals[3]
        if not order_id or order_id == "":
            return

        room = self.tr_room_var.get()
        if not room:
            messagebox.showwarning(
                "Room", "Room select karein")
            return

        guest, res_id = self._tr_room_map.get(
            room, ("", ""))

        if not messagebox.askyesno(
                "Confirm Transfer",
                f"Order #{order_id}\n"
                f"Amount: ₹{order_amt}\n\n"
                f"Transfer to:\n"
                f"Room  : {room}\n"
                f"Guest : {guest}\n\n"
                f"Confirm?"):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Mark order as posted to folio
            cur.execute("""
                UPDATE fb_orders
                SET    posted_to_folio = TRUE,
                       reservation_id  = %s,
                       room_id = (
                           SELECT room_id
                           FROM   reservations
                           WHERE  id = %s)
                WHERE  id = %s
            """, (res_id, res_id, order_id))

            # Add to folio_charges
            cur.execute("""
                INSERT INTO folio_charges
                    (reservation_id, charge_date,
                     description, amount,
                     charge_type, added_by)
                VALUES (%s, CURRENT_DATE,
                        %s, %s, 'F&B', %s)
            """, (res_id,
                  self.tr_note_var.get() or
                  f"Food Order #{order_id}",
                  float(order_amt),
                  self.user["id"]))

            conn.commit()
            cur.close(); conn.close()

            messagebox.showinfo(
                "✅ Transferred!",
                f"Food Bill (Order #{order_id})\n"
                f"₹{order_amt} transferred to:\n\n"
                f"Room  : {room}\n"
                f"Guest : {guest}\n\n"
                f"Check-out per bill mein add ho ga!")
            self._load_tr_orders()

        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    # ══════════════════════════════════════════════════════════════════
    #  TAB 3 — Check-Out Bill
    # ══════════════════════════════════════════════════════════════════
    def _tab_checkout(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="🏨  Check-Out Bill")

        # Search bar
        sf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=(8, 4))

        tk.Label(sf, text="Res # / Guest / Room:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["text_dark"]
                 ).pack(side="left", padx=10, pady=7)

        self.co_svar = tk.StringVar()
        se = tk.Entry(sf,
                      textvariable=self.co_svar,
                      font=("Arial", 10), width=20,
                      bg=CLR["input_bg"],
                      relief="solid", bd=1)
        se.pack(side="left", padx=5, ipady=3)
        se.bind("<Return>",
                lambda e: self._load_co_list())

        tk.Button(sf, text="Search",
                  font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=10, pady=3,
                  command=self._load_co_list
                  ).pack(side="left", padx=4)

        tk.Button(sf, text="Checked-In Guests",
                  font=("Arial", 9),
                  bg=CLR["warning"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=10, pady=3,
                  command=lambda: self._load_co_list(
                      all_checkedin=True)
                  ).pack(side="left", padx=4)

        # Guest list
        lf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        lf.pack(fill="x", padx=12, pady=(0, 4))

        cols   = ("id", "folio", "guest", "room",
                  "ci", "co", "nights",
                  "room_total", "fb_total",
                  "grand", "status")
        hdrs   = ("Res#", "Bill#", "Guest", "Room",
                  "Check-In", "Check-Out", "Nts",
                  "Room ₹", "F&B ₹",
                  "Grand ₹", "Status")
        widths = (50, 80, 135, 58,
                  85, 85, 40,
                  75, 70,
                  80, 80)

        s = ttk.Style()
        s.configure("CO2.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24, font=("Arial", 9))
        s.configure("CO2.Treeview.Heading",
                    background=CLR["header_bg"],
                    foreground=CLR["white"],
                    font=("Arial", 9, "bold"))

        self.co_tree = ttk.Treeview(
            lf, columns=cols,
            show="headings",
            style="CO2.Treeview",
            height=6)
        for c, h, w in zip(cols, hdrs, widths):
            self.co_tree.heading(c, text=h)
            self.co_tree.column(
                c, width=w,
                anchor="w" if c == "guest"
                else "center")

        vsb = ttk.Scrollbar(
            lf, orient="vertical",
            command=self.co_tree.yview)
        hsb = ttk.Scrollbar(
            lf, orient="horizontal",
            command=self.co_tree.xview)
        self.co_tree.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        self.co_tree.grid(
            row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        lf.rowconfigure(0, weight=1)
        lf.columnconfigure(0, weight=1)

        self.co_tree.bind(
            "<<TreeviewSelect>>",
            lambda e: self._check_pending_kot())

        # ── Bill Type Selection ───────────────────────────────────
        opt_f = tk.LabelFrame(
            outer,
            text="  Bill Type — Print Option",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["accent"])
        opt_f.pack(fill="x", padx=12, pady=(0, 4))

        inner_opt = tk.Frame(
            opt_f, bg=CLR["white"])
        inner_opt.pack(
            fill="x", padx=8, pady=8)

        self.bill_type = tk.StringVar(value="both")

        opts = [
            ("both",
             "🏨+🍽️  Both (Room + Food Service)",
             CLR["accent"]),
            ("room_only",
             "🏨  Only Room Rent",
             CLR["success"]),
            ("food_only",
             "🍽️  Only Food / Room Service",
             CLR["warning"]),
        ]
        for val, lbl, clr in opts:
            tk.Radiobutton(
                inner_opt,
                text=lbl,
                variable=self.bill_type,
                value=val,
                font=("Arial", 10, "bold"),
                bg=CLR["white"],
                fg=clr,
                activebackground=CLR["white"],
                selectcolor="#EBF5FB",
                cursor="hand2"
            ).pack(side="left", padx=16)

        # Pending KOT warning
        self.lbl_pending = tk.Label(
            outer,
            text="",
            font=("Arial", 9, "bold"),
            bg="#FEF9E7",
            fg="#E67E22")
        self.lbl_pending.pack(
            fill="x", padx=12)

        # Preview area
        pf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        pf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        tk.Label(pf, text="Bill Preview",
                 font=("Arial", 9, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"]
                 ).pack(fill="x", ipady=4)

        self.co_preview = tk.Text(
            pf, font=("Courier New", 9),
            bg="#FFFFF0", fg="#111",
            relief="flat", state="disabled",
            height=10)
        self.co_preview.pack(
            fill="both", expand=True,
            padx=6, pady=6)

        # Bottom buttons
        btn_bar = tk.Frame(
            outer, bg="#E8EDF5",
            highlightbackground=CLR["border"],
            highlightthickness=1,
            height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar,
                  text="🖨️  Print & Check-Out",
                  font=("Arial", 10, "bold"),
                  bg=CLR["danger"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=18, pady=6,
                  command=self._print_and_checkout
                  ).pack(side="right",
                         padx=8, pady=6)

        tk.Button(btn_bar,
                  text="👁️  Preview Bill",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._preview_co_bill
                  ).pack(side="right", pady=6)

        tk.Button(btn_bar,
                  text="🖨️  Print Only",
                  font=("Arial", 9),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._print_only
                  ).pack(side="right",
                         padx=4, pady=6)

        self._load_co_list(all_checkedin=True)

    def _load_co_list(self, all_checkedin=False):
        for r in self.co_tree.get_children():
            self.co_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            search = self.co_svar.get().strip()

            sql = """
                SELECT
                    r.id,
                    COALESCE(r.folio_no, 'F-'||CAST(r.id AS TEXT)),
                    g.first_name||' '||g.last_name,
                    rm.room_number,
                    COALESCE(r.actual_check_in, r.check_in),
                    COALESCE(r.actual_check_out, r.check_out),
                    COALESCE(
                        CAST(JULIANDAY(COALESCE(r.actual_check_out, r.check_out)) - JULIANDAY(COALESCE(r.actual_check_in, r.check_in)) AS INTEGER),
                        CAST(JULIANDAY(r.check_out) - JULIANDAY(r.check_in) AS INTEGER)
                    ) AS nights,
                    COALESCE(
                        CAST(JULIANDAY(r.actual_check_out) - JULIANDAY(r.actual_check_in) AS INTEGER) * r.rate_per_night,
                        (r.check_out - r.check_in) * r.rate_per_night
                    ) AS room_total,
                    COALESCE((
                        SELECT SUM(fc.amount)
                        FROM folio_charges fc
                        WHERE fc.reservation_id = r.id
                          AND fc.charge_type = 'F&B'
                    ), 0) AS fb_total,
                    COALESCE(
                        CAST(JULIANDAY(r.actual_check_out) - JULIANDAY(r.actual_check_in) AS INTEGER) * r.rate_per_night,
                        (r.check_out - r.check_in) * r.rate_per_night
                    )
                    + COALESCE((
                        SELECT SUM(fc.amount)
                        FROM folio_charges fc
                        WHERE fc.reservation_id = r.id
                    ), 0) AS grand,
                    r.status
                FROM   reservations r
                JOIN   guests g  ON g.id  = r.guest_id
                JOIN   rooms  rm ON rm.id = r.room_id
                WHERE  r.status = 'CheckedIn'
            """
            params = []
            if not all_checkedin and search:
                sql += """ AND (
                    CAST(r.id AS TEXT) LIKE %s OR
                    LOWER(g.first_name||' '||
                          g.last_name) LIKE %s OR
                    rm.room_number LIKE %s OR
                    LOWER(COALESCE(r.folio_no, 'F-'||CAST(r.id AS TEXT))) LIKE %s)"""
                s = f"%{search.lower()}%"
                params = [s, s, s, s]

            sql += " ORDER BY r.id ASC"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            for row in rows:
                self.co_tree.insert(
                    "", "end", values=row)
            if not rows:
                self.co_tree.insert(
                    "", "end",
                    values=("", "",
                            "— Koi CheckedIn guest nahi —",
                            "", "", "", "",
                            "", "", "", "", ""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _check_pending_kot(self):
        """Pending KOT check karo aur warning dikhao."""
        sel = self.co_tree.selection()
        if not sel:
            return
        vals   = self.co_tree.item(sel[0], "values")
        res_id = vals[0]
        if not res_id or res_id == "":
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT COUNT(*)
                FROM   fb_orders
                WHERE  reservation_id = %s
                  AND  status IN ('Pending','Served')
                  AND  posted_to_folio = FALSE
            """, (res_id,))
            count = cur.fetchone()[0]
            cur.close(); conn.close()

            if count > 0:
                self.lbl_pending.config(
                    text=f"⚠️  {count} Pending/Served"
                         f" KOT(s) hain jo room mein"
                         f" transfer nahi hue!"
                         f" Pehle Tab 2 se transfer karein.",
                    bg="#FEF9E7")
            else:
                self.lbl_pending.config(
                    text="✅  Koi pending KOT nahi hai.",
                    bg="#EAFAF1")
        except Exception as e:
            pass

    def _get_co_bill_data(self):
        sel = self.co_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select",
                "Pehle ek guest select karein")
            return None
        vals   = self.co_tree.item(sel[0], "values")
        res_id = vals[0]
        if not res_id or res_id == "":
            return None

        conn = self.get_conn()
        if not conn:
            return None
        try:
            cur = conn.cursor()

            # Main reservation
            cur.execute("""
                SELECT
                    r.id,
                    COALESCE(r.folio_no,
                        'F-'||CAST(r.id AS TEXT)),
                    g.title||' '||
                        g.first_name||' '||
                        g.last_name,
                    g.mobile,
                    g.company,
                    g.address,
                    g.gst_number,
                    g.state_name,
                    g.nationality,
                    g.company_address,
                    g.passport_number,
                    g.passport_issue_date,
                    g.passport_expiry_date,
                    g.passport_place,
                    g.visa_number,
                    g.visa_issue_date,
                    g.visa_expiry_date,
                    g.visa_place,
                    rm.room_number,
                    rt.type_name,
                    COALESCE(r.actual_check_in, r.check_in),
                    COALESCE(r.actual_check_out, r.check_out),
                    COALESCE(
                        CAST(JULIANDAY(COALESCE(r.actual_check_out, r.check_out)) - JULIANDAY(COALESCE(r.actual_check_in, r.check_in)) AS INTEGER),
                        CAST(JULIANDAY(r.check_out) - JULIANDAY(r.check_in) AS INTEGER)
                    ),
                    r.rate_per_night,
                    COALESCE(
                        CAST(JULIANDAY(COALESCE(r.actual_check_out, r.check_out)) - JULIANDAY(COALESCE(r.actual_check_in, r.check_in)) AS INTEGER) * r.rate_per_night,
                        (r.check_out - r.check_in) * r.rate_per_night
                    ),
                    r.status,
                    r.remarks
                FROM   reservations r
                JOIN   guests g  ON g.id  = r.guest_id
                JOIN   rooms  rm ON rm.id = r.room_id
                LEFT JOIN room_types rt
                           ON rt.id = rm.type_id
                WHERE  r.id = %s
            """, (res_id,))
            res = cur.fetchone()

            # Folio charges (F&B transferred)
            cur.execute("""
                SELECT description,
                       charge_type,
                       charge_date,
                       amount
                FROM   folio_charges
                WHERE  reservation_id = %s
                ORDER  BY charge_date
            """, (res_id,))
            charges = cur.fetchall()

            cur.close(); conn.close()
            return res, charges, res_id

        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            return None

    def _build_co_bill_text(self, bill_type="both"):
        data = self._get_co_bill_data()
        if not data:
            return None, None
        res, charges, res_id = data

        (rid, folio, guest, mobile, company,
         addr, gst_number, state_name,
         nationality, company_addr,
         passport_number, passport_issue_date,
         passport_expiry_date, passport_place,
         visa_number, visa_issue_date,
         visa_expiry_date, visa_place,
         room_no, rtype,
         ci, co, nights, rate,
         room_total, status, remarks) = res

        room_total = float(room_total or 0)
        fb_total   = sum(
            float(c[3] or 0) for c in charges
            if c[1] == "F&B")
        other_total= sum(
            float(c[3] or 0) for c in charges
            if c[1] != "F&B")

        h = self.hotel
        W = 50

        # GST
        cgst_pct = 6.0
        sgst_pct = 6.0

        lines = []
        lines.append("=" * W)
        lines.append(h["hotel_name"].center(W))
        lines.append(
            h.get("address", "").center(W))
        lines.append(
            f"Ph: {h.get('phone','')}".center(W))
        if h.get("gstin"):
            lines.append(
                f"GSTIN: {h['gstin']}".center(W))
        lines.append("=" * W)
        lines.append(
            "GUEST CHECK-OUT BILL".center(W))
        lines.append("-" * W)
        lines.append(
            f"Folio  # : {folio}")
        lines.append(
            f"Guest    : {guest}")
        if mobile:
            lines.append(
                f"Mobile   : {mobile}")
        if company:
            lines.append(
                f"Company  : {company}")
        if gst_number:
            lines.append(
                f"GSTIN    : {gst_number}")
        if state_name:
            lines.append(
                f"State    : {state_name}")
        if nationality:
            lines.append(
                f"Nationality: {nationality}")
        if addr:
            lines.append(
                f"Address  : {addr}")
        if company_addr:
            lines.append(
                f"Comp Addr: {company_addr}")
        lines.append(
            f"Room     : {room_no}  ({rtype})")
        lines.append(
            f"Check-In : {ci}")
        lines.append(
            f"Check-Out: {co}")
        lines.append(
            f"Nights   : {nights}")
        lines.append("-" * W)

        subtotal = 0.0

        # ── Room charges ──────────────────────────────────────────
        if bill_type in ("both", "room_only"):
            lines.append(
                f"{'ROOM CHARGES':<35}"
                f"{'AMOUNT':>10}")
            lines.append("-" * W)
            room_lbl = f"Room Rent ({nights} nts × ₹{rate})"
            lines.append(f"{room_lbl:<35}{room_total:>10.2f}")

            if other_total > 0 and \
               bill_type != "food_only":
                for c in charges:
                    if c[1] != "F&B":
                        lines.append(
                            f"  {str(c[0])[:32]:<33}"
                            f"{float(c[3]):>10.2f}")

            subtotal += room_total + other_total
            lines.append(
                f"{'Room Subtotal':<35}"
                f"{(room_total + other_total):>10.2f}")

        # ── F&B charges ───────────────────────────────────────────
        if bill_type in ("both", "food_only") \
                and fb_total > 0:
            lines.append("-" * W)
            lines.append(
                f"{'FOOD / ROOM SERVICE':<35}"
                f"{'AMOUNT':>10}")
            lines.append("-" * W)
            for c in charges:
                if c[1] == "F&B":
                    lines.append(
                        f"  {str(c[0])[:28]:<33}"
                        f"{float(c[3]):>10.2f}")
            lines.append(
                f"{'F&B Subtotal':<35}"
                f"{fb_total:>10.2f}")
            subtotal += fb_total

        elif bill_type == "food_only" \
                and fb_total == 0:
            lines.append(
                "  Koi F&B charge nahi hai.")
            subtotal = 0

        # ── Tax ───────────────────────────────────────────────────
        cgst_amt = round(subtotal * cgst_pct / 100, 2)
        sgst_amt = round(subtotal * sgst_pct / 100, 2)
        grand    = round(
            subtotal + cgst_amt + sgst_amt, 2)

        lines.append("=" * W)
        lines.append(
            f"{'Subtotal':<40}"
            f"{subtotal:>8.2f}")
        lines.append(f"{f'CGST @ {cgst_pct}%':<40}{cgst_amt:>8.2f}")
        lines.append(f"{f'SGST @ {sgst_pct}%':<40}{sgst_amt:>8.2f}")
        lines.append("=" * W)
        lines.append(
            f"{'GRAND TOTAL':<40}"
            f"{grand:>8.2f}")
        lines.append("=" * W)

        if remarks:
            lines.append(
                f"Remarks: {remarks}")

        lines.append(
            "Thank you for staying with us!"
            .center(W))
        lines.append(
            "Hope to see you again soon."
            .center(W))
        lines.append(" " * W)

        return "\n".join(lines), res_id

    def _preview_co_bill(self):
        bill_type = self.bill_type.get()
        text, _   = self._build_co_bill_text(
            bill_type)
        if not text:
            return
        self.co_preview.config(state="normal")
        self.co_preview.delete("1.0", tk.END)
        self.co_preview.insert("1.0", text)
        self.co_preview.config(state="disabled")

    def _print_only(self):
        bill_type  = self.bill_type.get()
        text, res_id = self._build_co_bill_text(
            bill_type)
        if not text:
            return
        _show_print_window(
            text,
            f"Check-Out Bill - Res #{res_id}",
            self.parent, self.hotel)

    def _print_and_checkout(self):
        bill_type    = self.bill_type.get()
        text, res_id = self._build_co_bill_text(
            bill_type)
        if not text:
            return

        if not messagebox.askyesno(
                "Confirm Check-Out",
                "Bill print karke\n"
                "guest ko CHECK-OUT karein?\n\n"
                "Room 'Dirty' ho jayega.\n"
                "Yeh action undo nahi hoga!",
                icon="warning"):
            return

        # Do checkout in DB
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE reservations "
                "SET status='CheckedOut', "
                "actual_check_out=datetime('now','localtime') "
                "WHERE id=%s", (res_id,))
            cur.execute("""
                UPDATE rooms SET status='Dirty'
                WHERE id=(
                    SELECT room_id
                    FROM   reservations
                    WHERE  id=%s)
            """, (res_id,))
            conn.commit()
            cur.close(); conn.close()
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            return

        # Print bill
        _show_print_window(
            text,
            f"Check-Out Bill - Res #{res_id}",
            self.parent, self.hotel)

        messagebox.showinfo(
            "✅ Check-Out Complete",
            f"Guest check-out ho gaya!\n"
            f"Room Dirty mark ho gaya.\n"
            f"Bill window mein print karein.")

        self._load_co_list(all_checkedin=True)


# ─────────────────────────────────────────────────────────────────────────────
#  Print Window
# ─────────────────────────────────────────────────────────────────────────────
def _show_print_window(text, title, parent, hotel):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("540x640")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()  - 540) // 2
    y = (win.winfo_screenheight() - 640) // 2
    win.geometry(f"540x640+{x}+{y}")
    win.bind("<Escape>", lambda e: win.destroy())

    tk.Label(win,
             text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["header_bg"],
             fg=CLR["white"]
             ).pack(fill="x", ipady=8)

    txt = tk.Text(
        win,
        font=("Courier New", 9),
        bg="#FFFFF0", fg="#111",
        relief="flat", padx=10, pady=8)
    txt.pack(fill="both", expand=True,
             padx=8, pady=8)
    txt.insert("1.0", text)
    txt.config(state="disabled")

    btn_f = tk.Frame(
        win, bg="#E8EDF5", height=46)
    btn_f.pack(fill="x", side="bottom")
    btn_f.pack_propagate(False)

    def do_print():
        import platform, subprocess
        try:
            # Temp file banao
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt",
                delete=False,
                encoding="utf-8")
            tmp.write(text)
            path = tmp.name
            tmp.close()

            if platform.system() == "Windows":
                # Method 1: Notepad silent print
                # (seedha printer ko bhejta hai,
                #  koi window nahi khulti)
                ret = subprocess.run(
                    ["notepad.exe", "/p", path],
                    timeout=10)
                messagebox.showinfo(
                    "✅ Print",
                    "Bill printer ko bheja gaya!\n\n"
                    "Agar print nahi hua to:\n"
                    "1. Default printer set karein\n"
                    "2. Ya 'Save File' se .txt save karein\n"
                    "   aur manually Ctrl+P karein.",
                    parent=win)
            else:
                subprocess.run(["lpr", path], check=True)
                messagebox.showinfo(
                    "Print",
                    "Print queue mein add ho gaya!",
                    parent=win)

        except subprocess.TimeoutExpired:
            # Notepad timeout — try alternate method
            try:
                import win32api, win32print
                win32api.ShellExecute(
                    0, "print", path, None, ".", 0)
                messagebox.showinfo(
                    "✅ Print",
                    "Bill print ho raha hai!",
                    parent=win)
            except ImportError:
                _fallback_print(path, win)
            except Exception as e2:
                _fallback_print(path, win)

        except FileNotFoundError:
            # notepad.exe nahi mila
            _fallback_print(path, win)

        except Exception as e:
            _fallback_print(path, win)

    def save_file():
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(
            parent=win,
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"),
                       ("All", "*.*")],
            initialfile=f"{title}.txt")
        if path:
            with open(path, "w",
                      encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo(
                "Saved",
                f"File save:\n{path}",
                parent=win)

    tk.Button(btn_f,
              text="🖨️  Print",
              font=("Arial", 10, "bold"),
              bg=CLR["success"], fg=CLR["white"],
              relief="flat", cursor="hand2",
              padx=16, pady=6,
              command=do_print
              ).pack(side="right", padx=8, pady=6)

    tk.Button(btn_f,
              text="💾  Save File",
              font=("Arial", 9),
              bg=CLR["accent"], fg=CLR["white"],
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=save_file
              ).pack(side="right", pady=6)

    tk.Button(btn_f,
              text="✖  Close",
              font=("Arial", 9),
              bg=CLR["danger"], fg=CLR["white"],
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=win.destroy
              ).pack(side="right",
                     padx=4, pady=6)

    tk.Label(btn_f,
             text="ESC = Close  |  Ctrl+P = Print",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5",
             fg=CLR["text_light"]
             ).pack(side="left", padx=10)

    # Ctrl+P shortcut
    win.bind("<Control-p>", lambda e: do_print())
    win.bind("<Control-P>", lambda e: do_print())


def _fallback_print(path, parent_win):
    """
    Jab notepad print kaam na kare —
    Windows Print Dialog directly kholo
    """
    import platform
    try:
        if platform.system() == "Windows":
            import subprocess
            # WordPad se print dialog
            try:
                subprocess.Popen([
                    "wordpad.exe", path])
                messagebox.showinfo(
                    "Print",
                    "WordPad mein file khuli hai.\n"
                    "Ctrl+P dabayein print ke liye.",
                    parent=parent_win)
            except FileNotFoundError:
                # WordPad bhi nahi — Notepad normal
                subprocess.Popen([
                    "notepad.exe", path])
                messagebox.showinfo(
                    "Print",
                    "Notepad mein file khuli hai.\n\n"
                    "Ctrl+P dabayein to print karein\n"
                    "Ya File → Print select karein.",
                    parent=parent_win)
    except Exception as ex:
        messagebox.showwarning(
            "Print",
            f"Automatic print nahi ho saka.\n\n"
            f"File yahan save hui hai:\n{path}\n\n"
            f"Manually open karke Ctrl+P karein.\n\n"
            f"Ya 'Save File' button use karein.",
            parent=parent_win)
