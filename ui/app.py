"""Main application window with login, menu, and module navigation."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn, initialize_database, reset_conn
from ui.login import LoginWindow
from ui.menu_bar import TopMenuBar
from ui.navigation import BREADCRUMBS, load_module
from ui.styles import CLR


class HotelManagementApp:
    def __init__(self) -> None:
        initialize_database()

        self.root = tk.Tk()
        self.root.title("Hotel Management System")
        try:
            self.root.state("zoomed")
        except tk.TclError:
            self.root.geometry("1280x800")
        self.root.configure(bg=CLR["content_bg"])
        self.root.withdraw()

        self.current_user = None
        self.menubar = None
        self.breadcrumb_lbl = None
        self.content = None

        LoginWindow(self.root, self.after_login)

    def after_login(self, user: dict) -> None:
        self.current_user = user
        self.root.deiconify()
        self.build_ui()
        self.navigate("dashboard")
        self.root.bind("<Escape>", lambda e: self._exit_confirm())
        self.root.protocol("WM_DELETE_WINDOW", self._exit_confirm)

    def _exit_confirm(self) -> None:
        if messagebox.askyesno("Exit Application", "Exit the application?", icon="warning", default="no"):
            reset_conn()
            self.root.destroy()

    def build_ui(self) -> None:
        for w in self.root.winfo_children():
            w.destroy()

        def on_tab(e):
            try:
                e.widget.tk_focusNext().focus_set()
            except Exception:
                pass
            return "break"

        self.root.bind_all("<Tab>", on_tab)
        self.root.bind_all("<Shift-Tab>", lambda e: (e.widget.tk_focusPrev().focus_set(), "break")[1])

        self.menubar = TopMenuBar(
            self.root,
            navigate_fn=self.navigate,
            logout_fn=self.logout,
            user=self.current_user,
        )

        self.breadcrumb = tk.Frame(self.root, bg="#E8EDF5", height=28)
        self.breadcrumb.pack(fill="x")
        self.breadcrumb.pack_propagate(False)
        self.breadcrumb_lbl = tk.Label(
            self.breadcrumb, text="Dashboard",
            font=("Segoe UI", 9), bg="#E8EDF5", fg=CLR["text_dark"],
        )
        self.breadcrumb_lbl.pack(side="left", padx=15, pady=4)

        self.content = tk.Frame(self.root, bg=CLR["content_bg"])
        self.content.pack(fill="both", expand=True)

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

    def navigate(self, key: str) -> None:
        if self.content is None:
            return
        for w in self.content.winfo_children():
            w.destroy()

        label = BREADCRUMBS.get(key, key.replace("_", " ").title())
        self.breadcrumb_lbl.config(text=label)

        if key == "dashboard":
            from ui.views import dashboard
            dashboard.show(self.content, self.current_user, get_conn)
            return

        show_fn = load_module(key)
        if show_fn:
            try:
                show_fn(self.content, self.current_user, get_conn)
            except Exception as e:
                messagebox.showerror("Module Error", f"Failed to load {key}:\n{e}")
                self._coming_soon(key)
        else:
            self._coming_soon(key)

    def _coming_soon(self, key: str) -> None:
        tk.Label(
            self.content,
            text=f"Module '{key}' is not available.",
            font=("Segoe UI", 16, "bold"),
            bg=CLR["content_bg"],
            fg=CLR["text_dark"],
        ).pack(pady=80)

    def logout(self) -> None:
        if messagebox.askyesno("Logout", "Return to login screen?"):
            reset_conn()
            self.root.withdraw()
            for w in self.root.winfo_children():
                w.destroy()
            self.current_user = None
            self.content = None
            LoginWindow(self.root, self.after_login)

    def run(self) -> None:
        self.root.mainloop()
