"""Dashboard with room stats and status grid."""

import tkinter as tk

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    DashboardView(parent, current_user, get_conn_fn or get_conn)


class DashboardView:
    def __init__(self, parent, user, get_conn_fn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn_fn

        tk.Label(parent, text="Dashboard", font=("Segoe UI", 18, "bold"),
                 bg=CLR["content_bg"], fg=CLR["text_dark"]).pack(anchor="w", padx=25, pady=(20, 5))
        tk.Label(parent, text=f"Welcome back, {user['name']}", font=("Segoe UI", 11),
                 bg=CLR["content_bg"], fg="#7F8FA6").pack(anchor="w", padx=25, pady=(0, 15))

        cards_frame = tk.Frame(parent, bg=CLR["content_bg"])
        cards_frame.pack(fill="x", padx=20)

        stats = self._get_stats()
        card_data = [
            ("Total Rooms", stats["total_rooms"], CLR["accent"]),
            ("Occupied", stats["occupied"], CLR["success"]),
            ("Available", stats["available"], "#8E44AD"),
            ("Dirty / Maint.", stats["dirty"], CLR["warning"]),
            ("Today Check-ins", stats["checkins_today"], CLR["danger"]),
            ("Today Check-outs", stats["checkouts_today"], "#16A085"),
        ]

        for i, (title, value, color) in enumerate(card_data):
            card = tk.Frame(cards_frame, bg=CLR["white"], highlightbackground="#DDE3EE", highlightthickness=1)
            card.grid(row=0, column=i, padx=8, pady=8, ipadx=15, ipady=12, sticky="nsew")
            cards_frame.grid_columnconfigure(i, weight=1)
            tk.Label(card, text=str(value), font=("Segoe UI", 22, "bold"), bg=CLR["white"], fg=color).pack()
            tk.Label(card, text=title, font=("Segoe UI", 9), bg=CLR["white"], fg="#7F8FA6").pack(pady=(2, 10))

        tk.Label(parent, text="Room Status", font=("Segoe UI", 13, "bold"),
                 bg=CLR["content_bg"], fg=CLR["text_dark"]).pack(anchor="w", padx=25, pady=(20, 8))
        self._room_grid()

    def _get_stats(self):
        stats = {
            "total_rooms": 0, "occupied": 0, "available": 0, "dirty": 0,
            "checkins_today": 0, "checkouts_today": 0,
        }
        conn = self.get_conn()
        if not conn:
            return stats
        try:
            cur = conn.cursor()
            cur.execute("SELECT status, COUNT(*) FROM rooms GROUP BY status")
            for s, c in cur.fetchall():
                stats["total_rooms"] += c
                if s == "Occupied":
                    stats["occupied"] = c
                if s == "Available":
                    stats["available"] = c
                if s in ("Dirty", "Maintenance"):
                    stats["dirty"] += c
            cur.execute(
                "SELECT COUNT(*) FROM reservations "
                "WHERE check_in=date('now') AND status='Reserved'"
            )
            stats["checkins_today"] = cur.fetchone()[0]
            cur.execute(
                "SELECT COUNT(*) FROM reservations "
                "WHERE check_out=date('now') AND status='CheckedIn'"
            )
            stats["checkouts_today"] = cur.fetchone()[0]
            cur.close()
        except Exception:
            pass
        return stats

    def _room_grid(self):
        frame = tk.Frame(self.parent, bg=CLR["content_bg"])
        frame.pack(fill="both", expand=True, padx=20)

        status_colors = {
            "Available": "#27AE60",
            "Occupied": "#E74C3C",
            "Dirty": "#F39C12",
            "Maintenance": "#8E44AD",
            "Reserved": "#3498DB",
        }

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT room_number, status FROM rooms ORDER BY room_number")
            rooms = cur.fetchall()
            cur.close()
        except Exception:
            rooms = []

        if not rooms:
            tk.Label(frame, text="No rooms found. Add rooms under Setup → Rooms.",
                     font=("Segoe UI", 11), bg=CLR["content_bg"], fg="#7F8FA6").pack(pady=20)
            return

        leg = tk.Frame(frame, bg=CLR["content_bg"])
        leg.pack(anchor="w", pady=(0, 10))
        for status, color in status_colors.items():
            tk.Label(leg, text="  ", bg=color, width=2).pack(side="left")
            tk.Label(leg, text=f" {status}   ", font=("Segoe UI", 9),
                     bg=CLR["content_bg"], fg=CLR["text_dark"]).pack(side="left")

        grid = tk.Frame(frame, bg=CLR["content_bg"])
        grid.pack(fill="both", expand=True)
        for i, (rno, status) in enumerate(rooms):
            color = status_colors.get(status, "#95A5A6")
            cell = tk.Frame(grid, bg=color, width=70, height=55)
            cell.grid(row=i // 12, column=i % 12, padx=4, pady=4)
            cell.pack_propagate(False)
            tk.Label(cell, text=rno, font=("Segoe UI", 10, "bold"), bg=color, fg="white").pack(expand=True)
