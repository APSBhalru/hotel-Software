"""Bookings and reservations view — displays all active bookings."""

import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    BookingsFrame(parent, current_user, get_conn_fn or get_conn)


class BookingsFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="📋  Active Bookings", font=("Segoe UI", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(side="left", padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=10)
        tk.Label(ff, text="Status:", font=("Segoe UI", 9, "bold"), bg=CLR["white"]).pack(side="left", padx=10, pady=8)
        self.status_var = tk.StringVar(value="All")
        for status in ["All", "Reserved", "Checked-in", "Checked-out"]:
            tk.Radiobutton(ff, text=status, variable=self.status_var, value=status,
                          font=("Segoe UI", 9), bg=CLR["white"],
                          command=self._load_bookings).pack(side="left", padx=8)
        tk.Button(ff, text="🔄 Refresh", bg=CLR["accent"], fg="white", relief="flat",
                 command=self._load_bookings).pack(side="right", padx=10, pady=8)

        # Treeview
        tf = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cols = ("id", "guest", "room", "check_in", "check_out", "adults", "status", "rate")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for c, h, w in zip(cols, ("Booking#", "Guest", "Room", "Check-In", "Check-Out", "Adults", "Status", "Rate/Night"),
                          (60, 150, 60, 100, 100, 50, 90, 80)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c != "guest" else "w")

        self.tree.pack(fill="both", expand=True, padx=6, pady=6)
        self._load_bookings()

    def _load_bookings(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            status = self.status_var.get()
            if status == "All":
                sql = """
                    SELECT r.id, g.first_name || ' ' || g.last_name, r.room_id, 
                           r.check_in, r.check_out, r.adults, r.status, r.rate_per_night
                    FROM reservations r JOIN guests g ON r.guest_id = g.id
                    ORDER BY r.check_in DESC LIMIT 500
                """
            else:
                sql = """
                    SELECT r.id, g.first_name || ' ' || g.last_name, r.room_id, 
                           r.check_in, r.check_out, r.adults, r.status, r.rate_per_night
                    FROM reservations r JOIN guests g ON r.guest_id = g.id
                    WHERE r.status = ? ORDER BY r.check_in DESC LIMIT 500
                """
                cur.execute(sql, (status,))
                for row in cur.fetchall():
                    self.tree.insert("", "end", values=tuple(row))
                cur.close()
                return
            
            cur.execute(sql)
            for row in cur.fetchall():
                self.tree.insert("", "end", values=tuple(row))
            cur.close()
        except Exception as e:
            print(f"Error loading bookings: {e}")
