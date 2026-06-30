"""Ported HMS module — adapted for modular SQLite HMS."""
from database import get_conn
from ui.styles import CLR
"""
fb.py  –  Food & Beverage Module
Tabs: Menu Items | New Order | Orders List
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime



def _btn(parent, text, color, cmd, width=14):
    return tk.Button(parent, text=text, bg=color, fg="white",
                     font=("Arial", 10, "bold"), relief="flat",
                     cursor="hand2", width=width, command=cmd)


def show(parent, user, get_conn):
    FBModule(parent, user, get_conn)


class FBModule:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self.order_items = []

        hdr = tk.Frame(parent, bg=CLR["header"], height=45)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🍽️   Food & Beverage",
                 font=("Arial", 14, "bold"),
                 bg=CLR["header"], fg="white").pack(side="left", padx=20, pady=8)

        style = ttk.Style()
        style.configure("TNotebook", background=CLR["bg"])
        style.configure("TNotebook.Tab", font=("Arial", 10, "bold"), padding=[14, 6])
        style.map("TNotebook.Tab",
                  background=[("selected", CLR["accent"])],
                  foreground=[("selected", "white")])

        nb = ttk.Notebook(parent)
        nb.pack(fill="both", expand=True, padx=15, pady=10)

        self._menu_tab(nb)
        self._order_tab(nb)
        self._orders_list_tab(nb)

    # ══════════════════════════════════════════════════════════════
    #  Tab 1 — Menu Items
    # ══════════════════════════════════════════════════════════════
    def _menu_tab(self, nb):
        frame = tk.Frame(nb, bg=CLR["bg"])
        nb.add(frame, text="🍴  Menu Items")

        top = tk.Frame(frame, bg=CLR["white"],
                       highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)

        self.mi_cat = tk.StringVar()
        self.mi_name = tk.StringVar() # This is the old FB module, not the new Menu Item Master
        self.mi_price = tk.StringVar()
        self.mi_type = tk.StringVar(value="Veg")
        self.mi_sel_id = None

        tk.Label(top, text="Category", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=0, column=0, sticky="w", padx=(15, 8), pady=5)
        self.mi_cat_cb = ttk.Combobox(top, textvariable=self.mi_cat, width=20)
        self.mi_cat_cb.grid(row=0, column=1, sticky="w", padx=5, pady=5)
        _btn(top, "➕ New Cat", CLR["accent"], self._add_category, width=12).grid(row=0, column=2, padx=10)

        tk.Label(top, text="Item Name", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=1, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.mi_name, width=25,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=1, column=1, sticky="w", padx=5, pady=5, ipady=4)

        tk.Label(top, text="Price", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=2, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.mi_price, width=12,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=2, column=1, sticky="w", padx=5, pady=5, ipady=4)

        tk.Label(top, text="Type", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=3, column=0, sticky="w", padx=(15, 8), pady=5)
        ttk.Combobox(top, textvariable=self.mi_type,
                     values=["Veg", "Non-Veg", "Beverage"],
                     width=12, state="readonly").grid(row=3, column=1, sticky="w", padx=5, pady=5)

        btn_f = tk.Frame(top, bg=CLR["white"])
        btn_f.grid(row=4, column=0, columnspan=3, pady=10, padx=15, sticky="w")
        _btn(btn_f, "➕ Add Item", CLR["success"], self._add_menu_item).pack(side="left", padx=4)
        _btn(btn_f, "✏ Update", CLR["warning"], self._update_menu_item).pack(side="left", padx=4)
        _btn(btn_f, "🗑 Delete", CLR["danger"], self._delete_menu_item).pack(side="left", padx=4)
        _btn(btn_f, "🔄 Clear", CLR["accent"], self._clear_mi).pack(side="left", padx=4)

        tbl = tk.Frame(frame)
        tbl.pack(fill="both", expand=True, padx=20, pady=5)

        self.mi_tree = ttk.Treeview(tbl,
            columns=("ID", "Category", "Item", "Price", "Type", "Available"),
            show="headings", height=15)
        for col, w in zip(("ID", "Category", "Item", "Price", "Type", "Available"),
                          [50, 150, 200, 80, 80, 80]):
            self.mi_tree.heading(col, text=col)
            self.mi_tree.column(col, width=w, anchor="center")

        sb = ttk.Scrollbar(tbl, orient="vertical", command=self.mi_tree.yview)
        self.mi_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.mi_tree.pack(fill="both", expand=True)
        self.mi_tree.bind("<ButtonRelease-1>", self._mi_click)

        self._load_categories()
        self._load_menu_items()

    def _load_categories(self):
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("SELECT name FROM menu_categories ORDER BY name")
        self.mi_cat_cb["values"] = [r[0] for r in cur.fetchall()]
        cur.close(); conn.close()

    def _add_category(self):
        name = self.mi_cat.get().strip()
        if not name:
            messagebox.showerror("Error", "Category name daalo!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        try:
            cur.execute("INSERT INTO menu_categories (name) VALUES (%s)", (name,))
            conn.commit()
        except: pass
        cur.close(); conn.close()
        self._load_categories()
        messagebox.showinfo("Added", f"✅ Category '{name}' add ho gayi!")

    def _load_menu_items(self):
        for i in self.mi_tree.get_children():
            self.mi_tree.delete(i)
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT mi.id, mc.name, mi.item_name, mi.price, mi.item_type, mi.available "
            "FROM menu_items mi LEFT JOIN menu_categories mc ON mi.category_id=mc.id "
            "ORDER BY mc.name, mi.item_name") # This is the old FB module, not the new Menu Item Master
        for row in cur.fetchall():
            self.mi_tree.insert("", tk.END, values=tuple(row))
        cur.close(); conn.close()

    def _mi_click(self, _):
        sel = self.mi_tree.selection()
        if not sel: return
        v = self.mi_tree.item(sel[0])["values"]
        self.mi_sel_id = v[0]
        self.mi_cat.set(v[1]); self.mi_name.set(v[2])
        self.mi_price.set(v[3]); self.mi_type.set(v[4])

    def _add_menu_item(self):
        name = self.mi_name.get().strip()
        if not name:
            messagebox.showerror("Error", "Item name required!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cat_id = None
        if self.mi_cat.get():
            cur.execute("SELECT id FROM menu_categories WHERE name=%s", (self.mi_cat.get(),))
            row = cur.fetchone()
            if row: cat_id = row[0]
        cur.execute( # This is the old FB module, not the new Menu Item Master
            "INSERT INTO menu_items (category_id, item_name, price, item_type) VALUES (%s,%s,%s,%s)",
            (cat_id, name, float(self.mi_price.get() or 0), self.mi_type.get()))
        conn.commit(); cur.close(); conn.close()
        self._load_menu_items(); self._clear_mi()
        messagebox.showinfo("Added", "✅ Item add ho gaya!")

    def _update_menu_item(self):
        if not self.mi_sel_id:
            messagebox.showwarning("Warning", "Item select karo!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cat_id = None
        if self.mi_cat.get():
            cur.execute("SELECT id FROM menu_categories WHERE name=%s", (self.mi_cat.get(),))
            row = cur.fetchone()
            if row: cat_id = row[0]
        cur.execute( # This is the old FB module, not the new Menu Item Master
            "UPDATE menu_items SET category_id=%s, item_name=%s, price=%s, item_type=%s WHERE id=%s",
            (cat_id, self.mi_name.get().strip(),
             float(self.mi_price.get() or 0), self.mi_type.get(), self.mi_sel_id))
        conn.commit(); cur.close(); conn.close()
        self._load_menu_items(); self._clear_mi()
        messagebox.showinfo("Updated", "✅ Item update ho gaya!")

    def _delete_menu_item(self):
        if not self.mi_sel_id:
            messagebox.showwarning("Warning", "Item select karo!"); return
        if not messagebox.askyesno("Confirm", "Delete karein?"): return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor() # This is the old FB module, not the new Menu Item Master
        cur.execute("DELETE FROM menu_items WHERE id=%s", (self.mi_sel_id,))
        conn.commit(); cur.close(); conn.close()
        self._load_menu_items(); self._clear_mi()

    def _clear_mi(self):
        self.mi_sel_id = None
        self.mi_name.set(""); self.mi_price.set("")
        self.mi_type.set("Veg")

    # ══════════════════════════════════════════════════════════════
    #  Tab 2 — New Order
    # ══════════════════════════════════════════════════════════════
    def _order_tab(self, nb):
        frame = tk.Frame(nb, bg=CLR["bg"])
        nb.add(frame, text="🧾  New Order")

        left = tk.Frame(frame, bg=CLR["white"],
                        highlightbackground=CLR["border"], highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(20, 5), pady=15)

        tk.Label(left, text="Menu Items", font=("Arial", 11, "bold"),
                 bg=CLR["white"], fg=CLR["header"]).pack(anchor="w", padx=10, pady=8)

        self.ord_menu_tree = ttk.Treeview(left,
            columns=("ID", "Item", "Price", "Type"),
            show="headings", height=18)
        for col, w in zip(("ID", "Item", "Price", "Type"), [50, 200, 80, 80]):
            self.ord_menu_tree.heading(col, text=col)
            self.ord_menu_tree.column(col, width=w, anchor="center")
        self.ord_menu_tree.pack(fill="both", expand=True, padx=10, pady=5)

        _btn(left, "➕ Add to Order", CLR["success"], self._add_to_order, width=18).pack(pady=8)

        right = tk.Frame(frame, bg=CLR["white"],
                         highlightbackground=CLR["border"], highlightthickness=1, width=300)
        right.pack(side="right", fill="both", padx=(5, 20), pady=15)
        right.pack_propagate(False)

        tk.Label(right, text="Order Details", font=("Arial", 11, "bold"),
                 bg=CLR["white"], fg=CLR["header"]).pack(anchor="w", padx=10, pady=8)

        self.ord_room = tk.StringVar()
        self.ord_type = tk.StringVar(value="Room Service")
        self.ord_table = tk.StringVar()

        tk.Label(right, text="Room / Table", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"]).pack(anchor="w", padx=10)
        self.ord_room_cb = ttk.Combobox(right, textvariable=self.ord_room, width=20)
        self.ord_room_cb.pack(anchor="w", padx=10, pady=4)

        tk.Label(right, text="Order Type", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"]).pack(anchor="w", padx=10)
        ttk.Combobox(right, textvariable=self.ord_type,
                     values=["Room Service", "Restaurant", "Banquet"],
                     width=20, state="readonly").pack(anchor="w", padx=10, pady=4)

        tk.Label(right, text="Order Items:", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"]).pack(anchor="w", padx=10, pady=(10, 2))

        self.ord_items_tree = ttk.Treeview(right,
            columns=("Item", "Qty", "Rate", "Amount"),
            show="headings", height=10)
        for col, w in zip(("Item", "Qty", "Rate", "Amount"), [130, 40, 60, 70]):
            self.ord_items_tree.heading(col, text=col)
            self.ord_items_tree.column(col, width=w, anchor="center")
        self.ord_items_tree.pack(fill="x", padx=10, pady=5)

        self.ord_total_lbl = tk.Label(right, text="Total: ₹0.00",
                                       font=("Arial", 12, "bold"),
                                       bg=CLR["white"], fg=CLR["success"])
        self.ord_total_lbl.pack(anchor="e", padx=15, pady=5)

        btn_f = tk.Frame(right, bg=CLR["white"])
        btn_f.pack(pady=8)
        _btn(btn_f, "🗑 Remove Item", CLR["danger"], self._remove_order_item, width=14).pack(side="left", padx=4)
        _btn(btn_f, "✅ Place Order", CLR["success"], self._place_order, width=14).pack(side="left", padx=4)

        self._load_order_menu()
        self._load_order_rooms()

    def _load_order_menu(self):
        for i in self.ord_menu_tree.get_children():
            self.ord_menu_tree.delete(i)
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT id, item_name, price, item_type FROM menu_items "
            "WHERE available=TRUE ORDER BY item_name") # This is the old FB module, not the new Menu Item Master
        for row in cur.fetchall():
            self.ord_menu_tree.insert("", tk.END, values=tuple(row))
        cur.close(); conn.close()

    def _load_order_rooms(self):
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("SELECT room_number FROM rooms WHERE status='Occupied' ORDER BY room_number")
        self.ord_room_cb["values"] = [r[0] for r in cur.fetchall()]
        cur.close(); conn.close()

    def _add_to_order(self):
        sel = self.ord_menu_tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Menu item select karo!"); return
        v = self.ord_menu_tree.item(sel[0])["values"]
        item_id, item_name, price = v[0], v[1], float(v[2])
        self.order_items.append({"id": item_id, "name": item_name, "qty": 1, "rate": price})
        self._refresh_order_items()

    def _refresh_order_items(self):
        for i in self.ord_items_tree.get_children():
            self.ord_items_tree.delete(i)
        total = 0
        for item in self.order_items:
            amt = item["qty"] * item["rate"]
            total += amt
            self.ord_items_tree.insert("", tk.END,
                values=(item["name"], item["qty"], f"{item['rate']:.2f}", f"{amt:.2f}"))
        self.ord_total_lbl.config(text=f"Total: ₹{total:.2f}")

    def _remove_order_item(self):
        sel = self.ord_items_tree.selection()
        if not sel: return
        idx = self.ord_items_tree.index(sel[0])
        self.order_items.pop(idx)
        self._refresh_order_items()

    def _place_order(self):
        if not self.order_items:
            messagebox.showerror("Error", "Order mein kuch add karo!"); return

        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()
            total = sum(i["qty"] * i["rate"] for i in self.order_items)

            room_id = None
            res_id = None
            if self.ord_room.get():
                cur.execute("SELECT id FROM rooms WHERE room_number=%s", (self.ord_room.get(),))
                row = cur.fetchone()
                if row:
                    room_id = row[0]
                    cur.execute(
                        "SELECT id FROM reservations WHERE room_id=%s AND status='CheckedIn' LIMIT 1",
                        (room_id,))
                    row2 = cur.fetchone()
                    if row2: res_id = row2[0]

            cur.execute(
                "INSERT INTO fb_orders (reservation_id, room_id, order_type, total_amount, taken_by) "
                "VALUES (%s,%s,%s,%s,%s) RETURNING id",
                (res_id, room_id, self.ord_type.get(), total, self.user["id"]))
            order_id = cur.fetchone()[0]

            for item in self.order_items:
                amt = item["qty"] * item["rate"]
                cur.execute(
                    "INSERT INTO fb_order_items (order_id, item_id, quantity, rate, amount) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (order_id, item["id"], item["qty"], item["rate"], amt))

            conn.commit(); cur.close(); conn.close()
            self.order_items = []
            self._refresh_order_items()
            self._load_orders_list()
            messagebox.showinfo("Success", f"✅ Order place ho gaya!\nTotal: ₹{total:.2f}")
        except Exception as e:
            messagebox.showerror("Error", str(e))
            conn.rollback(); conn.close()

    # ══════════════════════════════════════════════════════════════
    #  Tab 3 — Orders List
    # ══════════════════════════════════════════════════════════════
    def _orders_list_tab(self, nb):
        frame = tk.Frame(nb, bg=CLR["bg"])
        nb.add(frame, text="📋  Orders List")

        top = tk.Frame(frame, bg=CLR["white"],
                       highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)

        btn_f = tk.Frame(top, bg=CLR["white"])
        btn_f.pack(anchor="w", padx=15, pady=10)
        _btn(btn_f, "🔄 Refresh", CLR["accent"], self._load_orders_list).pack(side="left", padx=5)
        _btn(btn_f, "✅ Mark Delivered", CLR["success"], self._mark_delivered).pack(side="left", padx=5)

        tbl = tk.Frame(frame)
        tbl.pack(fill="both", expand=True, padx=20, pady=5)

        self.ord_list_tree = ttk.Treeview(tbl,
            columns=("ID", "Date", "Room", "Type", "Total", "Status"),
            show="headings", height=18)
        for col, w in zip(("ID", "Date", "Room", "Type", "Total", "Status"),
                          [60, 160, 80, 130, 100, 100]):
            self.ord_list_tree.heading(col, text=col)
            self.ord_list_tree.column(col, width=w, anchor="center")

        sb = ttk.Scrollbar(tbl, orient="vertical", command=self.ord_list_tree.yview)
        self.ord_list_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.ord_list_tree.pack(fill="both", expand=True)

        self._load_orders_list()

    def _load_orders_list(self):
        for i in self.ord_list_tree.get_children():
            self.ord_list_tree.delete(i)
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT o.id, o.order_date, COALESCE(r.room_number,'—'), "
            "o.order_type, o.total_amount, o.status "
            "FROM fb_orders o LEFT JOIN rooms r ON o.room_id=r.id "
            "ORDER BY o.order_date DESC LIMIT 100")
        for row in cur.fetchall():
            self.ord_list_tree.insert("", tk.END, values=tuple(row))
        cur.close(); conn.close()

    def _mark_delivered(self):
        sel = self.ord_list_tree.selection()
        if not sel:
            messagebox.showwarning("Warning", "Order select karo!"); return
        v = self.ord_list_tree.item(sel[0])["values"]
        order_id = v[0]
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("UPDATE fb_orders SET status='Delivered' WHERE id=%s", (order_id,))
        conn.commit(); cur.close(); conn.close()
        self._load_orders_list()
        messagebox.showinfo("Updated", "✅ Order Delivered mark ho gaya!")
