"""
main.py  –  Hotel Management System — Main Window
Top menu bar with dropdowns (like MS Word style)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import sys, os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import initialize_db, get_conn

def load_module(name):
    try:
        mod = __import__(name)
        return mod
    except ImportError as e:
        messagebox.showerror("Module Error", f"'{name}.py' load nahi hua!\n{e}")
        return None

CLR = {
    "menubar_bg":    "#1B2A4A",
    "menubar_fg":    "#FFFFFF",
    "menu_hover":    "#4A90D9",
    "menu_active":   "#4A90D9",
    "dropdown_bg":   "#FFFFFF",
    "dropdown_fg":   "#2C3E50",
    "dropdown_hover":"#EBF3FB",
    "separator":     "#DDE3EE",
    "header_bg":     "#1B2A4A",
    "content_bg":    "#F4F6FA",
    "white":         "#FFFFFF",
    "text_light":    "#FFFFFF",
    "text_dark":     "#2C3E50",
    "accent":        "#4A90D9",
    "success":       "#27AE60",
    "warning":       "#F39C12",
    "danger":        "#E74C3C",
}

# ── Menu structure ────────────────────────────────────────────────────────────
MENUS = [
    (" Dashboard", [
        ("Dashboard", "dashboard", ""),
    ]),
    ("Front Office", [
        ("New Reservation",     "front_office",       "📋"),
        ("Check-In",            "front_office",       "✅"),
        ("Check-Out",           "front_office",       "🚪"),
        ("Folio / Bill",        "front_office",       "💰"),
        ("Group Check-In",      "group_checkin",      "👥"),
        ("Group Check-Out",     "group_checkout",     "👋"),
        ("Front Office Report", "fo_report",          "📊"),
        ("Reservation Report",  "reservation_report", "📋"),
        ("Reservation Chart",   "reservation_chart",  "📅"),
        ("Tax Report",          "tax_report",         "🧾"),
    ]),
    ("Setup", [
        ("Hotel Info",  "setup", "🏨"),
        ("Room Types",  "setup", "🏷️"),
        ("Rooms",       "setup", "🛏️"),
        ("Rate Plans",  "setup", "💵"),
        ("Users",       "setup", "👤"),
    ]),
    (" F & B", [
        ("Menu Setup", "menu_setup", "⚙️"),
        ("Menu Items",  "fb", "🍴"),
        ("New Order",   "fb", "🧾"),
        ("Orders List", "fb", "📋"),
    ]),
    ("Billing", [
        ("Food Bill & KOT",    "billing", "🍽️"),
        ("Transfer to Room",   "billing", "🔄"),
        ("Check-Out Bill",     "billing", "🧾"),
    ]),
    (" House Keeping", [
        ("HK Tasks", "housekeeping", "📋"),
        ("Laundry",  "housekeeping", "👕"),
    ]),
    (" Guest History", [
        ("Search Guests", "guest_history", "🔍"),
        ("All Guests",    "guest_history", "👥"),
    ]),
    (" Night Report", [
        ("Run Night Audit", "night_report", "🌙"),
        ("Audit History",   "night_report", "📊"),
    ]),
    ("Reports", [
        ("Reservation Report",  "reports", "📋"),
        ("Room Rent Report",    "reports", "🏨"),
        ("Food Bill Report",    "reports", "🍽️"),
        ("Room Service Report", "reports", "🔄"),
        ("Check-Out Bill",      "reports", "🧾"),
        ("GST / Tax Report",    "reports", "💹"),
        ("Guest Report",        "reports", "👥"),
        ("Daily Revenue",       "reports", "📊"),
        ("Occupancy Report",    "reports", "🏠"),
        ("Pending KOT",         "reports", "⏳"),
    ]),
    ("Data Export", [       ("Export to Excel", "data_export", "📊"),
    ]),
    ("  Accounts", [
        ("KOT / Food Bill",   "kot",     "🍽️"),
        ("Journal Entries",   "journal", "📒"),
        ("Ledger Group",      "ledger_groups",  "📓"),
        ("Ledger",            "ledger",  "📓"),
        ("Trial Balance",     "trial_balance", "⚖️"),
        ("Profit & Loss",     "profit_loss",   "📈"),
        ("Balance Sheet",     "balance_sheet", "🏦"),
    ]),

]


# ══════════════════════════════════════════════════════════════════════════════
#  Login Window
# ══════════════════════════════════════════════════════════════════════════════
class LoginWindow:
    def __init__(self, root, on_success):
        self.root       = root
        self.on_success = on_success

        self.win = tk.Toplevel(root)
        self.win.title("Hotel Management System — Login")
        self.win.geometry("420x500")
        self.win.configure(bg=CLR["header_bg"])
        self.win.resizable(False, False)
        self.win.grab_set()
        self.win.protocol("WM_DELETE_WINDOW", self.on_close)

        self.win.update_idletasks()
        x = (self.win.winfo_screenwidth()  - 420) // 2
        y = (self.win.winfo_screenheight() - 500) // 2
        self.win.geometry(f"420x500+{x}+{y}")

        tk.Label(self.win, text="🏨",
                 font=("Arial", 52),
                 bg=CLR["header_bg"],
                 fg=CLR["white"]
                 ).pack(pady=(40, 5))

        tk.Label(self.win, text="HOTEL MANAGEMENT",
                 font=("Arial", 16, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"]
                 ).pack()

        tk.Label(self.win, text="SYSTEM",
                 font=("Arial", 13),
                 bg=CLR["header_bg"],
                 fg=CLR["menu_active"]
                 ).pack(pady=(0, 30))

        form = tk.Frame(self.win, bg=CLR["header_bg"])
        form.pack(padx=40, fill="x")

        tk.Label(form, text="Username",
                 font=("Arial", 10, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"],
                 anchor="w"
                 ).pack(fill="x", pady=(0, 3))

        self.user_entry = tk.Entry(
            form, font=("Arial", 11),
            bg="#2E4270", fg=CLR["white"],
            insertbackground="white",
            relief="flat", bd=8)
        self.user_entry.pack(fill="x", ipady=5)
        self.user_entry.insert(0, "admin")
        
        # ── YAHAN CHANGES KIYE HAIN ──
        self.user_entry.bind("<Return>", lambda e: self.pass_entry.focus())
        self.user_entry.bind("<Tab>", lambda e: self._handle_username_tab(e))

        tk.Label(form, text="Password",
                 font=("Arial", 10, "bold"),
                 bg=CLR["header_bg"],
                 fg=CLR["white"],
                 anchor="w"
                 ).pack(fill="x", pady=(15, 3))

        self.pass_entry = tk.Entry(
            form, font=("Arial", 11),
            show="●",
            bg="#2E4270", fg=CLR["white"],
            insertbackground="white",
            relief="flat", bd=8)
        self.pass_entry.pack(fill="x", ipady=5)
        self.pass_entry.bind("<Return>", lambda e: self.do_login())

        tk.Button(form, text="LOGIN",
                  font=("Arial", 12, "bold"),
                  bg=CLR["accent"],
                  fg=CLR["white"],
                  activebackground="#357ABD",
                  relief="flat", cursor="hand2",
                  pady=10,
                  command=self.do_login
                  ).pack(fill="x", pady=20)

        self.msg_lbl = tk.Label(
            form, text="",
            font=("Arial", 10),
            bg=CLR["header_bg"],
            fg="#E74C3C")
        self.msg_lbl.pack()
        self.user_entry.focus()

    def do_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()
        if not username or not password:
            self.msg_lbl.config(
                text="Username and Password required!")
            return
        conn = get_conn()
        if conn is None:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, full_name, role "
                "FROM users "
                "WHERE username=%s "
                "AND password=%s "
                "AND active=TRUE",
                (username, password))
            row = cur.fetchone()
            cur.close(); conn.close()
            if row:
                self.win.destroy()
                self.on_success({
                    "id":   row[0],
                    "name": row[1],
                    "role": row[2]})
            else:
                self.msg_lbl.config(
                    text="❌  Invalid username "
                         "or password!")
                self.pass_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror(
                "Login Error", str(e))

    def on_close(self):
        self.root.destroy()

    # ── NAYA METHOD ADD KIYA HAI ──
    def _handle_username_tab(self, event):
        self.pass_entry.focus()
        return "break"


# ══════════════════════════════════════════════════════════════════════════════
#  Top Menu Bar (Word-style)
# ══════════════════════════════════════════════════════════════════════════════
class TopMenuBar:
    def __init__(self, parent, navigate_fn,
                 logout_fn, user):
        self.navigate_fn    = navigate_fn
        self.active_menu_btn= None
        self.open_dropdown  = None

        bar = tk.Frame(parent,
                       bg=CLR["menubar_bg"],
                       height=42)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        tk.Label(bar, text=" HMS Pro",
                 font=("Arial", 12, "bold"),
                 bg=CLR["menubar_bg"],
                 fg=CLR["white"]
                 ).pack(side="left",
                        padx=15, pady=8)

        tk.Frame(bar, bg="#2E4270",
                 width=1
                 ).pack(side="left",
                        fill="y", pady=5)

        self.menu_btns = {}
        for menu_label, items in MENUS:
            btn = tk.Button(
                bar,
                text=menu_label,
                font=("Arial", 10),
                bg=CLR["menubar_bg"],
                fg=CLR["menubar_fg"],
                activebackground=CLR["menu_active"],
                activeforeground=CLR["white"],
                relief="flat",
                cursor="hand2",
                padx=12, pady=8, bd=0,
                command=lambda
                    ml=menu_label,
                    it=items:
                    self._toggle_menu(ml, it))
            btn.pack(side="left")
            btn.bind("<Enter>",
                lambda e, b=btn,
                       ml=menu_label,
                       it=items:
                    self._on_hover(b, ml, it))
            btn.bind("<Leave>",
                lambda e, b=btn:
                    self._on_leave(b))
            self.menu_btns[menu_label] = btn

        right = tk.Frame(bar,
                         bg=CLR["menubar_bg"])
        right.pack(side="right", padx=10)

        tk.Label(right,
                 text=f"👤 {user['name']}"
                      f"  |  "
                      f"{user['role'].title()}",
                 font=("Arial", 9),
                 bg=CLR["menubar_bg"],
                 fg=CLR["white"]
                 ).pack(side="left", padx=10)

        tk.Button(right, text="⏻ Logout",
                  bg=CLR["danger"],
                  fg=CLR["white"],
                  font=("Arial", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=10, pady=4,
                  command=logout_fn
                  ).pack(side="left")

        parent.bind("<Button-1>",
                    self._close_dropdown,
                    add="+")

    def _on_hover(self, btn, menu_label, items):
        if self.open_dropdown:
            btn.config(bg=CLR["menu_active"])
            self._show_dropdown(
                btn, menu_label, items)

    def _on_leave(self, btn):
        if btn != self.active_menu_btn:
            btn.config(bg=CLR["menubar_bg"])

    def _toggle_menu(self, menu_label, items):
        btn = self.menu_btns[menu_label]
        if self.open_dropdown:
            self._close_dropdown()
            if self.active_menu_btn == btn:
                self.active_menu_btn = None
                return
        self._show_dropdown(
            btn, menu_label, items)

    def _show_dropdown(self, btn,
                       menu_label, items):
        self._close_dropdown()

        if self.active_menu_btn:
            self.active_menu_btn.config(
                bg=CLR["menubar_bg"])
        btn.config(bg=CLR["menu_active"])
        self.active_menu_btn = btn

        btn.update_idletasks()
        x = btn.winfo_rootx()
        y = (btn.winfo_rooty()
             + btn.winfo_height())

        dd = tk.Toplevel()
        dd.wm_overrideredirect(True)
        dd.wm_geometry(f"+{x}+{y}")
        dd.configure(bg=CLR["dropdown_bg"])
        dd.lift()

        outer = tk.Frame(dd, bg="#AAAAAA",
                         bd=1, relief="solid")
        outer.pack(fill="both", expand=True)

        inner = tk.Frame(outer,
                         bg=CLR["dropdown_bg"])
        inner.pack(fill="both", expand=True,
                   padx=1, pady=1)

        for item_label, module_key, icon \
                in items:
            item_frame = tk.Frame(
                inner,
                bg=CLR["dropdown_bg"],
                cursor="hand2")
            item_frame.pack(fill="x")

            lbl = tk.Label(
                item_frame,
                text=f"  {icon}  {item_label}",
                font=("Arial", 10),
                bg=CLR["dropdown_bg"],
                fg=CLR["dropdown_fg"],
                anchor="w",
                padx=10, pady=8,
                width=22,
                cursor="hand2")
            lbl.pack(fill="x")

            def _enter(e, f=item_frame, l=lbl):
                f.config(
                    bg=CLR["dropdown_hover"])
                l.config(
                    bg=CLR["dropdown_hover"])

            def _leave(e, f=item_frame, l=lbl):
                f.config(bg=CLR["dropdown_bg"])
                l.config(bg=CLR["dropdown_bg"])

            def _click(e, mk=module_key):
                self._close_dropdown()
                self.navigate_fn(mk)

            item_frame.bind("<Enter>", _enter)
            item_frame.bind("<Leave>", _leave)
            item_frame.bind("<Button-1>", _click)
            lbl.bind("<Enter>", _enter)
            lbl.bind("<Leave>", _leave)
            lbl.bind("<Button-1>", _click)

            if item_label == "Dashboard":
                tk.Frame(inner,
                         bg=CLR["separator"],
                         height=1
                         ).pack(fill="x")

        self.open_dropdown = dd
        dd.bind("<FocusOut>",
                lambda e: self._close_dropdown())

    def _close_dropdown(self, event=None):
        if self.open_dropdown:
            try:
                self.open_dropdown.destroy()
            except:
                pass
            self.open_dropdown = None
        if self.active_menu_btn:
            self.active_menu_btn.config(
                bg=CLR["menubar_bg"])
            self.active_menu_btn = None


# ══════════════════════════════════════════════════════════════════════════════
#  Main Application Window
# ══════════════════════════════════════════════════════════════════════════════
class HotelApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Hotel Management System")
        self.root.state("zoomed")
        self.root.configure(bg=CLR["content_bg"])
        self.root.withdraw()

        self.current_user = None
        self.menubar      = None

        LoginWindow(self.root, self.after_login)

    def after_login(self, user):
        self.current_user = user
        self.root.deiconify()
        self.build_ui()
        self.show_dashboard()
        # ESC = exit confirm
        self.root.bind(
            "<Escape>",
            lambda e: self._exit_confirm())
        # Window X button = exit confirm
        self.root.protocol(
            "WM_DELETE_WINDOW",
            self._exit_confirm)

    def _exit_confirm(self):
        """ESC ya X press hone par confirm."""
        if messagebox.askyesno(
                "🚪  Exit Application",
                "Kya aap application se\n"
                "exit karna chahte hain?",
                icon="warning",
                default="no"):
            self.root.destroy()

    def build_ui(self):
        # ── Tab → next field ─────────────
        def on_tab(e):
            try:
                e.widget.tk_focusNext().focus_set()
            except:
                pass
            return "break"
        self.root.bind_all("<Tab>", on_tab)

        # ── Shift+Tab → prev field ────────
        def on_shift_tab(e):
            try:
                e.widget.tk_focusPrev().focus_set()
            except:
                pass
            return "break"
        self.root.bind_all(
            "<Shift-Tab>", on_shift_tab)

        # ── Enter → next field ────────────
        def on_enter(e):
            cls = e.widget.winfo_class()
            if cls in ("Entry",
                       "TCombobox",
                       "TSpinbox"):
                try:
                    e.widget.tk_focusNext().focus_set()
                except:
                    pass
                return "break"
        self.root.bind_all(
            "<Return>", on_enter)

        self.menubar = TopMenuBar(
            self.root,
            navigate_fn=self.navigate,
            logout_fn=self.logout,
            user=self.current_user)

        # Breadcrumb bar
        self.breadcrumb = tk.Frame(
            self.root,
            bg="#E8EDF5", height=28)
        self.breadcrumb.pack(fill="x")
        self.breadcrumb.pack_propagate(False)

        self.breadcrumb_lbl = tk.Label(
            self.breadcrumb,
            text="🏠  Dashboard",
            font=("Arial", 9),
            bg="#E8EDF5",
            fg=CLR["text_dark"])
        self.breadcrumb_lbl.pack(
            side="left", padx=15, pady=4)

        # Content area
        self.content = tk.Frame(
            self.root,
            bg=CLR["content_bg"])
        self.content.pack(
            fill="both", expand=True)

    def navigate(self, key):
        for w in self.content.winfo_children():
            w.destroy()

        # Breadcrumb labels
        labels = {
            "dashboard":          "🏠  Dashboard",
            "front_office":       "🛎️  Front Office",
            "setup":              "⚙️  Setup",
            "fb":                 "🍽️  F & B",
            "billing":            "💰  Billing",
            "housekeeping":       "🧹  House Keeping",
            "guest_history":      "👤  Guest History",
            "night_report":       "🌙  Night Report",
            "group_checkin":      "👥  Group Check-In",
            "group_checkout":     "👋  Group Check-Out",
            "fo_report":          "📊  Front Office Report",
            "reservation_report": "📋  Reservation Report",
            "reservation_chart":  "📅  Reservation Chart",
            "tax_report":         "🧾  Tax Report",
            "reports":            "📊  Reports",
            "data_export":        "💾  Data Export",
            "gst_report":         "💹  GST Report",
            "print_bill":         "🖨️  Print Bill",
            "kot":           "🍽️  KOT / Food Bill",
            "journal":       "📒  Journal Entries",
            "ledger":        "📓  Ledger",
            "ledger Group":  "📓  Ledger Group",
            "trial_balance": "⚖️  Trial Balance",
            "profit_loss":   "📈  Profit & Loss",
            "balance_sheet": "🏦  Balance Sheet",
            "menu_setup":      "⚙️  Menu Setup",
        }
        self.breadcrumb_lbl.config(
            text=labels.get(key, f"📄  {key}"))

        if key == "dashboard":
            self.show_dashboard()
        else:
            mod = load_module(key)
            if mod and hasattr(mod, "show"):
                mod.show(self.content,
                         self.current_user,
                         get_conn)
            else:
                self._coming_soon(key)

    def show_dashboard(self):
        for w in self.content.winfo_children():
            w.destroy()
        self.breadcrumb_lbl.config(
            text="🏠  Dashboard")

        tk.Label(
            self.content,
            text="Dashboard",
            font=("Arial", 18, "bold"),
            bg=CLR["content_bg"],
            fg=CLR["text_dark"]
        ).pack(anchor="w",
               padx=25, pady=(20, 5))

        tk.Label(
            self.content,
            text="Welcome back, "
                 + self.current_user["name"],
            font=("Arial", 11),
            bg=CLR["content_bg"],
            fg="#7F8FA6"
        ).pack(anchor="w",
               padx=25, pady=(0, 15))

        cards_frame = tk.Frame(
            self.content,
            bg=CLR["content_bg"])
        cards_frame.pack(fill="x", padx=20)

        stats = self._get_stats()
        card_data = [
            ("🛏️", "Total Rooms",
             stats["total_rooms"],   CLR["accent"]),
            ("✅", "Occupied",
             stats["occupied"],      CLR["success"]),
            ("🟢", "Available",
             stats["available"],     "#8E44AD"),
            ("🧹", "Dirty / Maint.",
             stats["dirty"],         CLR["warning"]),
            ("📋", "Today Check-ins",
             stats["checkins_today"],CLR["danger"]),
            ("🚪", "Today Check-outs",
             stats["checkouts_today"],"#16A085"),
        ]

        for i, (icon, title, value, color) \
                in enumerate(card_data):
            card = tk.Frame(
                cards_frame,
                bg=CLR["white"],
                relief="flat", bd=0,
                highlightbackground="#DDE3EE",
                highlightthickness=1)
            card.grid(row=0, column=i,
                      padx=8, pady=8,
                      ipadx=15, ipady=12,
                      sticky="nsew")
            cards_frame.grid_columnconfigure(
                i, weight=1)
            tk.Label(card, text=icon,
                     font=("Arial", 28),
                     bg=CLR["white"]
                     ).pack(pady=(10, 2))
            tk.Label(card, text=str(value),
                     font=("Arial", 22, "bold"),
                     bg=CLR["white"],
                     fg=color
                     ).pack()
            tk.Label(card, text=title,
                     font=("Arial", 9),
                     bg=CLR["white"],
                     fg="#7F8FA6"
                     ).pack(pady=(2, 10))

        tk.Label(
            self.content,
            text="Room Status",
            font=("Arial", 13, "bold"),
            bg=CLR["content_bg"],
            fg=CLR["text_dark"]
        ).pack(anchor="w",
               padx=25, pady=(20, 8))
        self._room_grid()

    def _get_stats(self):
        stats = {
            "total_rooms": 0, "occupied": 0,
            "available":   0, "dirty":    0,
            "checkins_today": 0,
            "checkouts_today": 0}
        conn = get_conn()
        if not conn:
            return stats
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT status, COUNT(*) "
                "FROM rooms GROUP BY status")
            for s, c in cur.fetchall():
                stats["total_rooms"] += c
                if s == "Occupied":
                    stats["occupied"]  = c
                if s == "Available":
                    stats["available"] = c
                if s in ("Dirty","Maintenance"):
                    stats["dirty"] += c
            cur.execute(
                "SELECT COUNT(*) "
                "FROM reservations "
                "WHERE check_in=CURRENT_DATE "
                "AND status='Reserved'")
            stats["checkins_today"] = \
                cur.fetchone()[0]
            cur.execute(
                "SELECT COUNT(*) "
                "FROM reservations "
                "WHERE check_out=CURRENT_DATE "
                "AND status='CheckedIn'")
            stats["checkouts_today"] = \
                cur.fetchone()[0]
            cur.close(); conn.close()
        except:
            pass
        return stats

    def _room_grid(self):
        frame = tk.Frame(
            self.content,
            bg=CLR["content_bg"])
        frame.pack(fill="both", expand=True,
                   padx=20)

        status_colors = {
            "Available":   "#27AE60",
            "Occupied":    "#E74C3C",
            "Dirty":       "#F39C12",
            "Maintenance": "#8E44AD",
        }

        conn = get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT room_number, status "
                "FROM rooms "
                "ORDER BY room_number")
            rooms = cur.fetchall()
            cur.close(); conn.close()
        except:
            rooms = []

        if not rooms:
            tk.Label(
                frame,
                text="No rooms found. "
                     "Setup → Rooms mein "
                     "rooms add karein.",
                font=("Arial", 11),
                bg=CLR["content_bg"],
                fg="#7F8FA6"
            ).pack(pady=20)
            return

        # Legend
        leg = tk.Frame(frame,
                       bg=CLR["content_bg"])
        leg.pack(anchor="w", pady=(0, 10))
        for status, color in \
                status_colors.items():
            tk.Label(leg, text="  ",
                     bg=color, width=2
                     ).pack(side="left")
            tk.Label(leg,
                     text=f" {status}   ",
                     font=("Arial", 9),
                     bg=CLR["content_bg"],
                     fg=CLR["text_dark"]
                     ).pack(side="left")

        # Room grid
        grid = tk.Frame(frame,
                        bg=CLR["content_bg"])
        grid.pack(fill="both", expand=True)

        for i, (rno, status) in enumerate(rooms):
            color = status_colors.get(
                status, "#95A5A6")
            cell = tk.Frame(grid, bg=color,
                            width=70, height=55)
            cell.grid(row=i // 12,
                      column=i % 12,
                      padx=4, pady=4)
            cell.pack_propagate(False)
            tk.Label(cell, text=rno,
                     font=("Arial", 10, "bold"),
                     bg=color, fg="white"
                     ).pack(expand=True)

    def _coming_soon(self, key):
        tk.Label(
            self.content,
            text=f"🚧  '{key}.py' not found\n\n"
                 f"Is file ko program folder mein "
                 f"rakhein.",
            font=("Arial", 16, "bold"),
            bg=CLR["content_bg"],
            fg=CLR["text_dark"]
        ).pack(pady=80)
        tk.Label(
            self.content,
            text=f"Expected: {key}.py",
            font=("Arial", 11),
            bg=CLR["content_bg"],
            fg="#7F8FA6"
        ).pack()

    def logout(self):
        if messagebox.askyesno(
                "🔓  Logout",
                "Logout karke Login screen\n"
                "par jaana chahte hain?"):
            try:
                self.root.unbind("<Escape>")
                self.root.unbind_all("<Tab>")
                self.root.unbind_all(
                    "<Return>")
                self.root.unbind_all(
                    "<Shift-Tab>")
                self.root.protocol(
                    "WM_DELETE_WINDOW",
                    self.root.destroy)
            except:
                pass
            self.root.withdraw()
            for w in                     self.root.winfo_children():
                w.destroy()
            self.current_user = None
            LoginWindow(self.root,
                        self.after_login)


# ══════════════════════════════════════════════════════════════════════════════
#  Entry point
# ══════════════════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    root = tk.Tk()
    root.withdraw()

    if not initialize_db():
        root.destroy()
    else:
        conn = get_conn()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT COUNT(*) FROM users")
                if cur.fetchone()[0] == 0:
                    cur.execute(
                        "INSERT INTO users "
                        "(username, password, "
                        "role, full_name) "
                        "VALUES (%s,%s,%s,%s)",
                        ("admin", "admin123",
                         "admin",
                         "Administrator"))
                    conn.commit()
                cur.close(); conn.close()
            except Exception as e:
                print(f"Default user error: {e}")

        app = HotelApp(root)
        root.mainloop()
