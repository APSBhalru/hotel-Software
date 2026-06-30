"""Room management view — view all rooms with status and control."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    RoomsFrame(parent, current_user, get_conn_fn or get_conn)


class RoomsFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🛏️  Room Management", font=("Segoe UI", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(side="left", padx=16, pady=10)

        # Filter and control bar
        ff = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=10)
        tk.Label(ff, text="Filter by Status:", font=("Segoe UI", 9, "bold"), bg=CLR["white"]).pack(side="left", padx=10, pady=8)
        self.status_var = tk.StringVar(value="All")
        for status in ["All", "Available", "Occupied", "Dirty", "Maintenance"]:
            tk.Radiobutton(ff, text=status, variable=self.status_var, value=status,
                          font=("Segoe UI", 9), bg=CLR["white"],
                          command=self._load_rooms).pack(side="left", padx=8)
        tk.Button(ff, text="🔄 Refresh", bg=CLR["accent"], fg="white", relief="flat",
                 command=self._load_rooms).pack(side="right", padx=10, pady=8)

        # Treeview
        tf = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cols = ("id", "number", "type", "floor", "status")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for c, h, w in zip(cols, ("ID", "Room #", "Type", "Floor", "Status"),
                          (50, 80, 120, 80, 120)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center")

        # Status colors
        for status, color in [("Available", "#27AE60"), ("Occupied", "#E74C3C"), 
                             ("Dirty", "#F39C12"), ("Maintenance", "#8E44AD")]:
            self.tree.tag_configure(status, background=color, foreground="white")

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._on_select)
        self._load_rooms()

    def _load_rooms(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            status = self.status_var.get()
            if status == "All":
                cur.execute("""
                    SELECT r.id, r.room_number, COALESCE(rt.type_name, ''), COALESCE(r.floor, ''), r.status
                    FROM rooms r LEFT JOIN room_types rt ON r.type_id = rt.id
                    ORDER BY r.room_number
                """)
            else:
                cur.execute("""
                    SELECT r.id, r.room_number, COALESCE(rt.type_name, ''), COALESCE(r.floor, ''), r.status
                    FROM rooms r LEFT JOIN room_types rt ON r.type_id = rt.id
                    WHERE r.status = ? ORDER BY r.room_number
                """, (status,))
            
            for row in cur.fetchall():
                id, number, room_type, floor, status = row
                tag = status if status in ("Available", "Occupied", "Dirty", "Maintenance") else ""
                self.tree.insert("", "end", values=(id, number, room_type, floor, status), tags=(tag,))
            cur.close()
        except Exception as e:
            print(f"Error loading rooms: {e}")

    def _on_select(self, event):
        sel = self.tree.selection()
        if not sel:
            return
        item = self.tree.item(sel[0])
        values = item["values"]
        if len(values) >= 5:
            room_id = values[0]
            room_number = values[1]
            current_status = values[4]
            self._show_room_detail(room_id, room_number, current_status)

    def _show_room_detail(self, room_id, room_number, current_status):
        dlg = tk.Toplevel(self.parent)
        dlg.title(f"Room {room_number}")
        dlg.geometry("350x250")
        dlg.grab_set()
        
        tk.Label(dlg, text=f"Room: {room_number}", font=("Segoe UI", 11, "bold")).pack(pady=10)
        
        tk.Label(dlg, text="Current Status:", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20)
        tk.Label(dlg, text=current_status, font=("Segoe UI", 10), fg=CLR["accent"]).pack(anchor="w", padx=40)
        
        tk.Label(dlg, text="Change Status To:", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=20, pady=(10, 5))
        status_var = tk.StringVar(value=current_status)
        for status in ["Available", "Occupied", "Dirty", "Maintenance"]:
            tk.Radiobutton(dlg, text=status, variable=status_var, value=status,
                          font=("Segoe UI", 9)).pack(anchor="w", padx=40)
        
        def save_status():
            if status_var.get() == current_status:
                messagebox.showinfo("No Change", "Status is unchanged.")
                dlg.destroy()
                return
            conn = self.get_conn()
            if not conn:
                return
            cur = conn.cursor()
            try:
                cur.execute("UPDATE rooms SET status = ? WHERE id = ?", (status_var.get(), room_id))
                conn.commit()
                cur.close()
                dlg.destroy()
                self._load_rooms()
                messagebox.showinfo("Updated", f"Room {room_number} status changed to {status_var.get()}.")
            except Exception as e:
                conn.rollback()
                cur.close()
                messagebox.showerror("Error", f"Failed to update: {e}")
        
        tk.Button(dlg, text="Save", bg=CLR["success"], fg="white", relief="flat",
                 command=save_status).pack(pady=15)

