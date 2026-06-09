"""
menu_setup.py  –  Hotel Management System
Menu Item Setup — Popup Dialog Style
- Exactly like screenshot
- Buttons on RIGHT side
- Add/Edit/Delete/Ok/Cancel
- First/Next/Prior/Last/Find/Print
- Linked with KOT module
- Call: MenuSetupDialog(parent, get_conn)
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
import tempfile, os

CLR = {
    "hdr":      "#1B2A4A",
    "bg":       "#ECF0F1",
    "white":    "#FFFFFF",
    "dark":     "#2C3E50",
    "muted":    "#7F8FA6",
    "accent":   "#4A90D9",
    "success":  "#27AE60",
    "danger":   "#E74C3C",
    "warning":  "#F39C12",
    "border":   "#BDC3C7",
    "input":    "#FFFFFF",
    "dis_bg":   "#F0F0F0",
    "dis_fg":   "#999999",
}


# ══════════════════════════════════════════════
#  show() — main.py se call hoga
# ══════════════════════════════════════════════
def show(parent, current_user, get_conn):
    """main.py navigate karta hai yahan."""
    for w in parent.winfo_children():
        w.destroy()
    MenuSetupFrame(
        parent, current_user, get_conn)


# ══════════════════════════════════════════════
#  Dialog — KOT ya kisi bhi jagah se call karo
# ══════════════════════════════════════════════
def open_dialog(parent, get_conn,
                current_user=None):
    """
    Popup dialog kholo anywhere from.
    MenuSetupDialog(root, get_conn)
    """
    MenuSetupDialog(parent, get_conn,
                    current_user)


# ══════════════════════════════════════════════
#  Ensure Tables
# ══════════════════════════════════════════════
def ensure_tables(get_conn):
    conn = get_conn()
    if not conn:
        return
    try:
        cur = conn.cursor()

        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            menu_categories (
                id          SERIAL
                                PRIMARY KEY,
                name        VARCHAR(100)
                                UNIQUE NOT NULL,
                description TEXT
            )
        """)

        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            menu_items (
                id               SERIAL
                                     PRIMARY KEY,
                category_id      INTEGER
                    REFERENCES
                    menu_categories(id),
                menu_code        VARCHAR(20),
                item_name        VARCHAR(150)
                                     NOT NULL,
                item_type        VARCHAR(20)
                                DEFAULT 'Veg',
                r_rate           NUMERIC(10,2)
                                DEFAULT 0,
                rs_rate          NUMERIC(10,2)
                                DEFAULT 0,
                k_rate           NUMERIC(10,2)
                                DEFAULT 0,
                tax_pct          NUMERIC(5,2)
                                DEFAULT 0,
                discount_allowed BOOLEAN
                                DEFAULT TRUE,
                available        BOOLEAN
                                DEFAULT TRUE,
                price            NUMERIC(10,2)
                                DEFAULT 0
            )
        """)

        conn.commit()

        # Seed default groups
        cur.execute(
            "SELECT COUNT(*) "
            "FROM menu_categories")
        if cur.fetchone()[0] == 0:
            groups = [
                "Starters",
                "Main Course",
                "Rice",
                "Breads",
                "Beverages",
                "Desserts",
                "Egg Item",
                "Non-Veg",
                "Chinese",
                "South Indian",
                "Soups",
                "Salads",
            ]
            for g in groups:
                cur.execute(
                    "INSERT INTO"
                    " menu_categories(name)"
                    " VALUES(%s)"
                    " ON CONFLICT(name)"
                    " DO NOTHING",
                    (g,))
            conn.commit()

        cur.close()
        conn.close()
    except Exception as e:
        print(f"menu tables: {e}")
        try:
            conn.rollback()
            conn.close()
        except:
            pass


# ══════════════════════════════════════════════
#  Core UI Class (shared by Frame + Dialog)
# ══════════════════════════════════════════════
class MenuSetupCore:

    def _build_core(self, container,
                    get_conn,
                    current_user=None):
        self.get_conn     = get_conn
        self.current_user = current_user
        self._records     = []
        self._cur_idx     = -1
        self._mode        = "view"

        ensure_tables(get_conn)

        # ── TOP: Title bar ────────────────
        hdr = tk.Frame(container,
                       bg=CLR["hdr"],
                       height=36)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)

        tk.Label(hdr,
                 text="🍴  Menu Setup",
                 font=("Arial", 11, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(side="left",
                        padx=12, pady=6)

        self.lbl_counter = tk.Label(
            hdr,
            text="Record: 0 / 0",
            font=("Arial", 9),
            bg=CLR["hdr"],
            fg="#AED6F1")
        self.lbl_counter.pack(
            side="right", padx=12)

        # ── MAIN: form LEFT + buttons RIGHT
        body = tk.Frame(container,
                        bg=CLR["bg"])
        body.pack(fill="both", expand=True)

        # LEFT: form + list
        left = tk.Frame(body, bg=CLR["bg"])
        left.pack(side="left",
                  fill="both", expand=True)

        # RIGHT: buttons
        right = tk.Frame(body,
                         bg="#D5D8DC",
                         width=100,
                         highlightbackground=
                         CLR["border"],
                         highlightthickness=2)
        right.pack(side="right",
                   fill="y")
        right.pack_propagate(False)

        self._build_form(left)
        self._build_buttons(right)
        self._build_list(left)

        # Load data
        self._load_all()

    # ── FORM ──────────────────────────────
    def _build_form(self, parent):
        card = tk.Frame(parent,
                        bg=CLR["white"],
                        highlightbackground=
                        CLR["border"],
                        highlightthickness=1)
        card.pack(fill="x",
                  padx=8, pady=(8, 4))

        def flbl(text, r, c):
            tk.Label(card, text=text,
                     font=("Arial", 10),
                     bg=CLR["white"],
                     fg=CLR["dark"],
                     anchor="e", width=11
                     ).grid(row=r, column=c,
                            sticky="e",
                            padx=(10, 4),
                            pady=4)

        def fent(var, r, c, w=18,
                 just="left"):
            e = tk.Entry(
                card,
                textvariable=var,
                font=("Courier New", 10),
                width=w,
                bg=CLR["dis_bg"],
                fg=CLR["dark"],
                disabledbackground=
                CLR["dis_bg"],
                disabledforeground=
                CLR["dis_fg"],
                relief="sunken", bd=2,
                justify=just,
                state="disabled")
            e.grid(row=r, column=c,
                   sticky="w",
                   padx=(0, 8), pady=4)
            return e

        for c in range(6):
            card.columnconfigure(c, weight=1)

        # Row 0 — Group
        flbl("Group", 0, 0)
        self.v_group = tk.StringVar()
        self.cb_group = ttk.Combobox(
            card,
            textvariable=self.v_group,
            font=("Arial", 10),
            width=30, state="disabled")
        self.cb_group.grid(
            row=0, column=1,
            columnspan=5, sticky="w",
            padx=(0, 8), pady=4)

        # Row 1 — Menu Code
        flbl("Menu Code", 1, 0)
        self.v_code = tk.StringVar()
        self.e_code = fent(
            self.v_code, 1, 1,
            w=8, just="right")

        # Item Type
        tk.Label(card, text="Item Type",
                 font=("Arial", 10),
                 bg=CLR["white"],
                 fg=CLR["dark"],
                 anchor="e", width=9
                 ).grid(row=1, column=2,
                        sticky="e",
                        padx=(8, 4), pady=4)
        self.v_type = tk.StringVar(
            value="Veg")
        self.cb_type = ttk.Combobox(
            card,
            textvariable=self.v_type,
            values=["Veg",
                    "Non-Veg", "Egg"],
            font=("Arial", 10),
            width=10, state="disabled")
        self.cb_type.grid(
            row=1, column=3,
            sticky="w",
            padx=(0, 8), pady=4)

        # Row 2 — Name
        flbl("Name", 2, 0)
        self.v_name = tk.StringVar()
        self.e_name = fent(
            self.v_name, 2, 1, w=40)
        self.e_name.grid(
            row=2, column=1,
            columnspan=5, sticky="ew",
            padx=(0, 8), pady=4)

        # Row 3 — R.Rate
        flbl("R. Rate", 3, 0)
        self.v_rrate = tk.StringVar(
            value="0.00")
        self.e_rrate = fent(
            self.v_rrate, 3, 1,
            w=10, just="right")

        # R.S.Rate
        tk.Label(card, text="R.S.Rate",
                 font=("Arial", 10),
                 bg=CLR["white"],
                 fg=CLR["dark"],
                 anchor="e", width=9
                 ).grid(row=3, column=2,
                        sticky="e",
                        padx=(8, 4), pady=4)
        self.v_rsrate = tk.StringVar(
            value="0.00")
        self.e_rsrate = fent(
            self.v_rsrate, 3, 3,
            w=10, just="right")

        # Row 4 — K.Rate + Tax + Discount
        flbl("K. Rate", 4, 0)
        self.v_krate = tk.StringVar(
            value="0.00")
        self.e_krate = fent(
            self.v_krate, 4, 1,
            w=10, just="right")

        tk.Label(card, text="Tax %",
                 font=("Arial", 10),
                 bg=CLR["white"],
                 fg=CLR["dark"],
                 anchor="e", width=9
                 ).grid(row=4, column=2,
                        sticky="e",
                        padx=(8, 4), pady=4)
        self.v_tax = tk.StringVar(
            value="0.00")
        self.e_tax = fent(
            self.v_tax, 4, 3,
            w=7, just="right")

        self.v_disc = tk.BooleanVar(
            value=False)
        self.chk_disc = tk.Checkbutton(
            card,
            text="Discount Not Allowed",
            variable=self.v_disc,
            font=("Arial", 9),
            bg=CLR["white"],
            fg=CLR["dark"],
            activebackground=CLR["white"],
            state="disabled",
            cursor="hand2")
        self.chk_disc.grid(
            row=4, column=4,
            columnspan=2, sticky="w",
            padx=(12, 0), pady=4)

        # Row 5 — Available
        flbl("Available", 5, 0)
        self.v_avail = tk.BooleanVar(
            value=True)
        self.chk_avail = tk.Checkbutton(
            card,
            text="Yes (Show in KOT)",
            variable=self.v_avail,
            font=("Arial", 9),
            bg=CLR["white"],
            fg=CLR["dark"],
            activebackground=CLR["white"],
            state="disabled",
            cursor="hand2")
        self.chk_avail.grid(
            row=5, column=1,
            columnspan=2, sticky="w",
            padx=(0, 8), pady=4)

        # All entry widgets for Tab order
        self._entries = [
            self.cb_group,
            self.e_code,
            self.cb_type,
            self.e_name,
            self.e_rrate,
            self.e_rsrate,
            self.e_krate,
            self.e_tax,
        ]
        for i, w in enumerate(self._entries):
            nxt = self._entries[
                (i+1) % len(self._entries)]
            w.bind("<Tab>",
                   lambda e, n=nxt:
                   (n.focus_set(), "break")[1])
            w.bind("<Return>",
                   lambda e, n=nxt:
                   (n.focus_set(), "break")[1])

    # ── BUTTONS RIGHT ─────────────────────
    def _build_buttons(self, parent):
        def btn(text, icon, cmd,
                bg="#D4E6F1",
                fg=CLR["dark"]):
            f = tk.Frame(parent,
                         bg=bg,
                         highlightbackground=
                         "#95A5A6",
                         highlightthickness=1,
                         cursor="hand2",
                         width=110)
            f.pack(fill="x",
                   padx=6, pady=4,
                   ipady=4)
            f.pack_propagate(False)

            il = tk.Label(
                f, text=icon,
                font=("Arial", 18),
                bg=bg, fg=fg,
                cursor="hand2")
            il.pack(pady=(6, 0))

            tl = tk.Label(
                f, text=text,
                font=("Arial", 10, "bold"),
                bg=bg, fg=fg,
                cursor="hand2")
            tl.pack(pady=(2, 6))

            orig_bg = bg
            for w in [f, il, tl]:
                w.bind(
                    "<Button-1>",
                    lambda e, c=cmd: c())
                w.bind(
                    "<Enter>",
                    lambda e, fr=f:
                    fr.config(
                        bg="#AED6F1"))
                w.bind(
                    "<Leave>",
                    lambda e,
                           fr=f,
                           b=orig_bg:
                    fr.config(bg=b))
            return f

        # CRUD buttons
        btn("Add",    "🗋", self._add,
            bg="#FADBD8")
        btn("Edit",   "✏️",  self._edit,
            bg="#D4E6F1")
        btn("Delete", "🗑",  self._delete,
            bg="#FADBD8")
        btn("Ok",     "✔",  self._ok,
            bg="#D5F5E3")
        btn("Cancel", "↩",  self._cancel,
            bg="#FEF9E7")

        # Divider
        tk.Frame(parent, bg=CLR["border"],
                 height=3
                 ).pack(fill="x",
                        padx=6, pady=6)

        # Navigation buttons
        btn("First",  "⏮", self._first)
        btn("Next",   "▶", self._next)
        btn("Prior",  "◀", self._prior)
        btn("Last",   "⏭", self._last)

        # Divider
        tk.Frame(parent, bg=CLR["border"],
                 height=4
                 ).pack(fill="x",
                        padx=6, pady=6)

        
        # Utility buttons
        btn("Find",   "🔍", self._find)
        btn("Print",  "🖨", self._print)

    # ── LIST ──────────────────────────────
    def _build_list(self, parent):
        # Search bar
        sf = tk.Frame(parent, bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=8, pady=(0, 4))

        tk.Label(sf, text="🔍",
                 font=("Arial", 10),
                 bg=CLR["white"]
                 ).pack(side="left",
                        padx=(8, 2), pady=5)

        self.v_search = tk.StringVar()
        self.v_search.trace(
            "w",
            lambda *a: self._search())
        tk.Entry(sf,
                 textvariable=self.v_search,
                 font=("Arial", 10), width=22,
                 bg=CLR["input"],
                 relief="sunken", bd=2
                 ).pack(side="left",
                        padx=4, ipady=3)

        self.lbl_total = tk.Label(
            sf,
            text="Total: 0",
            font=("Arial", 9),
            bg=CLR["white"],
            fg=CLR["muted"])
        self.lbl_total.pack(
            side="right", padx=10)

        # Group filter
        tk.Label(sf, text="Group:",
                 font=("Arial", 9),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",
                        padx=(12, 3))
        self.v_grp_filter = tk.StringVar(
            value="All")
        self.cb_grp_filter = ttk.Combobox(
            sf,
            textvariable=self.v_grp_filter,
            state="readonly",
            font=("Arial", 9), width=14)
        self.cb_grp_filter.pack(
            side="left", padx=4)
        self.cb_grp_filter.bind(
            "<<ComboboxSelected>>",
            lambda e: self._search())

        # Treeview
        tf = tk.Frame(parent, bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=8, pady=(0, 8))

        cols   = ("code", "name",
                  "group", "type",
                  "rrate", "rsrate",
                  "krate", "tax",
                  "avail")
        hdrs   = ("Code", "Item Name",
                  "Group", "Type",
                  "R.Rate", "R.S.Rate",
                  "K.Rate", "Tax%",
                  "Available")
        widths = (60, 180, 110, 70,
                  70, 70, 70, 55, 70)

        s = ttk.Style()
        s.configure("MS.Treeview",
                    background=CLR["white"],
                    fieldbackground=
                    CLR["white"],
                    rowheight=23,
                    font=("Arial", 9))
        s.configure(
            "MS.Treeview.Heading",
            background=CLR["hdr"],
            foreground="white",
            font=("Arial", 9, "bold"))
        s.map("MS.Treeview",
              background=[
                  ("selected", "#D6EAF8")],
              foreground=[
                  ("selected", CLR["dark"])])

        self.tree = ttk.Treeview(
            tf, columns=cols,
            show="headings",
            style="MS.Treeview",
            height=9)
        for c, h, w in zip(
                cols, hdrs, widths):
            self.tree.heading(c, text=h)
            self.tree.column(
                c, width=w,
                anchor="w"
                if c in ("name", "group")
                else "center")

        self.tree.tag_configure(
            "veg",
            background="#EAFAF1")
        self.tree.tag_configure(
            "nonveg",
            background="#FDEDEC")
        self.tree.tag_configure(
            "egg",
            background="#FEF9E7")
        self.tree.tag_configure(
            "alt",
            background="#EBF5FB")

        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=self.tree.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=self.tree.xview)
        self.tree.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0,
                       sticky="nsew")
        vsb.grid(row=0, column=1,
                 sticky="ns")
        hsb.grid(row=1, column=0,
                 sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        self.tree.bind(
            "<<TreeviewSelect>>",
            self._on_tree_select)
        self.tree.bind(
            "<Double-1>",
            lambda e: self._edit())

    # ══════════════════════════════════════
    #  DATA
    # ══════════════════════════════════════
    def _get_groups(self):
        conn = self.get_conn()
        if not conn:
            return []
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT name FROM"
                " menu_categories"
                " ORDER BY name")
            rows = [r[0]
                    for r in cur.fetchall()]
            cur.close(); conn.close()
            return rows
        except:
            return []

    def _load_all(self, search="",
                  grp_filter="All"):
        for r in self.tree.get_children():
            self.tree.delete(r)
        self._records = []

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            sql = """
                SELECT
                    mi.id,
                    COALESCE(
                        mi.menu_code,''),
                    mi.item_name,
                    COALESCE(mc.name,''),
                    COALESCE(
                        mi.item_type,'Veg'),
                    COALESCE(mi.r_rate,0),
                    COALESCE(mi.rs_rate,0),
                    COALESCE(mi.k_rate,0),
                    COALESCE(mi.tax_pct,0),
                    COALESCE(
                        mi.discount_allowed,
                        TRUE),
                    COALESCE(
                        mi.available,TRUE)
                FROM menu_items mi
                LEFT JOIN
                    menu_categories mc
                    ON mc.id=mi.category_id
                WHERE 1=1
            """
            params = []
            if search:
                sql += (
                    " AND (LOWER("
                    "mi.item_name)"
                    " LIKE %s"
                    " OR mi.menu_code"
                    " LIKE %s)")
                s = f"%{search.lower()}%"
                params += [s, s]

            if grp_filter != "All":
                sql += " AND mc.name=%s"
                params.append(grp_filter)

            sql += (" ORDER BY mc.name,"
                    " mi.menu_code,"
                    " mi.item_name")
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            self._records = list(rows)

            # Update group filter combo
            groups = self._get_groups()
            self.cb_grp_filter["values"] = \
                ["All"] + groups

            for i, row in enumerate(rows):
                itype = str(row[4])
                tag = (
                    "veg"
                    if itype == "Veg"
                    else "nonveg"
                    if itype == "Non-Veg"
                    else "egg"
                    if itype == "Egg"
                    else "alt"
                    if i % 2 == 0
                    else "")
                self.tree.insert(
                    "", "end",
                    values=(
                        row[1], row[2],
                        row[3], row[4],
                        f"{float(row[5]):.2f}",
                        f"{float(row[6]):.2f}",
                        f"{float(row[7]):.2f}",
                        f"{float(row[8]):.2f}",
                        "✅" if row[10]
                        else "❌"),
                    tags=(tag,))

            self.lbl_total.config(
                text=f"Total: "
                     f"{len(rows)} items")

            if (rows and
                    self._cur_idx < 0):
                self._cur_idx = 0
                self._show_rec(0)

            self._update_ctr()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _search(self):
        s = self.v_search.get().strip()
        g = self.v_grp_filter.get()
        self._load_all(s, g)

    def _show_rec(self, idx):
        if (not self._records or
                idx < 0 or
                idx >= len(self._records)):
            return
        self._cur_idx = idx
        row = self._records[idx]

        self.v_code.set(row[1])
        self.v_name.set(row[2])
        self.v_group.set(row[3])
        self.v_type.set(row[4])
        self.v_rrate.set(
            f"{float(row[5]):.2f}")
        self.v_rsrate.set(
            f"{float(row[6]):.2f}")
        self.v_krate.set(
            f"{float(row[7]):.2f}")
        self.v_tax.set(
            f"{float(row[8]):.2f}")
        self.v_disc.set(not bool(row[9]))
        self.v_avail.set(bool(row[10]))

        children = list(
            self.tree.get_children())
        if idx < len(children):
            iid = children[idx]
            self.tree.selection_set(iid)
            self.tree.see(iid)

        self._update_ctr()

    def _update_ctr(self):
        total = len(self._records)
        cur   = (self._cur_idx + 1
                 if self._records
                 else 0)
        self.lbl_counter.config(
            text=f"Record: {cur} / {total}")

    def _on_tree_select(self, event=None):
        sel = self.tree.selection()
        if not sel:
            return
        children = list(
            self.tree.get_children())
        if sel[0] in children:
            idx = children.index(sel[0])
            self._show_rec(idx)

    # ══════════════════════════════════════
    #  FORM STATE
    # ══════════════════════════════════════
    def _enable_form(self, yes=True):
        s1 = "normal" if yes else "disabled"
        s2 = "readonly" if yes else "disabled"
        bg = CLR["input"] if yes \
            else CLR["dis_bg"]
        fg = CLR["dark"] if yes \
            else CLR["dis_fg"]

        self.cb_group.config(state=s2)
        self.cb_type.config(state=s2)
        self.chk_disc.config(state=s1)
        self.chk_avail.config(state=s1)

        for e in [self.e_code,
                  self.e_name,
                  self.e_rrate,
                  self.e_rsrate,
                  self.e_krate,
                  self.e_tax]:
            e.config(state=s1,
                     bg=bg, fg=fg)

    def _clear_form(self):
        self.v_code.set("")
        self.v_name.set("")
        self.v_group.set("")
        self.v_type.set("Veg")
        self.v_rrate.set("0.00")
        self.v_rsrate.set("0.00")
        self.v_krate.set("0.00")
        self.v_tax.set("0.00")
        self.v_disc.set(False)
        self.v_avail.set(True)

    # ══════════════════════════════════════
    #  CRUD
    # ══════════════════════════════════════
    def _add(self):
        self._mode = "add"
        self._clear_form()
        self._enable_form(True)

        groups = self._get_groups()
        self.cb_group["values"] = groups

        # Auto next menu code
        conn = self.get_conn()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT COUNT(*)+1"
                    " FROM menu_items")
                nxt = cur.fetchone()[0]
                cur.close(); conn.close()
                self.v_code.set(str(nxt))
            except:
                pass

        self.lbl_counter.config(
            text="Mode: ➕ ADD")
        self.cb_group.focus_set()

    def _edit(self):
        if not self._records:
            messagebox.showwarning(
                "Select",
                "Pehle ek item select karein")
            return
        self._mode = "edit"
        self._enable_form(True)
        groups = self._get_groups()
        self.cb_group["values"] = groups
        self.lbl_counter.config(
            text="Mode: ✏️ EDIT")
        self.e_name.focus_set()

    def _delete(self):
        if not self._records:
            messagebox.showwarning(
                "Select",
                "Pehle ek item select karein")
            return
        row  = self._records[self._cur_idx]
        name = row[2]
        iid  = row[0]

        if not messagebox.askyesno(
                "⚠️ Delete",
                f"'{name}'\ndelete karein?\n"
                f"Yeh undo nahi hoga!",
                icon="warning"):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            # Check if used in orders
            cur.execute(
                "SELECT COUNT(*)"
                " FROM fb_order_items"
                " WHERE item_id=%s",
                (iid,))
            used = cur.fetchone()[0]
            if used > 0:
                if not messagebox.askyesno(
                        "Warning",
                        f"'{name}' {used}"
                        f" orders mein use"
                        f" hua hai.\n"
                        f"Phir bhi delete"
                        f" karein?",
                        icon="warning"):
                    cur.close(); conn.close()
                    return

            cur.execute(
                "DELETE FROM menu_items"
                " WHERE id=%s", (iid,))
            conn.commit()
            cur.close(); conn.close()

            messagebox.showinfo(
                "✅ Deleted",
                f"'{name}' delete ho gaya!")
            self._cur_idx = max(
                0, self._cur_idx - 1)
            self._load_all()
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _ok(self):
        if self._mode == "view":
            return

        name  = self.v_name.get().strip()
        group = self.v_group.get().strip()

        if not name:
            messagebox.showwarning(
                "Name Required",
                "Item Name zaroori hai!")
            self.e_name.focus_set()
            return
        if not group:
            messagebox.showwarning(
                "Group Required",
                "Group select karein!")
            self.cb_group.focus_set()
            return

        try:
            rrate  = float(
                self.v_rrate.get()
                .replace(",", "") or 0)
            rsrate = float(
                self.v_rsrate.get()
                .replace(",", "") or 0)
            krate  = float(
                self.v_krate.get()
                .replace(",", "") or 0)
            tax    = float(
                self.v_tax.get()
                .replace(",", "") or 0)
        except ValueError:
            messagebox.showwarning(
                "Rate Error",
                "Rate mein sirf"
                " numbers likhein!")
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Get/create category
            cur.execute(
                "SELECT id FROM"
                " menu_categories"
                " WHERE name=%s",
                (group,))
            r = cur.fetchone()
            if r:
                cat_id = r[0]
            else:
                cur.execute(
                    "INSERT INTO"
                    " menu_categories"
                    " (name) VALUES(%s)"
                    " RETURNING id",
                    (group,))
                cat_id = cur.fetchone()[0]

            disc_allowed = (
                not self.v_disc.get())
            avail = self.v_avail.get()
            code  = (
                self.v_code.get().strip())
            itype = self.v_type.get()

            if self._mode == "add":
                cur.execute("""
                    INSERT INTO menu_items
                        (category_id,
                         menu_code,
                         item_name,
                         item_type,
                         r_rate, rs_rate,
                         k_rate, tax_pct,
                         discount_allowed,
                         available,
                         price)
                    VALUES(%s,%s,%s,%s,
                           %s,%s,%s,%s,
                           %s,%s,%s)
                """, (cat_id, code,
                      name, itype,
                      rrate, rsrate,
                      krate, tax,
                      disc_allowed,
                      avail, rrate))

                messagebox.showinfo(
                    "✅ Saved!",
                    f"'{name}'\nadd ho gaya!\n"
                    f"KOT mein dikhega.")

            elif self._mode == "edit":
                iid = self._records[
                    self._cur_idx][0]
                cur.execute("""
                    UPDATE menu_items SET
                        category_id=%s,
                        menu_code=%s,
                        item_name=%s,
                        item_type=%s,
                        r_rate=%s,
                        rs_rate=%s,
                        k_rate=%s,
                        tax_pct=%s,
                        discount_allowed=%s,
                        available=%s,
                        price=%s
                    WHERE id=%s
                """, (cat_id, code,
                      name, itype,
                      rrate, rsrate,
                      krate, tax,
                      disc_allowed,
                      avail, rrate, iid))

                messagebox.showinfo(
                    "✅ Updated!",
                    f"'{name}'\nupdate"
                    f" ho gaya!")

            conn.commit()
            cur.close(); conn.close()

            self._mode = "view"
            self._enable_form(False)
            self._load_all()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _cancel(self):
        self._mode = "view"
        self._enable_form(False)
        if (self._records and
                self._cur_idx >= 0):
            self._show_rec(self._cur_idx)
        else:
            self._clear_form()
        self._update_ctr()

    # ══════════════════════════════════════
    #  NAVIGATION
    # ══════════════════════════════════════
    def _first(self):
        if self._records:
            self._show_rec(0)

    def _last(self):
        if self._records:
            self._show_rec(
                len(self._records)-1)

    def _next(self):
        if self._records:
            self._show_rec(
                min(self._cur_idx+1,
                    len(self._records)-1))

    def _prior(self):
        if self._records:
            self._show_rec(
                max(self._cur_idx-1, 0))

    # ══════════════════════════════════════
    #  FIND
    # ══════════════════════════════════════
    def _find(self):
        # Get parent window
        try:
            par = self._win
        except:
            par = self.parent

        win = tk.Toplevel(par)
        win.title("🔍  Find Item")
        win.geometry("360x120")
        win.configure(bg=CLR["bg"])
        win.grab_set()
        win.resizable(False, False)
        win.update_idletasks()
        x = (win.winfo_screenwidth()-360)//2
        y = (win.winfo_screenheight()-120)//2
        win.geometry(f"360x120+{x}+{y}")

        tk.Label(win,
                 text="Name ya Code likho:",
                 font=("Arial", 10),
                 bg=CLR["bg"],
                 fg=CLR["dark"]
                 ).pack(padx=16,
                        pady=(12, 4),
                        anchor="w")
        v = tk.StringVar()
        e = tk.Entry(win, textvariable=v,
                     font=("Arial", 11),
                     width=26, bg=CLR["input"],
                     relief="sunken", bd=2)
        e.pack(padx=16, ipady=4)
        e.focus_set()

        def do_find():
            s = v.get().strip().lower()
            if not s:
                return
            for i, row in enumerate(
                    self._records):
                if (s in str(row[2]).lower()
                        or s in str(
                            row[1]).lower()):
                    self._show_rec(i)
                    win.destroy()
                    return
            messagebox.showinfo(
                "Not Found",
                f"'{v.get()}' nahi mila!",
                parent=win)

        bf = tk.Frame(win, bg=CLR["bg"])
        bf.pack(pady=6)
        tk.Button(bf, text="Find",
                  font=("Arial", 10),
                  bg=CLR["accent"],
                  fg="white",
                  relief="flat",
                  cursor="hand2",
                  padx=16, pady=4,
                  command=do_find
                  ).pack(side="left",
                         padx=6)
        tk.Button(bf, text="Cancel",
                  font=("Arial", 10),
                  bg=CLR["danger"],
                  fg="white", relief="flat",
                  cursor="hand2",
                  padx=12, pady=4,
                  command=win.destroy
                  ).pack(side="left")
        e.bind("<Return>",
               lambda e: do_find())
        win.bind("<Escape>",
                 lambda e: win.destroy())

    # ══════════════════════════════════════
    #  PRINT
    # ══════════════════════════════════════
    def _print(self):
        if not self._records:
            messagebox.showwarning(
                "Empty",
                "Koi items nahi hain!")
            return

        W = 82
        lines = []
        lines.append("=" * W)
        lines.append(
            "MENU LIST".center(W))
        lines.append(
            f"Date: {date.today()}"
            .center(W))
        lines.append("=" * W)
        lines.append(
            f"{'Cd':<5}"
            f"{'Item Name':<25}"
            f"{'Group':<16}"
            f"{'Type':<9}"
            f"{'R.Rate':>8}"
            f"{'R.S.R':>8}"
            f"{'K.Rate':>8}"
            f"{'Tax%':>6}")
        lines.append("-" * W)

        prev_grp = ""
        for row in self._records:
            if row[3] != prev_grp:
                if prev_grp:
                    lines.append(
                        "-" * W)
                lines.append(
                    f"  [{row[3]}]")
                prev_grp = row[3]
            lines.append(
                f"{str(row[1]):<5}"
                f"{str(row[2])[:24]:<25}"
                f"{str(row[3])[:15]:<16}"
                f"{str(row[4]):<9}"
                f"{float(row[5]):>8.2f}"
                f"{float(row[6]):>8.2f}"
                f"{float(row[7]):>8.2f}"
                f"{float(row[8]):>6.2f}")

        lines.append("=" * W)
        lines.append(
            f"Total Items:"
            f" {len(self._records)}")
        text = "\n".join(lines)

        # Print preview window
        try:
            par = self._win
        except:
            par = self.parent

        win = tk.Toplevel(par)
        win.title("🖨️  Menu List Print")
        win.geometry("660x580")
        win.configure(bg=CLR["white"])
        win.grab_set()
        win.update_idletasks()
        x = (win.winfo_screenwidth()-660)//2
        y = (win.winfo_screenheight()-580)//2
        win.geometry(f"660x580+{x}+{y}")
        win.bind("<Escape>",
                 lambda e: win.destroy())

        tk.Label(win,
                 text="🖨️  Menu List",
                 font=("Arial", 11, "bold"),
                 bg=CLR["hdr"], fg="white"
                 ).pack(fill="x", ipady=7)

        txt = tk.Text(win,
                      font=("Courier New", 9),
                      bg="#FFFFF0", fg="#111",
                      relief="flat",
                      padx=10, pady=8)
        txt.pack(fill="both", expand=True,
                 padx=6, pady=6)
        txt.insert("1.0", text)
        txt.config(state="disabled")

        bf = tk.Frame(win, bg="#E8EDF5",
                      height=46)
        bf.pack(fill="x", side="bottom")
        bf.pack_propagate(False)

        def do_print():
            try:
                tmp = (
                    tempfile.NamedTemporaryFile(
                        mode="w",
                        suffix=".txt",
                        delete=False,
                        encoding="utf-8"))
                tmp.write(text)
                path = tmp.name
                tmp.close()
                import platform, subprocess
                if (platform.system()
                        == "Windows"):
                    subprocess.run(
                        ["notepad.exe",
                         "/p", path],
                        timeout=10)
                else:
                    subprocess.run(
                        ["lpr", path])
            except Exception:
                try:
                    import subprocess
                    subprocess.Popen(
                        ["notepad.exe",
                         path])
                except:
                    pass

        tk.Button(
            bf, text="🖨️  Print",
            font=("Arial", 10, "bold"),
            bg=CLR["success"], fg="white",
            relief="flat", cursor="hand2",
            padx=16, pady=6,
            command=do_print
        ).pack(side="right", padx=8, pady=6)

        tk.Button(
            bf, text="✖  Close",
            font=("Arial", 9),
            bg=CLR["danger"], fg="white",
            relief="flat", cursor="hand2",
            padx=12, pady=6,
            command=win.destroy
        ).pack(side="right", pady=6)

        win.bind("<Control-p>",
                 lambda e: do_print())


# ══════════════════════════════════════════════
#  Frame version — main.py navigate se
# ══════════════════════════════════════════════
class MenuSetupFrame(MenuSetupCore):

    def __init__(self, parent,
                 user, get_conn):
        self.parent = parent
        self._build_core(parent,
                         get_conn, user)


# ══════════════════════════════════════════════
#  Dialog version — KOT ya anywhere se
# ══════════════════════════════════════════════
class MenuSetupDialog(MenuSetupCore):

    def __init__(self, parent,
                 get_conn,
                 current_user=None):
        self._win = tk.Toplevel(parent)
        self._win.title(
            "🍴  Menu Setup")
        self._win.geometry("900x620")
        self._win.configure(bg=CLR["bg"])
        self._win.grab_set()
        self._win.resizable(True, True)
        self._win.update_idletasks()
        x = (self._win.winfo_screenwidth()
             - 900) // 2
        y = (self._win.winfo_screenheight()
             - 620) // 2
        self._win.geometry(
            f"900x620+{x}+{y}")

        # ESC = close
        self._win.bind(
            "<Escape>",
            lambda e: self._win.destroy())

        self.parent = parent
        self._build_core(
            self._win, get_conn,
            current_user)