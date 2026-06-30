"""Accounts Masters setup screens for ledger groups, ledgers, and openings."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn
from database.schema import ensure_accounts_master_defaults, post_opening_balances
from ui.styles import CLR


NATURES = ["Asset", "Liability", "Income", "Expense"]
BALANCE_TYPES = ["Dr", "Cr"]


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    AccountsMastersFrame(parent, current_user, get_conn_fn or get_conn)


class AccountsMastersFrame:
    def __init__(self, parent, user, get_conn_fn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn_fn
        self.selected_group_id = None
        self.selected_ledger_id = None
        self.selected_opening_ledger_id = None
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(
            hdr,
            text="Setup / Accounts Masters",
            font=("Segoe UI", 13, "bold"),
            bg=CLR["header_bg"],
            fg=CLR["white"],
        ).pack(side="left", padx=16, pady=10)

        self._configure_tree_style()
        nb = ttk.Notebook(self.parent)
        nb.pack(fill="both", expand=True, padx=12, pady=10)
        self._tab_groups(nb)
        self._tab_ledgers(nb)
        self._tab_cash_bank(nb)
        self._tab_opening_balances(nb)
        self._bind_enter_navigation(self.parent)

        self._ensure_defaults()
        self._refresh_all()

    def _configure_tree_style(self):
        style = ttk.Style()
        try:
            style.configure("Accounts.Treeview", font=("Segoe UI", 10), rowheight=24)
            style.configure("Accounts.Treeview.Heading", font=("Segoe UI", 10, "bold"))
        except Exception:
            pass

    def _frame(self, parent):
        f = tk.Frame(parent, bg=CLR["content_bg"])
        return f

    def _card(self, parent):
        return tk.Frame(parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)

    def _button(self, parent, text, command, color=None):
        return tk.Button(
            parent,
            text=text,
            bg=color or CLR["accent"],
            fg=CLR["white"],
            activebackground=color or CLR["accent"],
            activeforeground=CLR["white"],
            relief="raised",
            bd=3,
            overrelief="sunken",
            cursor="hand2",
            padx=12,
            pady=5,
            command=command,
        )

    def _focus_next(self, event):
        event.widget.tk_focusNext().focus_set()
        return "break"

    def _bind_enter_navigation(self, widget):
        for child in widget.winfo_children():
            if isinstance(child, (tk.Entry, tk.Checkbutton)) or child.winfo_class() == "TCombobox":
                child.bind("<Return>", self._focus_next, add="+")
                child.bind("<KP_Enter>", self._focus_next, add="+")
            if child.winfo_class() == "TCombobox":
                child.bind("<KeyPress>", self._combo_first_letter)
            self._bind_enter_navigation(child)

    def _typed_letter(self, event):
        char = (event.char or "").strip().lower()
        return char if len(char) == 1 and char.isalnum() else ""

    def _combo_first_letter(self, event):
        char = self._typed_letter(event)
        if not char:
            return None
        values = list(event.widget.cget("values") or [])
        if not values:
            return "break"

        current = event.widget.current()
        last_char = getattr(event.widget, "_last_alpha_key", "")
        start = current + 1 if char == last_char and current >= 0 else 0

        for offset in range(len(values)):
            idx = (start + offset) % len(values)
            if str(values[idx]).lower().startswith(char):
                event.widget.current(idx)
                event.widget._last_alpha_key = char
                event.widget.event_generate("<<ComboboxSelected>>")
                return "break"
        return None

    def _tree_first_letter(self, event, tree, value_index=None):
        char = self._typed_letter(event)
        if not char:
            return None

        def row_label(item_id):
            if value_index is None:
                return tree.item(item_id, "text")
            values = tree.item(item_id, "values")
            return values[value_index] if len(values) > value_index else ""

        def flatten(parent=""):
            rows = []
            for item_id in tree.get_children(parent):
                rows.append(item_id)
                rows.extend(flatten(item_id))
            return rows

        rows = flatten()
        if not rows:
            return "break"

        focused = tree.focus()
        current_index = rows.index(focused) if focused in rows else -1
        last_char = getattr(tree, "_last_alpha_key", "")
        start = current_index + 1 if char == last_char and current_index >= 0 else 0

        item_id = None
        for offset in range(len(rows)):
            candidate = rows[(start + offset) % len(rows)]
            if str(row_label(candidate)).lower().startswith(char):
                item_id = candidate
                break

        if item_id:
            parent_id = tree.parent(item_id)
            while parent_id:
                tree.item(parent_id, open=True)
                parent_id = tree.parent(parent_id)
            tree._last_alpha_key = char
            tree.selection_set(item_id)
            tree.focus(item_id)
            tree.see(item_id)
            tree.event_generate("<<TreeviewSelect>>")
            return "break"
        return None

    def _conn(self):
        conn = self.get_conn()
        if not conn:
            messagebox.showerror("Database", "Database connection failed.")
        return conn

    def _ensure_defaults(self):
        conn = self._conn()
        if not conn:
            return
        try:
            ensure_accounts_master_defaults(conn._conn if hasattr(conn, "_conn") else conn)
            conn.commit()
        except Exception as exc:
            messagebox.showerror("Accounts Masters", f"Default ledger setup failed:\n{exc}")

    def _next_code(self, cur, prefix):
        cur.execute("SELECT code FROM coa WHERE code LIKE ? ORDER BY code DESC LIMIT 1", (f"{prefix}%",))
        row = cur.fetchone()
        if not row:
            return f"{prefix}001"
        try:
            return f"{prefix}{int(str(row[0])[len(prefix):]) + 1:03d}"
        except Exception:
            return f"{prefix}001"

    def _group_options(self):
        conn = self._conn()
        if not conn:
            return []
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, name FROM coa WHERE COALESCE(is_group,0)=1 ORDER BY name"
            )
            return [(r[0], r[1]) for r in cur.fetchall()]
        finally:
            try:
                cur.close()
            except Exception:
                pass

    def _group_map(self):
        return {name: gid for gid, name in self._group_options()}

    def _tab_groups(self, nb):
        f = self._frame(nb)
        nb.add(f, text="Ledger Groups")

        form = self._card(f)
        form.pack(fill="x", padx=16, pady=12)
        self.grp_name = tk.StringVar()
        self.grp_parent = tk.StringVar()
        self.grp_nature = tk.StringVar(value="Asset")
        self.grp_desc = tk.StringVar()
        self.grp_search = tk.StringVar()

        fields = [
            ("Group Name", self.grp_name, 28, "entry"),
            ("Parent Group", self.grp_parent, 26, "group"),
            ("Nature", self.grp_nature, 16, "nature"),
            ("Description", self.grp_desc, 44, "entry"),
        ]
        for i, (label, var, width, kind) in enumerate(fields):
            tk.Label(form, text=label, bg=CLR["white"], font=("Segoe UI", 9, "bold")).grid(
                row=i // 2, column=(i % 2) * 2, sticky="w", padx=10, pady=7
            )
            if kind == "group":
                self.grp_parent_cb = ttk.Combobox(form, textvariable=var, width=width, state="readonly")
                self.grp_parent_cb.grid(row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=7)
            elif kind == "nature":
                ttk.Combobox(form, textvariable=var, values=NATURES, width=width, state="readonly").grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=7
                )
            else:
                tk.Entry(form, textvariable=var, width=width).grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=7
                )

        btns = tk.Frame(form, bg=CLR["white"])
        btns.grid(row=2, column=0, columnspan=4, sticky="ew", padx=8, pady=8)
        self._button(btns, "Add", self._save_group, CLR["success"]).pack(side="left", padx=4)
        self._button(btns, "Edit", self._save_group).pack(side="left", padx=4)
        self._button(btns, "Delete", self._delete_group, CLR["danger"]).pack(side="left", padx=4)
        self._button(btns, "Clear", self._clear_group, CLR["warning"]).pack(side="left", padx=4)
        tk.Label(btns, text="Search", bg=CLR["white"]).pack(side="right", padx=(8, 4))
        search = tk.Entry(btns, textvariable=self.grp_search, width=24)
        search.pack(side="right")
        search.bind("<KeyRelease>", lambda _e: self._load_groups())

        cols = ("id", "name", "parent", "nature", "description")
        self.grp_tree = ttk.Treeview(f, columns=cols, show="headings", style="Accounts.Treeview")
        for c, h, w in zip(cols, ("ID", "Group Name", "Parent Group", "Nature", "Description"), (60, 220, 180, 120, 340)):
            self.grp_tree.heading(c, text=h)
            self.grp_tree.column(c, width=w, anchor="w" if c in ("name", "parent", "description") else "center")
        self.grp_tree.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.grp_tree.bind("<<TreeviewSelect>>", self._select_group)
        self.grp_tree.bind("<Button-1>", lambda _e: self.grp_tree.focus_set(), add="+")
        self.grp_tree.bind("<KeyPress>", lambda e: self._tree_first_letter(e, self.grp_tree, 1))

    def _load_groups(self):
        for item in self.grp_tree.get_children():
            self.grp_tree.delete(item)
        q = f"%{self.grp_search.get().strip()}%"
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            """
            SELECT g.id, g.name, COALESCE(p.name,''), g.type, COALESCE(g.description,'')
            FROM coa g
            LEFT JOIN coa p ON p.id = g.parent_id
            WHERE COALESCE(g.is_group,0)=1 AND (g.name LIKE ? OR COALESCE(g.description,'') LIKE ?)
            ORDER BY g.name
            """,
            (q, q),
        )
        for row in cur.fetchall():
            self.grp_tree.insert("", "end", values=tuple(row))
        cur.close()

    def _select_group(self, _event=None):
        sel = self.grp_tree.selection()
        if not sel:
            return
        vals = self.grp_tree.item(sel[0], "values")
        self.selected_group_id = int(vals[0])
        self.grp_name.set(vals[1])
        self.grp_parent.set(vals[2])
        self.grp_nature.set(vals[3])
        self.grp_desc.set(vals[4])

    def _save_group(self):
        name = self.grp_name.get().strip()
        if not name:
            messagebox.showwarning("Ledger Groups", "Group name is required.")
            return
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        parent_id = self._group_map().get(self.grp_parent.get())
        try:
            if self.selected_group_id:
                cur.execute(
                    "UPDATE coa SET name=?, parent_id=?, type=?, description=? WHERE id=?",
                    (name, parent_id, self.grp_nature.get(), self.grp_desc.get().strip(), self.selected_group_id),
                )
            else:
                cur.execute(
                    "INSERT INTO coa (code, name, type, parent_id, description, is_group, is_active) "
                    "VALUES (?,?,?,?,?,1,0)",
                    (self._next_code(cur, "G"), name, self.grp_nature.get(), parent_id, self.grp_desc.get().strip()),
                )
            conn.commit()
            self._clear_group()
            self._refresh_all()
        except Exception as exc:
            messagebox.showerror("Ledger Groups", str(exc))
        finally:
            cur.close()

    def _delete_group(self):
        if not self.selected_group_id:
            messagebox.showwarning("Ledger Groups", "Select a group first.")
            return
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM coa WHERE parent_id=?", (self.selected_group_id,))
        if cur.fetchone()[0]:
            messagebox.showwarning("Ledger Groups", "This group has child groups or ledgers.")
            cur.close()
            return
        if messagebox.askyesno("Delete Group", "Delete selected ledger group?"):
            cur.execute("DELETE FROM coa WHERE id=? AND COALESCE(is_group,0)=1", (self.selected_group_id,))
            conn.commit()
            self._clear_group()
            self._refresh_all()
        cur.close()

    def _clear_group(self):
        self.selected_group_id = None
        self.grp_name.set("")
        self.grp_parent.set("")
        self.grp_nature.set("Asset")
        self.grp_desc.set("")
        self.grp_tree.selection_remove(self.grp_tree.selection())

    def _tab_ledgers(self, nb):
        f = self._frame(nb)
        nb.add(f, text="Ledgers")

        form = self._card(f)
        form.pack(fill="x", padx=16, pady=12)
        self.led_name = tk.StringVar()
        self.led_group = tk.StringVar()
        self.led_opening = tk.StringVar(value="0")
        self.led_drcr = tk.StringVar(value="Dr")
        self.led_address = tk.StringVar()
        self.led_mobile = tk.StringVar()
        self.led_gst = tk.StringVar()
        self.led_pan = tk.StringVar()
        self.led_email = tk.StringVar()
        self.led_cash = tk.IntVar(value=0)
        self.led_bank = tk.IntVar(value=0)
        self.led_party = tk.IntVar(value=0)
        self.led_active = tk.IntVar(value=1)
        self.led_search = tk.StringVar()

        rows = [
            ("Ledger Name", self.led_name, "entry", 28),
            ("Group Name", self.led_group, "group", 26),
            ("Opening Balance", self.led_opening, "entry", 14),
            ("Dr / Cr", self.led_drcr, "drcr", 8),
            ("Address", self.led_address, "entry", 34),
            ("Mobile", self.led_mobile, "entry", 16),
            ("GST No", self.led_gst, "entry", 20),
            ("PAN No", self.led_pan, "entry", 16),
            ("Email", self.led_email, "entry", 28),
        ]
        for i, (label, var, kind, width) in enumerate(rows):
            tk.Label(form, text=label, bg=CLR["white"], font=("Segoe UI", 9, "bold")).grid(
                row=i // 2, column=(i % 2) * 2, sticky="w", padx=10, pady=6
            )
            if kind == "group":
                self.led_group_cb = ttk.Combobox(form, textvariable=var, width=width, state="readonly")
                self.led_group_cb.grid(row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=6)
            elif kind == "drcr":
                ttk.Combobox(form, textvariable=var, values=BALANCE_TYPES, width=width, state="readonly").grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=6
                )
            else:
                tk.Entry(form, textvariable=var, width=width).grid(
                    row=i // 2, column=(i % 2) * 2 + 1, sticky="w", padx=8, pady=6
                )

        checks = tk.Frame(form, bg=CLR["white"])
        checks.grid(row=5, column=0, columnspan=4, sticky="w", padx=8, pady=6)
        for text, var in [
            ("Cash Ledger", self.led_cash),
            ("Bank Ledger", self.led_bank),
            ("Party Ledger", self.led_party),
            ("Active", self.led_active),
        ]:
            tk.Checkbutton(checks, text=text, variable=var, bg=CLR["white"]).pack(side="left", padx=8)

        btns = tk.Frame(form, bg=CLR["white"])
        btns.grid(row=6, column=0, columnspan=4, sticky="ew", padx=8, pady=8)
        self._button(btns, "Add", self._save_ledger, CLR["success"]).pack(side="left", padx=4)
        self._button(btns, "Edit", self._save_ledger).pack(side="left", padx=4)
        self._button(btns, "Delete", self._delete_ledger, CLR["danger"]).pack(side="left", padx=4)
        self._button(btns, "Clear", self._clear_ledger, CLR["warning"]).pack(side="left", padx=4)
        tk.Label(btns, text="Search", bg=CLR["white"]).pack(side="right", padx=(8, 4))
        search = tk.Entry(btns, textvariable=self.led_search, width=24)
        search.pack(side="right")
        search.bind("<KeyRelease>", lambda _e: self._load_ledgers())

        cols = ("id", "code", "name", "group", "nature", "opening", "drcr", "cash", "bank", "party", "active")
        self.led_tree = ttk.Treeview(f, columns=cols, show="headings", style="Accounts.Treeview")
        headings = ("ID", "Code", "Ledger Name", "Group", "Nature", "Opening", "Dr/Cr", "Cash", "Bank", "Party", "Active")
        widths = (50, 70, 190, 160, 90, 90, 60, 55, 55, 55, 60)
        for c, h, w in zip(cols, headings, widths):
            self.led_tree.heading(c, text=h)
            self.led_tree.column(c, width=w, anchor="w" if c in ("name", "group") else "center")
        self.led_tree.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.led_tree.bind("<<TreeviewSelect>>", self._select_ledger)
        self.led_tree.bind("<Button-1>", lambda _e: self.led_tree.focus_set(), add="+")
        self.led_tree.bind("<KeyPress>", lambda e: self._tree_first_letter(e, self.led_tree, 2))

    def _load_ledgers(self):
        for item in self.led_tree.get_children():
            self.led_tree.delete(item)
        q = f"%{self.led_search.get().strip()}%"
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            """
            SELECT l.id, l.code, l.name, COALESCE(g.name,''), l.type,
                   COALESCE(l.opening_balance,0), COALESCE(l.opening_balance_type,'Dr'),
                   COALESCE(l.is_cash_ledger,0), COALESCE(l.is_bank_ledger,0),
                   COALESCE(l.is_party_ledger,0), COALESCE(l.is_active,1)
            FROM coa l
            LEFT JOIN coa g ON g.id = l.parent_id
            WHERE COALESCE(l.is_group,0)=0 AND (l.name LIKE ? OR l.code LIKE ? OR COALESCE(g.name,'') LIKE ?)
            ORDER BY l.name
            """,
            (q, q, q),
        )
        for r in cur.fetchall():
            self.led_tree.insert(
                "",
                "end",
                values=(r[0], r[1], r[2], r[3], r[4], f"{float(r[5] or 0):.2f}", r[6],
                        "Yes" if r[7] else "No", "Yes" if r[8] else "No",
                        "Yes" if r[9] else "No", "Yes" if r[10] else "No"),
            )
        cur.close()

    def _select_ledger(self, _event=None):
        sel = self.led_tree.selection()
        if not sel:
            return
        ledger_id = int(self.led_tree.item(sel[0], "values")[0])
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            """
            SELECT l.id, l.name, COALESCE(g.name,''), COALESCE(l.opening_balance,0),
                   COALESCE(l.opening_balance_type,'Dr'), COALESCE(l.address,''),
                   COALESCE(l.mobile,''), COALESCE(l.gst_no,''), COALESCE(l.pan_no,''),
                   COALESCE(l.email,''), COALESCE(l.is_cash_ledger,0),
                   COALESCE(l.is_bank_ledger,0), COALESCE(l.is_party_ledger,0),
                   COALESCE(l.is_active,1)
            FROM coa l LEFT JOIN coa g ON g.id = l.parent_id WHERE l.id=?
            """,
            (ledger_id,),
        )
        r = cur.fetchone()
        cur.close()
        if not r:
            return
        self.selected_ledger_id = r[0]
        self.led_name.set(r[1])
        self.led_group.set(r[2])
        self.led_opening.set(str(r[3] or 0))
        self.led_drcr.set(r[4] or "Dr")
        self.led_address.set(r[5])
        self.led_mobile.set(r[6])
        self.led_gst.set(r[7])
        self.led_pan.set(r[8])
        self.led_email.set(r[9])
        self.led_cash.set(1 if r[10] else 0)
        self.led_bank.set(1 if r[11] else 0)
        self.led_party.set(1 if r[12] else 0)
        self.led_active.set(1 if r[13] else 0)

    def _save_ledger(self):
        name = self.led_name.get().strip()
        if not name:
            messagebox.showwarning("Ledgers", "Ledger name is required.")
            return
        try:
            opening = abs(float(self.led_opening.get() or 0))
        except ValueError:
            messagebox.showwarning("Ledgers", "Opening balance must be numeric.")
            return
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        parent_id = self._group_map().get(self.led_group.get())
        try:
            if self.selected_ledger_id:
                cur.execute(
                    """
                    UPDATE coa SET name=?, parent_id=?, opening_balance=?, opening_balance_type=?,
                    address=?, mobile=?, gst_no=?, pan_no=?, email=?, is_cash_ledger=?,
                    is_bank_ledger=?, is_party_ledger=?, is_active=? WHERE id=?
                    """,
                    (
                        name, parent_id, opening, self.led_drcr.get(), self.led_address.get().strip(),
                        self.led_mobile.get().strip(), self.led_gst.get().strip(), self.led_pan.get().strip(),
                        self.led_email.get().strip(), self.led_cash.get(), self.led_bank.get(),
                        self.led_party.get(), self.led_active.get(), self.selected_ledger_id,
                    ),
                )
            else:
                nature = "Asset"
                if parent_id:
                    cur.execute("SELECT type FROM coa WHERE id=?", (parent_id,))
                    row = cur.fetchone()
                    nature = row[0] if row else nature
                cur.execute(
                    """
                    INSERT INTO coa (code, name, type, parent_id, opening_balance, opening_balance_type,
                    address, mobile, gst_no, pan_no, email, is_group, is_cash_ledger, is_bank_ledger,
                    is_party_ledger, is_active) VALUES (?,?,?,?,?,?,?,?,?,?,?,0,?,?,?,?)
                    """,
                    (
                        self._next_code(cur, "L"), name, nature, parent_id, opening, self.led_drcr.get(),
                        self.led_address.get().strip(), self.led_mobile.get().strip(), self.led_gst.get().strip(),
                        self.led_pan.get().strip(), self.led_email.get().strip(), self.led_cash.get(),
                        self.led_bank.get(), self.led_party.get(), self.led_active.get(),
                    ),
                )
            post_opening_balances(conn._conn if hasattr(conn, "_conn") else conn)
            conn.commit()
            self._clear_ledger()
            self._refresh_all()
        except Exception as exc:
            messagebox.showerror("Ledgers", str(exc))
        finally:
            cur.close()

    def _delete_ledger(self):
        if not self.selected_ledger_id:
            messagebox.showwarning("Ledgers", "Select a ledger first.")
            return
        if not messagebox.askyesno("Delete Ledger", "Delete selected ledger? Ledgers with entries will be made inactive."):
            return
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM journal_lines WHERE account_id=?", (self.selected_ledger_id,))
        has_entries = cur.fetchone()[0] > 0
        if has_entries:
            cur.execute("UPDATE coa SET is_active=0 WHERE id=?", (self.selected_ledger_id,))
        else:
            cur.execute("DELETE FROM coa WHERE id=? AND COALESCE(is_group,0)=0", (self.selected_ledger_id,))
        post_opening_balances(conn._conn if hasattr(conn, "_conn") else conn)
        conn.commit()
        cur.close()
        self._clear_ledger()
        self._refresh_all()

    def _clear_ledger(self):
        self.selected_ledger_id = None
        self.led_name.set("")
        self.led_group.set("")
        self.led_opening.set("0")
        self.led_drcr.set("Dr")
        self.led_address.set("")
        self.led_mobile.set("")
        self.led_gst.set("")
        self.led_pan.set("")
        self.led_email.set("")
        self.led_cash.set(0)
        self.led_bank.set(0)
        self.led_party.set(0)
        self.led_active.set(1)
        self.led_tree.selection_remove(self.led_tree.selection())

    def _tab_cash_bank(self, nb):
        f = self._frame(nb)
        nb.add(f, text="Cash / Bank Ledgers")
        top = self._card(f)
        top.pack(fill="x", padx=16, pady=12)
        self._button(top, "Create Cash Ledger", lambda: self._quick_cash_bank("New Cash Ledger", "Cash-in-Hand", 1, 0), CLR["success"]).pack(side="left", padx=8, pady=10)
        self._button(top, "Create Bank Ledger", lambda: self._quick_cash_bank("New Bank Ledger", "Bank Accounts", 0, 1), CLR["accent"]).pack(side="left", padx=8, pady=10)
        self._button(top, "Refresh", self._load_cash_bank, CLR["warning"]).pack(side="right", padx=8, pady=10)

        cols = ("id", "code", "name", "group", "cash", "bank", "active")
        self.cash_bank_tree = ttk.Treeview(f, columns=cols, show="headings", style="Accounts.Treeview")
        for c, h, w in zip(cols, ("ID", "Code", "Ledger", "Group", "Cash", "Bank", "Active"), (60, 90, 240, 180, 70, 70, 70)):
            self.cash_bank_tree.heading(c, text=h)
            self.cash_bank_tree.column(c, width=w, anchor="w" if c in ("name", "group") else "center")
        self.cash_bank_tree.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.cash_bank_tree.bind("<Button-1>", lambda _e: self.cash_bank_tree.focus_set(), add="+")
        self.cash_bank_tree.bind("<KeyPress>", lambda e: self._tree_first_letter(e, self.cash_bank_tree, 2))

    def _quick_cash_bank(self, base_name, group_name, is_cash, is_bank):
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        group_id = self._group_map().get(group_name)
        cur.execute("SELECT type FROM coa WHERE id=?", (group_id,))
        row = cur.fetchone()
        nature = row[0] if row else "Asset"
        cur.execute(
            "INSERT INTO coa (code, name, type, parent_id, is_group, is_active, is_cash_ledger, is_bank_ledger) "
            "VALUES (?,?,?,?,0,1,?,?)",
            (self._next_code(cur, "L"), base_name, nature, group_id, is_cash, is_bank),
        )
        conn.commit()
        cur.close()
        self._refresh_all()
        messagebox.showinfo("Cash / Bank Ledgers", f"{base_name} created. Rename it in the Ledgers tab.")

    def _load_cash_bank(self):
        for item in self.cash_bank_tree.get_children():
            self.cash_bank_tree.delete(item)
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            """
            SELECT l.id, l.code, l.name, COALESCE(g.name,''), COALESCE(l.is_cash_ledger,0),
                   COALESCE(l.is_bank_ledger,0), COALESCE(l.is_active,1)
            FROM coa l LEFT JOIN coa g ON g.id=l.parent_id
            WHERE COALESCE(l.is_group,0)=0 AND (COALESCE(l.is_cash_ledger,0)=1 OR COALESCE(l.is_bank_ledger,0)=1)
            ORDER BY l.is_bank_ledger, l.name
            """
        )
        for r in cur.fetchall():
            self.cash_bank_tree.insert(
                "", "end",
                values=(r[0], r[1], r[2], r[3], "Yes" if r[4] else "No", "Yes" if r[5] else "No", "Yes" if r[6] else "No"),
            )
        cur.close()

    def _tab_opening_balances(self, nb):
        f = self._frame(nb)
        nb.add(f, text="Opening Balances")
        top = self._card(f)
        top.pack(fill="x", padx=16, pady=12)
        self.opening_name = tk.StringVar()
        self.opening_amount = tk.StringVar(value="0")
        self.opening_type = tk.StringVar(value="Dr")
        tk.Label(top, text="Ledger", bg=CLR["white"], font=("Segoe UI", 9, "bold")).pack(side="left", padx=(10, 4))
        tk.Entry(top, textvariable=self.opening_name, state="readonly", width=28).pack(side="left", padx=4, pady=10)
        tk.Label(top, text="Opening", bg=CLR["white"], font=("Segoe UI", 9, "bold")).pack(side="left", padx=(14, 4))
        tk.Entry(top, textvariable=self.opening_amount, width=14).pack(side="left", padx=4)
        ttk.Combobox(top, textvariable=self.opening_type, values=BALANCE_TYPES, width=6, state="readonly").pack(side="left", padx=4)
        self._button(top, "Save Opening Balance", self._save_opening_balance, CLR["success"]).pack(side="left", padx=10)
        self._button(top, "Post Opening Balances", self._post_openings_from_ui, CLR["accent"]).pack(side="right", padx=10)

        cols = ("nature", "dr", "cr", "active")
        self.opening_tree = ttk.Treeview(f, columns=cols, show="tree headings", style="Accounts.Treeview")
        self.opening_tree.heading("#0", text="Ledger Tree")
        self.opening_tree.column("#0", width=360, anchor="w")
        for c, h, w in zip(cols, ("Nature", "Opening Dr", "Opening Cr", "Active"), (110, 120, 120, 80)):
            self.opening_tree.heading(c, text=h)
            self.opening_tree.column(c, width=w, anchor="center")
        self.opening_tree.pack(fill="both", expand=True, padx=16, pady=(0, 12))
        self.opening_tree.bind("<<TreeviewSelect>>", self._select_opening)
        self.opening_tree.bind("<Button-1>", lambda _e: self.opening_tree.focus_set(), add="+")
        self.opening_tree.bind("<KeyPress>", lambda e: self._tree_first_letter(e, self.opening_tree))

    def _load_opening_tree(self):
        for item in self.opening_tree.get_children():
            self.opening_tree.delete(item)
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute("SELECT id, name, type FROM coa WHERE COALESCE(is_group,0)=1 ORDER BY name")
        group_nodes = {}
        for gid, name, nature in cur.fetchall():
            group_nodes[gid] = self.opening_tree.insert("", "end", iid=f"group:{gid}", text=name, values=(nature, "", "", ""))
        cur.execute(
            """
            SELECT id, name, type, parent_id, COALESCE(opening_balance,0),
                   COALESCE(opening_balance_type,'Dr'), COALESCE(is_active,1)
            FROM coa WHERE COALESCE(is_group,0)=0 ORDER BY name
            """
        )
        for lid, name, nature, parent_id, opening, drcr, active in cur.fetchall():
            parent = group_nodes.get(parent_id, "")
            dr = f"{float(opening):.2f}" if str(drcr).lower() == "dr" and float(opening or 0) else ""
            cr = f"{float(opening):.2f}" if str(drcr).lower() == "cr" and float(opening or 0) else ""
            self.opening_tree.insert(parent, "end", iid=f"ledger:{lid}", text=name, values=(nature, dr, cr, "Yes" if active else "No"))
        cur.close()

    def _select_opening(self, _event=None):
        sel = self.opening_tree.selection()
        if not sel or not sel[0].startswith("ledger:"):
            return
        ledger_id = int(sel[0].split(":", 1)[1])
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            "SELECT name, COALESCE(opening_balance,0), COALESCE(opening_balance_type,'Dr') FROM coa WHERE id=?",
            (ledger_id,),
        )
        row = cur.fetchone()
        cur.close()
        if row:
            self.selected_opening_ledger_id = ledger_id
            self.opening_name.set(row[0])
            self.opening_amount.set(str(row[1] or 0))
            self.opening_type.set(row[2] or "Dr")

    def _save_opening_balance(self):
        if not self.selected_opening_ledger_id:
            messagebox.showwarning("Opening Balance", "Select a ledger from the tree.")
            return
        try:
            amount = abs(float(self.opening_amount.get() or 0))
        except ValueError:
            messagebox.showwarning("Opening Balance", "Opening balance must be numeric.")
            return
        conn = self._conn()
        if not conn:
            return
        cur = conn.cursor()
        cur.execute(
            "UPDATE coa SET opening_balance=?, opening_balance_type=? WHERE id=?",
            (amount, self.opening_type.get(), self.selected_opening_ledger_id),
        )
        post_opening_balances(conn._conn if hasattr(conn, "_conn") else conn)
        conn.commit()
        cur.close()
        self._refresh_all()

    def _post_openings_from_ui(self):
        conn = self._conn()
        if not conn:
            return
        try:
            post_opening_balances(conn._conn if hasattr(conn, "_conn") else conn)
            conn.commit()
            self._refresh_all()
            messagebox.showinfo("Opening Balance", "Opening balances posted to accounts.")
        except Exception as exc:
            messagebox.showerror("Opening Balance", str(exc))

    def _refresh_group_combos(self):
        names = [name for _gid, name in self._group_options()]
        self.grp_parent_cb["values"] = [""] + names
        self.led_group_cb["values"] = names

    def _refresh_all(self):
        self._refresh_group_combos()
        self._load_groups()
        self._load_ledgers()
        self._load_cash_bank()
        self._load_opening_tree()
