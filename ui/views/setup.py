"""Hotel setup: info, room types, rooms, users."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    SetupFrame(parent, current_user, get_conn_fn or get_conn)


class SetupFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Setup", font=("Segoe UI", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(side="left", padx=16, pady=10)

        nb = ttk.Notebook(self.parent)
        nb.pack(fill="both", expand=True, padx=12, pady=10)
        self._tab_hotel(nb)
        self._tab_room_types(nb)
        self._tab_rooms(nb)
        self._tab_users(nb)

    def _tab_hotel(self, nb):
        f = tk.Frame(nb, bg=CLR["content_bg"])
        nb.add(f, text="Hotel Info")
        self.hotel_vars = {}
        fields = [
            ("hotel_name", "Hotel Name"),
            ("address", "Address"),
            ("phone", "Phone"),
            ("email", "Email"),
            ("gstin", "GSTIN"),
            ("check_out_time", "Check-out Time"),
        ]
        card = tk.Frame(f, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        card.pack(fill="x", padx=20, pady=20, ipadx=10, ipady=10)
        for i, (key, label) in enumerate(fields):
            tk.Label(card, text=label, font=("Segoe UI", 9, "bold"), bg=CLR["white"]).grid(
                row=i, column=0, sticky="w", padx=10, pady=6)
            var = tk.StringVar()
            self.hotel_vars[key] = var
            tk.Entry(card, textvariable=var, width=40, font=("Segoe UI", 10)).grid(
                row=i, column=1, sticky="w", padx=10, pady=6)
        self._load_hotel()
        tk.Button(f, text="Save Hotel Info", bg=CLR["success"], fg="white", relief="flat",
                  padx=16, pady=6, command=self._save_hotel).pack(pady=10)

    def _load_hotel(self):
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT key, value FROM hotel_info")
        for k, v in cur.fetchall():
            if k in self.hotel_vars:
                self.hotel_vars[k].set(v or "")
        cur.close()

    def _save_hotel(self):
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        for k, var in self.hotel_vars.items():
            cur.execute(
                "INSERT INTO hotel_info (key, value) VALUES (?,?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (k, var.get().strip()),
            )
        conn.commit()
        cur.close()
        messagebox.showinfo("Saved", "Hotel information updated.")

    def _tab_room_types(self, nb):
        f = tk.Frame(nb, bg=CLR["content_bg"])
        nb.add(f, text="Room Types")
        top = tk.Frame(f, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)
        self.rt_name = tk.StringVar()
        self.rt_rate = tk.StringVar(value="0")
        tk.Label(top, text="Type Name", bg=CLR["white"]).grid(row=0, column=0, padx=8, pady=8)
        tk.Entry(top, textvariable=self.rt_name, width=20).grid(row=0, column=1, padx=8)
        tk.Label(top, text="Base Rate", bg=CLR["white"]).grid(row=0, column=2, padx=8)
        tk.Entry(top, textvariable=self.rt_rate, width=10).grid(row=0, column=3, padx=8)
        tk.Button(top, text="Add", bg=CLR["accent"], fg="white", relief="flat",
                  command=self._add_room_type).grid(row=0, column=4, padx=8)
        self.rt_tree = ttk.Treeview(f, columns=("id", "name", "rate"), show="headings", height=12)
        for c, h, w in zip(("id", "name", "rate"), ("ID", "Type", "Rate"), (50, 200, 100)):
            self.rt_tree.heading(c, text=h)
            self.rt_tree.column(c, width=w, anchor="center")
        self.rt_tree.pack(fill="both", expand=True, padx=20, pady=10)
        self._load_room_types()

    def _load_room_types(self):
        for i in self.rt_tree.get_children():
            self.rt_tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT id, type_name, base_rate FROM room_types ORDER BY type_name")
        for row in cur.fetchall():
            self.rt_tree.insert("", "end", values=tuple(row))
        cur.close()

    def _add_room_type(self):
        name = self.rt_name.get().strip()
        if not name:
            messagebox.showwarning("Input", "Type name required.")
            return
        try:
            rate = float(self.rt_rate.get() or 0)
        except ValueError:
            messagebox.showwarning("Input", "Invalid rate.")
            return
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("INSERT INTO room_types (type_name, base_rate) VALUES (?,?)", (name, rate))
        conn.commit()
        cur.close()
        self.rt_name.set("")
        self._load_room_types()

    def _tab_rooms(self, nb):
        f = tk.Frame(nb, bg=CLR["content_bg"])
        nb.add(f, text="Rooms")
        top = tk.Frame(f, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)
        self.rm_no = tk.StringVar()
        self.rm_type = tk.StringVar()
        self.rm_status = tk.StringVar(value="Available")
        tk.Label(top, text="Room #", bg=CLR["white"]).grid(row=0, column=0, padx=6, pady=8)
        tk.Entry(top, textvariable=self.rm_no, width=10).grid(row=0, column=1, padx=6)
        tk.Label(top, text="Type", bg=CLR["white"]).grid(row=0, column=2, padx=6)
        self.rm_type_cb = ttk.Combobox(top, textvariable=self.rm_type, width=18, state="readonly")
        self.rm_type_cb.grid(row=0, column=3, padx=6)
        tk.Label(top, text="Status", bg=CLR["white"]).grid(row=0, column=4, padx=6)
        ttk.Combobox(top, textvariable=self.rm_status,
                     values=["Available", "Occupied", "Dirty", "Maintenance", "Reserved"],
                     width=14, state="readonly").grid(row=0, column=5, padx=6)
        tk.Button(top, text="Add Room", bg=CLR["success"], fg="white", relief="flat",
                  command=self._add_room).grid(row=0, column=6, padx=8)
        self.rm_tree = ttk.Treeview(f, columns=("id", "no", "type", "status"), show="headings", height=12)
        for c, h, w in zip(("id", "no", "type", "status"), ("ID", "Room", "Type", "Status"), (50, 80, 150, 100)):
            self.rm_tree.heading(c, text=h)
            self.rm_tree.column(c, width=w, anchor="center")
        self.rm_tree.pack(fill="both", expand=True, padx=20, pady=10)
        self._load_rooms()

    def _load_rooms(self):
        for i in self.rm_tree.get_children():
            self.rm_tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT type_name FROM room_types ORDER BY type_name")
        types = [r[0] for r in cur.fetchall()]
        self.rm_type_cb["values"] = types
        if types and not self.rm_type.get():
            self.rm_type.set(types[0])
        cur.execute("""
            SELECT r.id, r.room_number, COALESCE(rt.type_name,''), r.status
            FROM rooms r LEFT JOIN room_types rt ON rt.id=r.type_id
            ORDER BY r.room_number
        """)
        for row in cur.fetchall():
            self.rm_tree.insert("", "end", values=tuple(row))
        cur.close()

    def _add_room(self):
        no = self.rm_no.get().strip()
        if not no:
            messagebox.showwarning("Input", "Room number required.")
            return
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        type_id = None
        if self.rm_type.get():
            cur.execute("SELECT id FROM room_types WHERE type_name=?", (self.rm_type.get(),))
            r = cur.fetchone()
            if r:
                type_id = r[0]
        try:
            cur.execute(
                "INSERT INTO rooms (room_number, type_id, status) VALUES (?,?,?)",
                (no, type_id, self.rm_status.get()),
            )
            conn.commit()
            self.rm_no.set("")
            self._load_rooms()
        except Exception as e:
            messagebox.showerror("Error", str(e))
        cur.close()

    def _tab_users(self, nb):
        f = tk.Frame(nb, bg=CLR["content_bg"])
        nb.add(f, text="Users")
        top = tk.Frame(f, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        top.pack(fill="x", padx=20, pady=15)
        self.u_name = tk.StringVar()
        self.u_user = tk.StringVar()
        self.u_pass = tk.StringVar()
        self.u_role = tk.StringVar(value="staff")
        for i, (lbl, var, w) in enumerate([
            ("Full Name", self.u_name, 20),
            ("Username", self.u_user, 15),
            ("Password", self.u_pass, 15),
        ]):
            tk.Label(top, text=lbl, bg=CLR["white"]).grid(row=0, column=i * 2, padx=6, pady=8)
            e = tk.Entry(top, textvariable=var, width=w, show="*" if lbl == "Password" else "")
            e.grid(row=0, column=i * 2 + 1, padx=6)
        tk.Label(top, text="Role", bg=CLR["white"]).grid(row=0, column=6, padx=6)
        ttk.Combobox(top, textvariable=self.u_role, values=["admin", "staff", "manager"],
                     width=10, state="readonly").grid(row=0, column=7, padx=6)
        tk.Button(top, text="Add User", bg=CLR["accent"], fg="white", relief="flat",
                  command=self._add_user).grid(row=0, column=8, padx=8)
        self.u_tree = ttk.Treeview(f, columns=("id", "name", "user", "role", "active"), show="headings", height=12)
        for c, h, w in zip(("id", "name", "user", "role", "active"), ("ID", "Name", "Username", "Role", "Active"), (50, 150, 120, 80, 60)):
            self.u_tree.heading(c, text=h)
            self.u_tree.column(c, width=w, anchor="center")
        self.u_tree.pack(fill="both", expand=True, padx=20, pady=10)
        self._load_users()

    def _load_users(self):
        for i in self.u_tree.get_children():
            self.u_tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT id, full_name, username, role, active FROM users ORDER BY id")
        for row in cur.fetchall():
            self.u_tree.insert("", "end", values=(row[0], row[1], row[2], row[3], "Yes" if row[4] else "No"))
        cur.close()

    def _add_user(self):
        conn = self.get_conn()
        if not conn:
            return
        cur = conn.cursor()
        try:
            cur.execute(
                "INSERT INTO users (username, password, role, full_name) VALUES (?,?,?,?)",
                (self.u_user.get().strip(), self.u_pass.get().strip(),
                 self.u_role.get(), self.u_name.get().strip()),
            )
            conn.commit()
            self.u_name.set("")
            self.u_user.set("")
            self.u_pass.set("")
            self._load_users()
        except Exception as e:
            messagebox.showerror("Error", str(e))
        cur.close()
