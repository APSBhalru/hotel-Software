"""Login window."""

import tkinter as tk
from tkinter import messagebox

from database import get_conn
from ui.styles import CLR


class LoginWindow:
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success

        self.win = tk.Toplevel(root)
        self.win.title("Hotel Management System — Login")
        self.win.geometry("420x500")
        self.win.configure(bg=CLR["header_bg"])
        self.win.resizable(False, False)
        self.win.grab_set()
        self.win.protocol("WM_DELETE_WINDOW", self.on_close)

        self.win.update_idletasks()
        x = (self.win.winfo_screenwidth() - 420) // 2
        y = (self.win.winfo_screenheight() - 500) // 2
        self.win.geometry(f"420x500+{x}+{y}")

        tk.Label(self.win, text="HOTEL MANAGEMENT", font=("Segoe UI", 16, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(pady=(40, 5))
        tk.Label(self.win, text="SYSTEM", font=("Segoe UI", 13),
                 bg=CLR["header_bg"], fg=CLR["menu_active"]).pack(pady=(0, 30))

        form = tk.Frame(self.win, bg=CLR["header_bg"])
        form.pack(padx=40, fill="x")

        tk.Label(form, text="Username", font=("Segoe UI", 10, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"], anchor="w").pack(fill="x", pady=(0, 3))
        self.user_entry = tk.Entry(form, font=("Segoe UI", 11), bg="#2E4270", fg=CLR["white"],
                                   insertbackground="white", relief="flat", bd=8)
        self.user_entry.pack(fill="x", ipady=5)
        self.user_entry.insert(0, "admin")
        self.user_entry.bind("<Return>", lambda e: self.pass_entry.focus())
        self.user_entry.bind("<Tab>", lambda e: (self.pass_entry.focus(), "break"))

        tk.Label(form, text="Password", font=("Segoe UI", 10, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"], anchor="w").pack(fill="x", pady=(15, 3))
        self.pass_entry = tk.Entry(form, font=("Segoe UI", 11), show="●", bg="#2E4270",
                                   fg=CLR["white"], insertbackground="white", relief="flat", bd=8)
        self.pass_entry.pack(fill="x", ipady=5)
        self.pass_entry.bind("<Return>", lambda e: self.do_login())

        tk.Button(form, text="LOGIN", font=("Segoe UI", 12, "bold"), bg=CLR["accent"],
                  fg=CLR["white"], activebackground="#357ABD", relief="flat", cursor="hand2",
                  pady=10, command=self.do_login).pack(fill="x", pady=20)

        self.msg_lbl = tk.Label(form, text="", font=("Segoe UI", 10),
                                bg=CLR["header_bg"], fg="#E74C3C")
        self.msg_lbl.pack()
        self.user_entry.focus()

    def do_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get().strip()
        if not username or not password:
            self.msg_lbl.config(text="Username and password required.")
            return
        conn = get_conn()
        if conn is None:
            self.msg_lbl.config(text="Database connection failed.")
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, full_name, role FROM users "
                "WHERE username=? AND password=? AND active=1",
                (username, password),
            )
            row = cur.fetchone()
            cur.close()
            if row:
                self.win.destroy()
                self.on_success({"id": row[0], "name": row[1], "role": row[2]})
            else:
                self.msg_lbl.config(text="Invalid username or password.")
                self.pass_entry.delete(0, tk.END)
        except Exception as e:
            messagebox.showerror("Login Error", str(e))

    def on_close(self):
        self.root.destroy()
