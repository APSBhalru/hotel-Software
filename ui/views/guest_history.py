"""Guest search and history."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    GuestHistoryFrame(parent, get_conn_fn or get_conn)


class GuestHistoryFrame:
    def __init__(self, parent, get_conn):
        self.parent = parent
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="Guest History", font=("Segoe UI", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(side="left", padx=16, pady=10)

        sf = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=10)
        tk.Label(sf, text="Search (name / mobile):", bg=CLR["white"]).pack(side="left", padx=10, pady=8)
        self.search_var = tk.StringVar()
        tk.Entry(sf, textvariable=self.search_var, width=28).pack(side="left", padx=5)
        tk.Button(sf, text="Search", bg=CLR["accent"], fg="white", relief="flat",
                  command=self._load).pack(side="left", padx=5)
        tk.Button(sf, text="Show All", bg=CLR["warning"], fg="white", relief="flat",
                  command=lambda: (self.search_var.set(""), self._load())).pack(side="left", padx=5)

        tf = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        cols = ("id", "name", "mobile", "email", "company", "stays")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings")
        for c, h, w in zip(cols, ("ID", "Guest", "Mobile", "Email", "Company", "Stays"), (50, 180, 110, 150, 120, 60)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c != "name" else "w")
        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self._load()

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        search = self.search_var.get().strip().lower()
        cur = conn.cursor()
        sql = """
            SELECT g.id,
                   g.title || ' ' || g.first_name || ' ' || g.last_name,
                   COALESCE(g.mobile,''),
                   COALESCE(g.email,''),
                   COALESCE(g.company,''),
                   (SELECT COUNT(*) FROM reservations r WHERE r.guest_id=g.id)
            FROM guests g
        """
        params = []
        if search:
            sql += """ WHERE LOWER(g.first_name||' '||g.last_name) LIKE ?
                        OR g.mobile LIKE ?"""
            params = [f"%{search}%", f"%{search}%"]
        sql += " ORDER BY g.id DESC LIMIT 200"
        cur.execute(sql, params)
        for row in cur.fetchall():
            self.tree.insert("", "end", values=tuple(row))
        cur.close()
