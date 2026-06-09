"""
housekeeping.py  –  Housekeeping Module
Tabs: Tasks | Laundry
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, datetime

CLR = {
    "bg":       "#F4F6FA",
    "white":    "#FFFFFF",
    "accent":   "#4A90D9",
    "success":  "#27AE60",
    "danger":   "#E74C3C",
    "warning":  "#F39C12",
    "text":     "#2C3E50",
    "subtext":  "#7F8FA6",
    "border":   "#DDE3EE",
    "header":   "#1B2A4A",
}


def _btn(parent, text, color, cmd, width=14):
    return tk.Button(parent, text=text, bg=color, fg="white",
                     font=("Arial", 10, "bold"), relief="flat",
                     cursor="hand2", width=width, command=cmd)


def show(parent, user, get_conn):
    HousekeepingModule(parent, user, get_conn)


class HousekeepingModule:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn

        hdr = tk.Frame(parent, bg=CLR["header"], height=45)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🧹   House Keeping",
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

        self._tasks_tab(nb)
        self._laundry_tab(nb)

    # ══════════════════════════════════════════════════════════════
    #  Tab 1 — HK Tasks
    # ══════════════════════════════════════════════════════════════
    def _tasks_tab(self, nb):
        frame = tk.Frame(nb, bg=CLR["bg"])
        nb.add(frame, text="📋  HK Tasks")

        top = tk.Frame(frame, bg=CLR["white"],
                       highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)

        self.hk_room = tk.StringVar()
        self.hk_task_type = tk.StringVar(value="Cleaning")
        self.hk_assigned = tk.StringVar()
        self.hk_remarks = tk.StringVar()
        self.hk_sel_id = None

        tk.Label(top, text="Room", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=0, column=0, sticky="w", padx=(15, 8), pady=5)
        self.hk_room_cb = ttk.Combobox(top, textvariable=self.hk_room, width=16, state="readonly")
        self.hk_room_cb.grid(row=0, column=1, sticky="w", padx=5, pady=5)

        tk.Label(top, text="Task Type", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=1, column=0, sticky="w", padx=(15, 8), pady=5)
        ttk.Combobox(top, textvariable=self.hk_task_type,
                     values=["Cleaning", "Turndown", "Maintenance", "Inspection"],
                     width=16, state="readonly").grid(row=1, column=1, sticky="w", padx=5, pady=5)

        tk.Label(top, text="Assigned To", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=2, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.hk_assigned, width=22,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=2, column=1, sticky="w", padx=5, pady=5, ipady=4)

        tk.Label(top, text="Remarks", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=3, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.hk_remarks, width=35,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=3, column=1, sticky="w", padx=5, pady=5, ipady=4)

        btn_f = tk.Frame(top, bg=CLR["white"])
        btn_f.grid(row=4, column=0, columnspan=2, pady=10, padx=15, sticky="w")
        _btn(btn_f, "➕ Add Task", CLR["success"], self._add_task).pack(side="left", padx=4)
        _btn(btn_f, "✅ Complete", CLR["accent"], self._complete_task).pack(side="left", padx=4)
        _btn(btn_f, "🗑 Delete", CLR["danger"], self._delete_task).pack(side="left", padx=4)
        _btn(btn_f, "🔄 Refresh", CLR["warning"], self._load_tasks).pack(side="left", padx=4)

        # Room Status quick update
        status_f = tk.Frame(top, bg=CLR["white"])
        status_f.grid(row=5, column=0, columnspan=2, pady=5, padx=15, sticky="w")
        tk.Label(status_f, text="Quick Room Status:", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"]).pack(side="left", padx=(0, 10))
        for status, color in [("Available", CLR["success"]), ("Dirty", CLR["warning"]),
                               ("Maintenance", "#8E44AD")]:
            _btn(status_f, status, color, lambda s=status: self._update_room_status(s), width=12).pack(side="left", padx=4)

        tbl = tk.Frame(frame)
        tbl.pack(fill="both", expand=True, padx=20, pady=5)

        self.hk_tree = ttk.Treeview(tbl,
            columns=("ID", "Room", "Date", "Task", "Status", "Assigned", "Remarks"),
            show="headings", height=15)
        for col, w in zip(("ID", "Room", "Date", "Task", "Status", "Assigned", "Remarks"),
                          [50, 80, 100, 120, 90, 130, 200]):
            self.hk_tree.heading(col, text=col)
            self.hk_tree.column(col, width=w, anchor="center")

        self.hk_tree.tag_configure("Pending", background="#fff3e0")
        self.hk_tree.tag_configure("Completed", background="#e8f5e9")

        sb = ttk.Scrollbar(tbl, orient="vertical", command=self.hk_tree.yview)
        self.hk_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.hk_tree.pack(fill="both", expand=True)
        self.hk_tree.bind("<ButtonRelease-1>", self._hk_click)

        self._load_rooms_cb()
        self._load_tasks()

    def _load_rooms_cb(self):
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("SELECT room_number FROM rooms ORDER BY room_number")
        self.hk_room_cb["values"] = [r[0] for r in cur.fetchall()]
        cur.close(); conn.close()

    def _load_tasks(self):
        for i in self.hk_tree.get_children():
            self.hk_tree.delete(i)
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT t.id, r.room_number, t.task_date, t.task_type, "
            "t.status, t.assigned_to, COALESCE(t.remarks,'') "
            "FROM hk_tasks t JOIN rooms r ON t.room_id=r.id "
            "ORDER BY t.task_date DESC, r.room_number")
        for row in cur.fetchall():
            tag = row[4] if row[4] in ("Pending", "Completed") else ""
            self.hk_tree.insert("", tk.END, values=row, tags=(tag,))
        cur.close(); conn.close()

    def _hk_click(self, _):
        sel = self.hk_tree.selection()
        if not sel: return
        v = self.hk_tree.item(sel[0])["values"]
        self.hk_sel_id = v[0]
        self.hk_room.set(v[1])
        self.hk_task_type.set(v[3])
        self.hk_assigned.set(v[5])
        self.hk_remarks.set(v[6])

    def _add_task(self):
        room = self.hk_room.get()
        if not room:
            messagebox.showerror("Error", "Room select karo!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("SELECT id FROM rooms WHERE room_number=%s", (room,))
        row = cur.fetchone()
        if not row:
            messagebox.showerror("Error", "Room nahi mila!"); return
        room_id = row[0]
        cur.execute(
            "INSERT INTO hk_tasks (room_id, task_type, assigned_to, remarks) "
            "VALUES (%s,%s,%s,%s)",
            (room_id, self.hk_task_type.get(),
             self.hk_assigned.get().strip(), self.hk_remarks.get().strip()))
        conn.commit(); cur.close(); conn.close()
        self._load_tasks()
        messagebox.showinfo("Added", "✅ Task add ho gaya!")

    def _complete_task(self):
        if not self.hk_sel_id:
            messagebox.showwarning("Warning", "Task select karo!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "UPDATE hk_tasks SET status='Completed', completed_at=%s WHERE id=%s",
            (datetime.now(), self.hk_sel_id))
        conn.commit(); cur.close(); conn.close()
        self._load_tasks()
        messagebox.showinfo("Done", "✅ Task complete ho gaya!")

    def _delete_task(self):
        if not self.hk_sel_id:
            messagebox.showwarning("Warning", "Task select karo!"); return
        if not messagebox.askyesno("Confirm", "Delete karein?"): return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("DELETE FROM hk_tasks WHERE id=%s", (self.hk_sel_id,))
        conn.commit(); cur.close(); conn.close()
        self._load_tasks()
        self.hk_sel_id = None

    def _update_room_status(self, status):
        room = self.hk_room.get()
        if not room:
            messagebox.showwarning("Warning", "Pehle room select karo!"); return
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute("UPDATE rooms SET status=%s WHERE room_number=%s", (status, room))
        conn.commit(); cur.close(); conn.close()
        messagebox.showinfo("Updated", f"✅ Room {room} status: {status}")

    # ══════════════════════════════════════════════════════════════
    #  Tab 2 — Laundry
    # ══════════════════════════════════════════════════════════════
    def _laundry_tab(self, nb):
        frame = tk.Frame(nb, bg=CLR["bg"])
        nb.add(frame, text="👕  Laundry")

        top = tk.Frame(frame, bg=CLR["white"],
                       highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)

        self.lnd_res = tk.StringVar()
        self.lnd_item = tk.StringVar()
        self.lnd_qty = tk.StringVar(value="1")
        self.lnd_rate = tk.StringVar()

        tk.Label(top, text="Reservation", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=0, column=0, sticky="w", padx=(15, 8), pady=5)
        self.lnd_res_cb = ttk.Combobox(top, textvariable=self.lnd_res, width=30)
        self.lnd_res_cb.grid(row=0, column=1, sticky="w", padx=5, pady=5)

        tk.Label(top, text="Item Name", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=1, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.lnd_item, width=22,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=1, column=1, sticky="w", padx=5, pady=5, ipady=4)

        tk.Label(top, text="Quantity", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=2, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.lnd_qty, width=8,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=2, column=1, sticky="w", padx=5, pady=5, ipady=4)

        tk.Label(top, text="Rate", font=("Arial", 10, "bold"),
                 bg=CLR["white"], fg=CLR["text"], anchor="w").grid(
            row=3, column=0, sticky="w", padx=(15, 8), pady=5)
        tk.Entry(top, textvariable=self.lnd_rate, width=12,
                 font=("Arial", 10), relief="solid", bd=1).grid(
            row=3, column=1, sticky="w", padx=5, pady=5, ipady=4)

        btn_f = tk.Frame(top, bg=CLR["white"])
        btn_f.grid(row=4, column=0, columnspan=2, pady=10, padx=15, sticky="w")
        _btn(btn_f, "➕ Add Laundry", CLR["success"], self._add_laundry).pack(side="left", padx=4)
        _btn(btn_f, "🔄 Refresh", CLR["accent"], self._load_laundry).pack(side="left", padx=4)

        tbl = tk.Frame(frame)
        tbl.pack(fill="both", expand=True, padx=20, pady=5)

        self.lnd_tree = ttk.Treeview(tbl,
            columns=("ID", "Date", "Guest", "Item", "Qty", "Rate", "Amount", "Status"),
            show="headings", height=15)
        for col, w in zip(("ID", "Date", "Guest", "Item", "Qty", "Rate", "Amount", "Status"),
                          [50, 100, 160, 150, 50, 70, 80, 90]):
            self.lnd_tree.heading(col, text=col)
            self.lnd_tree.column(col, width=w, anchor="center")

        sb = ttk.Scrollbar(tbl, orient="vertical", command=self.lnd_tree.yview)
        self.lnd_tree.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.lnd_tree.pack(fill="both", expand=True)

        self._load_laundry_reservations()
        self._load_laundry()

    def _load_laundry_reservations(self):
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT r.id || ' - ' || COALESCE(r.folio_no,'') || ' (' || g.first_name || ')' "
            "FROM reservations r JOIN guests g ON r.guest_id=g.id "
            "WHERE r.status IN ('Reserved','CheckedIn') ORDER BY r.id DESC")
        self.lnd_res_cb["values"] = [row[0] for row in cur.fetchall()]
        cur.close(); conn.close()

    def _add_laundry(self):
        val = self.lnd_res.get()
        item = self.lnd_item.get().strip()
        if not val or not item:
            messagebox.showerror("Error", "Reservation aur item name daalo!"); return
        res_id = val.split(" - ")[0]
        qty = int(self.lnd_qty.get() or 1)
        rate = float(self.lnd_rate.get() or 0)
        amount = qty * rate

        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO laundry (reservation_id, item_name, quantity, rate, amount) "
            "VALUES (%s,%s,%s,%s,%s)",
            (res_id, item, qty, rate, amount))
        conn.commit(); cur.close(); conn.close()
        self.lnd_item.set(""); self.lnd_qty.set("1"); self.lnd_rate.set("")
        self._load_laundry()
        messagebox.showinfo("Added", "✅ Laundry entry add ho gayi!")

    def _load_laundry(self):
        for i in self.lnd_tree.get_children():
            self.lnd_tree.delete(i)
        conn = self.get_conn()
        if not conn: return
        cur = conn.cursor()
        cur.execute(
            "SELECT l.id, l.date, g.first_name || ' ' || COALESCE(g.last_name,''), "
            "l.item_name, l.quantity, l.rate, l.amount, l.status "
            "FROM laundry l "
            "JOIN reservations r ON l.reservation_id=r.id "
            "JOIN guests g ON r.guest_id=g.id "
            "ORDER BY l.date DESC")
        for row in cur.fetchall():
            self.lnd_tree.insert("", tk.END, values=row)
        cur.close(); conn.close()
