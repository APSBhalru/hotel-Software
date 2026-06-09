"""Top menu bar with dropdown navigation."""

import tkinter as tk

from ui.navigation import MENUS
from ui.styles import CLR


class TopMenuBar:
    def __init__(self, parent, navigate_fn, logout_fn, user):
        self.navigate_fn = navigate_fn
        self.active_menu_btn = None
        self.open_dropdown = None

        bar = tk.Frame(parent, bg=CLR["menubar_bg"], height=42)
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        tk.Label(bar, text=" HMS Pro", font=("Segoe UI", 12, "bold"),
                 bg=CLR["menubar_bg"], fg=CLR["white"]).pack(side="left", padx=15, pady=8)
        tk.Frame(bar, bg="#2E4270", width=1).pack(side="left", fill="y", pady=5)

        self.menu_btns = {}
        for menu_label, items in MENUS:
            btn = tk.Button(
                bar, text=menu_label, font=("Segoe UI", 10),
                bg=CLR["menubar_bg"], fg=CLR["menubar_fg"],
                activebackground=CLR["menu_active"], activeforeground=CLR["white"],
                relief="flat", cursor="hand2", padx=12, pady=8, bd=0,
                command=lambda ml=menu_label, it=items: self._toggle_menu(ml, it),
            )
            btn.pack(side="left")
            btn.bind("<Enter>", lambda e, b=btn, ml=menu_label, it=items: self._on_hover(b, ml, it))
            btn.bind("<Leave>", lambda e, b=btn: self._on_leave(b))
            self.menu_btns[menu_label] = btn

        right = tk.Frame(bar, bg=CLR["menubar_bg"])
        right.pack(side="right", padx=10)
        tk.Label(right, text=f"{user['name']}  |  {user['role'].title()}",
                 font=("Segoe UI", 9), bg=CLR["menubar_bg"], fg=CLR["white"]).pack(side="left", padx=10)
        tk.Button(right, text="Logout", bg=CLR["danger"], fg=CLR["white"],
                  font=("Segoe UI", 9, "bold"), relief="flat", cursor="hand2",
                  padx=10, pady=4, command=logout_fn).pack(side="left")

        parent.bind("<Button-1>", self._close_dropdown, add="+")

    def _on_hover(self, btn, menu_label, items):
        if self.open_dropdown:
            btn.config(bg=CLR["menu_active"])
            self._show_dropdown(btn, menu_label, items)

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
        self._show_dropdown(btn, menu_label, items)

    def _show_dropdown(self, btn, menu_label, items):
        self._close_dropdown()
        if self.active_menu_btn:
            self.active_menu_btn.config(bg=CLR["menubar_bg"])
        btn.config(bg=CLR["menu_active"])
        self.active_menu_btn = btn

        btn.update_idletasks()
        x = btn.winfo_rootx()
        y = btn.winfo_rooty() + btn.winfo_height()

        dd = tk.Toplevel()
        dd.wm_overrideredirect(True)
        dd.wm_geometry(f"+{x}+{y}")
        dd.configure(bg=CLR["dropdown_bg"])
        dd.lift()

        outer = tk.Frame(dd, bg="#AAAAAA", bd=1, relief="solid")
        outer.pack(fill="both", expand=True)
        inner = tk.Frame(outer, bg=CLR["dropdown_bg"])
        inner.pack(fill="both", expand=True, padx=1, pady=1)

        for item_label, module_key, icon in items:
            item_frame = tk.Frame(inner, bg=CLR["dropdown_bg"], cursor="hand2")
            item_frame.pack(fill="x")
            lbl = tk.Label(
                item_frame, text=f"  {icon}  {item_label}".strip(),
                font=("Segoe UI", 10), bg=CLR["dropdown_bg"], fg=CLR["dropdown_fg"],
                anchor="w", padx=10, pady=8, width=22, cursor="hand2",
            )
            lbl.pack(fill="x")

            def _enter(e, f=item_frame, l=lbl):
                f.config(bg=CLR["dropdown_hover"])
                l.config(bg=CLR["dropdown_hover"])

            def _leave(e, f=item_frame, l=lbl):
                f.config(bg=CLR["dropdown_bg"])
                l.config(bg=CLR["dropdown_bg"])

            def _click(e, mk=module_key):
                self._close_dropdown()
                self.navigate_fn(mk)

            for w in (item_frame, lbl):
                w.bind("<Enter>", _enter)
                w.bind("<Leave>", _leave)
                w.bind("<Button-1>", _click)

            if item_label == "Dashboard":
                tk.Frame(inner, bg=CLR["separator"], height=1).pack(fill="x")

        self.open_dropdown = dd
        dd.bind("<FocusOut>", lambda e: self._close_dropdown())

    def _close_dropdown(self, event=None):
        if self.open_dropdown:
            try:
                self.open_dropdown.destroy()
            except Exception:
                pass
            self.open_dropdown = None
        if self.active_menu_btn:
            self.active_menu_btn.config(bg=CLR["menubar_bg"])
            self.active_menu_btn = None
