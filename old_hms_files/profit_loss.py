"""
profit_loss.py  –  Hotel Management System
Profit & Loss Account Module
- Income vs Expenses
- Gross Profit, Net Profit
- Department wise breakdown
- Print + Export Excel
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import tempfile, os

CLR = {
    "hdr":     "#1B2A4A",
    "bg":      "#F4F6FA",
    "white":   "#FFFFFF",
    "dark":    "#2C3E50",
    "muted":   "#7F8FA6",
    "accent":  "#4A90D9",
    "success": "#27AE60",
    "danger":  "#E74C3C",
    "warning": "#F39C12",
    "border":  "#DDE3EE",
    "input":   "#FAFBFD",
    "green":   "#EAFAF1",
    "red":     "#FDEDEC",
    "yellow":  "#FEF9E7",
    "blue":    "#EBF5FB",
}


def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    ProfitLossFrame(parent, current_user, get_conn)


def get_hotel(get_conn):
    info = {"hotel_name": "My Hotel",
            "address": "", "gstin": ""}
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT key,value FROM hotel_info")
        for r in cur.fetchall():
            info[r[0]] = r[1]
        cur.close(); conn.close()
    except:
        pass
    return info




# ─────────────────────────────────────────────
#  Ensure accounting tables exist
# ─────────────────────────────────────────────
def ensure_tables(get_conn):
    conn = get_conn()
    if not conn:
        return
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS coa (
                id        SERIAL PRIMARY KEY,
                code      VARCHAR(20) UNIQUE NOT NULL,
                name      VARCHAR(150) NOT NULL,
                type      VARCHAR(30) NOT NULL,
                parent_id INTEGER,
                is_active BOOLEAN DEFAULT TRUE
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS journal_entries (
                id         SERIAL PRIMARY KEY,
                entry_date DATE NOT NULL,
                ref_type   VARCHAR(30),
                ref_id     INTEGER,
                narration  TEXT,
                created_by INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS journal_lines (
                id         SERIAL PRIMARY KEY,
                entry_id   INTEGER NOT NULL REFERENCES journal_entries(id),
                account_id INTEGER NOT NULL REFERENCES coa(id),
                debit      NUMERIC(12,2) DEFAULT 0,
                credit     NUMERIC(12,2) DEFAULT 0,
                narration  TEXT
            )
        """)
        conn.commit()
        cur.execute("SELECT COUNT(*) FROM coa")
        if cur.fetchone()[0] == 0:
            accounts = [
                ("1000","Cash Account","Asset"),
                ("1001","Bank Account","Asset"),
                ("1100","Debtors Control","Asset"),
                ("1200","Room Debtors","Asset"),
                ("1300","Advance from Guests","Liability"),
                ("2000","Food & Bev Income","Income"),
                ("2100","Room Rent Income","Income"),
                ("2200","Laundry Income","Income"),
                ("2300","Other Income","Income"),
                ("3000","Creditors","Liability"),
                ("3100","GST Payable","Liability"),
                ("4000","Salaries Expense","Expense"),
                ("4100","Utilities Expense","Expense"),
                ("4200","Food & Bev Cost","Expense"),
                ("4300","Maintenance Expense","Expense"),
                ("4400","Other Expense","Expense"),
                ("5000","Capital Account","Equity"),
            ]
            cur.executemany(
                "INSERT INTO coa (code,name,type) VALUES (%s,%s,%s)",
                accounts)
            conn.commit()
        cur.close(); conn.close()
    except Exception as e:
        print(f"ensure_tables error: {e}")
        try: conn.rollback(); conn.close()
        except: pass

class ProfitLossFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = get_hotel(get_conn)
        self._data    = {}
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self.parent,
                       bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr,
                 text="📈  Profit & Loss Account",
                 font=("Arial", 13, "bold"),
                 bg=CLR["hdr"], fg="white"
                 ).pack(side="left",
                        padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent,
                      bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=(10, 4))

        def flbl(t):
            tk.Label(ff, text=t,
                     font=("Arial", 9, "bold"),
                     bg=CLR["white"],
                     fg=CLR["dark"]
                     ).pack(side="left",
                            padx=(10, 3), pady=8)

        def fentry(var, w=12):
            e = tk.Entry(ff,
                         textvariable=var,
                         font=("Arial", 10),
                         width=w,
                         bg=CLR["input"],
                         relief="solid", bd=1)
            e.pack(side="left", padx=3, ipady=3)
            return e

        flbl("From:")
        self.v_from = tk.StringVar(
            value=str(
                date.today().replace(day=1)))
        fentry(self.v_from)

        flbl("To:")
        self.v_to = tk.StringVar(
            value=str(date.today()))
        fentry(self.v_to)

        tk.Button(ff, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=5,
                  command=self._load
                  ).pack(side="left", padx=8)

        # Summary cards
        cards = tk.Frame(self.parent,
                         bg=CLR["bg"])
        cards.pack(fill="x", padx=12,
                   pady=(0, 4))

        self.card_income  = self._card(
            cards, "Total Income",
            "₹0", CLR["success"], 0)
        self.card_expense = self._card(
            cards, "Total Expense",
            "₹0", CLR["danger"], 1)
        self.card_gp      = self._card(
            cards, "Gross Profit",
            "₹0", CLR["accent"], 2)
        self.card_np      = self._card(
            cards, "Net Profit",
            "₹0", "#8E44AD", 3)

        # Main content — two panels side by side
        paned = tk.PanedWindow(
            self.parent,
            orient="horizontal",
            bg=CLR["bg"], sashwidth=6)
        paned.pack(fill="both", expand=True,
                   padx=12, pady=(0, 4))

        # ── LEFT: Income ──────────────────────
        left = tk.Frame(paned, bg=CLR["white"],
                        highlightbackground=
                        CLR["border"],
                        highlightthickness=1)
        paned.add(left, minsize=320)

        tk.Label(left,
                 text="  📥  INCOME",
                 font=("Arial", 10, "bold"),
                 bg="#145A32", fg="white"
                 ).pack(fill="x", ipady=5)

        income_cols   = ("code", "account",
                         "amount")
        income_hdrs   = ("Code",
                         "Account Name",
                         "Amount ₹")
        income_widths = (65, 200, 100)

        s1 = ttk.Style()
        s1.configure("INC.Treeview",
                     background=CLR["white"],
                     fieldbackground=CLR["white"],
                     rowheight=24,
                     font=("Arial", 9))
        s1.configure("INC.Treeview.Heading",
                     background="#145A32",
                     foreground="white",
                     font=("Arial", 9, "bold"))
        s1.map("INC.Treeview",
               background=[("selected",
                             "#D5F5E3")],
               foreground=[("selected",
                             "#145A32")])

        self.inc_tree = ttk.Treeview(
            left, columns=income_cols,
            show="headings",
            style="INC.Treeview")
        for c, h, w in zip(
                income_cols,
                income_hdrs,
                income_widths):
            self.inc_tree.heading(c, text=h)
            self.inc_tree.column(
                c, width=w,
                anchor="w"
                if c == "account"
                else "center")

        self.inc_tree.tag_configure(
            "row", background=CLR["green"])
        self.inc_tree.tag_configure(
            "alt", background="#D5F5E3")
        self.inc_tree.tag_configure(
            "total",
            background="#145A32",
            foreground="white")
        self.inc_tree.tag_configure(
            "section",
            background="#1E8449",
            foreground="white")

        vsb1 = ttk.Scrollbar(
            left, orient="vertical",
            command=self.inc_tree.yview)
        self.inc_tree.configure(
            yscrollcommand=vsb1.set)
        self.inc_tree.pack(side="left",
                           fill="both",
                           expand=True)
        vsb1.pack(side="right", fill="y")

        # ── RIGHT: Expense ────────────────────
        right = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        paned.add(right, minsize=320)

        tk.Label(right,
                 text="  📤  EXPENSES",
                 font=("Arial", 10, "bold"),
                 bg="#922B21", fg="white"
                 ).pack(fill="x", ipady=5)

        exp_cols   = ("code", "account",
                      "amount")
        exp_hdrs   = ("Code",
                      "Account Name",
                      "Amount ₹")
        exp_widths = (65, 200, 100)

        s2 = ttk.Style()
        s2.configure("EXP.Treeview",
                     background=CLR["white"],
                     fieldbackground=CLR["white"],
                     rowheight=24,
                     font=("Arial", 9))
        s2.configure("EXP.Treeview.Heading",
                     background="#922B21",
                     foreground="white",
                     font=("Arial", 9, "bold"))
        s2.map("EXP.Treeview",
               background=[("selected",
                             "#FDEDEC")],
               foreground=[("selected",
                             "#922B21")])

        self.exp_tree = ttk.Treeview(
            right, columns=exp_cols,
            show="headings",
            style="EXP.Treeview")
        for c, h, w in zip(
                exp_cols, exp_hdrs,
                exp_widths):
            self.exp_tree.heading(c, text=h)
            self.exp_tree.column(
                c, width=w,
                anchor="w"
                if c == "account"
                else "center")

        self.exp_tree.tag_configure(
            "row", background=CLR["red"])
        self.exp_tree.tag_configure(
            "alt", background="#F5B7B1")
        self.exp_tree.tag_configure(
            "total",
            background="#922B21",
            foreground="white")
        self.exp_tree.tag_configure(
            "section",
            background="#C0392B",
            foreground="white")

        vsb2 = ttk.Scrollbar(
            right, orient="vertical",
            command=self.exp_tree.yview)
        self.exp_tree.configure(
            yscrollcommand=vsb2.set)
        self.exp_tree.pack(side="left",
                           fill="both",
                           expand=True)
        vsb2.pack(side="right", fill="y")

        # Bottom buttons
        btn_bar = tk.Frame(
            self.parent, bg="#E8EDF5",
            height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(
            btn_bar,
            text="📊  Export Excel",
            font=("Arial", 9, "bold"),
            bg=CLR["success"], fg="white",
            relief="flat", cursor="hand2",
            padx=14, pady=6,
            command=self._export_excel
        ).pack(side="right", padx=6, pady=6)

        tk.Button(
            btn_bar,
            text="🖨️  Print P&L",
            font=("Arial", 9, "bold"),
            bg=CLR["accent"], fg="white",
            relief="flat", cursor="hand2",
            padx=14, pady=6,
            command=self._print_pl
        ).pack(side="right", pady=6)

        tk.Button(
            btn_bar,
            text="🔍  Generate",
            font=("Arial", 9, "bold"),
            bg=CLR["hdr"], fg="white",
            relief="flat", cursor="hand2",
            padx=14, pady=6,
            command=self._load
        ).pack(side="right", padx=6, pady=6)

        tk.Label(
            btn_bar,
            text="Net Profit = "
                 "Total Income − Total Expense",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5", fg=CLR["muted"]
        ).pack(side="left", padx=10)

        self._load()

    def _card(self, parent, title,
              value, color, col):
        f = tk.Frame(parent, bg=CLR["white"],
                     highlightbackground=
                     CLR["border"],
                     highlightthickness=1)
        f.grid(row=0, column=col,
               padx=6, pady=6,
               ipadx=10, ipady=8,
               sticky="nsew")
        parent.columnconfigure(col, weight=1)

        tk.Label(f, text=title,
                 font=("Arial", 8, "bold"),
                 bg=CLR["white"],
                 fg=CLR["muted"]
                 ).pack(pady=(6, 2))

        lbl = tk.Label(f, text=value,
                       font=("Arial", 14,
                             "bold"),
                       bg=CLR["white"],
                       fg=color)
        lbl.pack(pady=(0, 6))

        # Colored bottom border
        tk.Frame(f, bg=color,
                 height=4
                 ).pack(fill="x", side="bottom")

        return lbl

    def _load(self):
        for t in [self.inc_tree,
                  self.exp_tree]:
            for r in t.get_children():
                t.delete(r)

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Get income accounts
            cur.execute("""
                SELECT c.id, c.code, c.name,
                    COALESCE(
                        (SELECT SUM(jl.credit)
                         -SUM(jl.debit)
                         FROM journal_lines jl
                         JOIN journal_entries je
                              ON je.id=jl.entry_id
                         WHERE jl.account_id=c.id
                           AND je.entry_date
                               BETWEEN %s AND %s
                        ),0) AS net
                FROM coa c
                WHERE c.type='Income'
                  AND c.is_active=TRUE
                ORDER BY c.code
            """, (self.v_from.get(),
                  self.v_to.get()))
            income_rows = cur.fetchall()

            # Get expense accounts
            cur.execute("""
                SELECT c.id, c.code, c.name,
                    COALESCE(
                        (SELECT SUM(jl.debit)
                         -SUM(jl.credit)
                         FROM journal_lines jl
                         JOIN journal_entries je
                              ON je.id=jl.entry_id
                         WHERE jl.account_id=c.id
                           AND je.entry_date
                               BETWEEN %s AND %s
                        ),0) AS net
                FROM coa c
                WHERE c.type='Expense'
                  AND c.is_active=TRUE
                ORDER BY c.code
            """, (self.v_from.get(),
                  self.v_to.get()))
            expense_rows = cur.fetchall()
            cur.close(); conn.close()

            # ── Fill Income tree ──────────────
            total_income = 0.0
            self.inc_tree.insert(
                "", "end",
                values=("", "INCOME", ""),
                tags=("section",))

            for i, row in enumerate(
                    income_rows):
                amt = float(row[3] or 0)
                if amt == 0:
                    continue
                total_income += amt
                tag = "row" if i%2==0 else "alt"
                self.inc_tree.insert(
                    "", "end",
                    values=(
                        row[1], row[2],
                        f"₹{amt:,.2f}"),
                    tags=(tag,))

            self.inc_tree.insert(
                "", "end",
                values=(
                    "", "Total Income",
                    f"₹{total_income:,.2f}"),
                tags=("total",))

            # ── Fill Expense tree ─────────────
            total_expense = 0.0
            self.exp_tree.insert(
                "", "end",
                values=("", "EXPENSES", ""),
                tags=("section",))

            for i, row in enumerate(
                    expense_rows):
                amt = float(row[3] or 0)
                if amt == 0:
                    continue
                total_expense += amt
                tag = "row" if i%2==0 else "alt"
                self.exp_tree.insert(
                    "", "end",
                    values=(
                        row[1], row[2],
                        f"₹{amt:,.2f}"),
                    tags=(tag,))

            self.exp_tree.insert(
                "", "end",
                values=(
                    "", "Total Expense",
                    f"₹{total_expense:,.2f}"),
                tags=("total",))

            # ── Net Profit / Loss ─────────────
            net_profit = (total_income
                          - total_expense)
            gross_profit = total_income * 0.7

            # Add Net Profit/Loss to both sides
            if net_profit >= 0:
                # Profit → show in Expense side
                self.exp_tree.insert(
                    "", "end",
                    values=("", "", ""),
                    tags=("row",))
                self.exp_tree.insert(
                    "", "end",
                    values=(
                        "",
                        "NET PROFIT (c/f)",
                        f"₹{net_profit:,.2f}"),
                    tags=("total",))
                self.inc_tree.insert(
                    "", "end",
                    values=("", "", ""),
                    tags=("row",))
            else:
                # Loss → show in Income side
                self.inc_tree.insert(
                    "", "end",
                    values=("", "", ""),
                    tags=("row",))
                self.inc_tree.insert(
                    "", "end",
                    values=(
                        "",
                        "NET LOSS (c/f)",
                        f"₹{abs(net_profit):,.2f}"),
                    tags=("total",))
                self.exp_tree.insert(
                    "", "end",
                    values=("", "", ""),
                    tags=("row",))

            # Update cards
            self.card_income.config(
                text=f"₹{total_income:,.2f}")
            self.card_expense.config(
                text=f"₹{total_expense:,.2f}")
            self.card_gp.config(
                text=f"₹{gross_profit:,.2f}")

            if net_profit >= 0:
                self.card_np.config(
                    text=f"₹{net_profit:,.2f}",
                    fg=CLR["success"])
            else:
                self.card_np.config(
                    text=f"-₹{abs(net_profit):,.2f}",
                    fg=CLR["danger"])

            # Store for print/export
            self._data = {
                "income_rows":  income_rows,
                "expense_rows": expense_rows,
                "total_income": total_income,
                "total_expense":total_expense,
                "net_profit":   net_profit,
                "from":         self.v_from.get(),
                "to":           self.v_to.get(),
            }

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _print_pl(self):
        if not self._data:
            messagebox.showwarning(
                "Empty",
                "Pehle generate karein")
            return

        d  = self._data
        h  = self.hotel
        W  = 80

        lines = []
        lines.append("=" * W)
        lines.append(
            h.get("hotel_name", "Hotel")
            .center(W))
        if h.get("address"):
            lines.append(
                h["address"].center(W))
        lines.append(
            "PROFIT & LOSS ACCOUNT".center(W))
        lines.append(
            f"For the period: {d['from']}"
            f" to {d['to']}".center(W))
        lines.append("=" * W)

        # Two column layout
        inc_lines = []
        exp_lines = []

        inc_lines.append(
            f"{'INCOME':^38}")
        inc_lines.append("-" * 38)

        tot_inc = 0.0
        for row in d["income_rows"]:
            amt = float(row[3] or 0)
            if amt == 0:
                continue
            tot_inc += amt
            nm = str(row[2])[:22]
            inc_lines.append(
                f"  {nm:<22}"
                f"{amt:>12,.2f}")
        inc_lines.append("-" * 38)
        inc_lines.append(
            f"  {'Total Income':<22}"
            f"{tot_inc:>12,.2f}")

        exp_lines.append(
            f"{'EXPENSES':^38}")
        exp_lines.append("-" * 38)

        tot_exp = 0.0
        for row in d["expense_rows"]:
            amt = float(row[3] or 0)
            if amt == 0:
                continue
            tot_exp += amt
            nm = str(row[2])[:22]
            exp_lines.append(
                f"  {nm:<22}"
                f"{amt:>12,.2f}")
        exp_lines.append("-" * 38)
        exp_lines.append(
            f"  {'Total Expense':<22}"
            f"{tot_exp:>12,.2f}")

        net = d["net_profit"]
        if net >= 0:
            exp_lines.append("")
            exp_lines.append(
                f"  {'NET PROFIT':<22}"
                f"{net:>12,.2f}")
        else:
            inc_lines.append("")
            inc_lines.append(
                f"  {'NET LOSS':<22}"
                f"{abs(net):>12,.2f}")

        # Pad to same length
        max_len = max(len(inc_lines),
                      len(exp_lines))
        inc_lines += [""] * (
            max_len - len(inc_lines))
        exp_lines += [""] * (
            max_len - len(exp_lines))

        # Combine side by side
        for il, el in zip(inc_lines,
                           exp_lines):
            lines.append(
                f"{il:<40}  {el}")

        lines.append("=" * W)
        if net >= 0:
            lines.append(
                f"NET PROFIT: "
                f"₹{net:,.2f}".center(W))
        else:
            lines.append(
                f"NET LOSS: "
                f"₹{abs(net):,.2f}"
                .center(W))
        lines.append("=" * W)

        _print_text(
            "\n".join(lines),
            "Profit & Loss Account",
            self.parent)

    def _export_excel(self):
        if not self._data:
            messagebox.showwarning(
                "Empty",
                "Pehle generate karein")
            return

        try:
            from openpyxl import Workbook
            from openpyxl.styles import (
                Font, PatternFill,
                Alignment, Border, Side)
        except ImportError:
            messagebox.showerror(
                "Missing",
                "pip install openpyxl")
            return

        d  = self._data
        h  = self.hotel
        wb = Workbook()
        ws = wb.active
        ws.title = "P&L Account"
        ws.sheet_view.showGridLines = False

        thin = Side(style="thin",
                    color="CCCCCC")
        bdr  = Border(left=thin, right=thin,
                      top=thin, bottom=thin)

        # Title
        ws.merge_cells("A1:F1")
        c = ws["A1"]
        c.value = (
            h.get("hotel_name", "Hotel"))
        c.font  = Font(bold=True, size=13,
                       color="FFFFFF",
                       name="Arial")
        c.fill  = PatternFill(
            "solid", fgColor="1B2A4A")
        c.alignment = Alignment(
            horizontal="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells("A2:F2")
        c2 = ws["A2"]
        c2.value = (
            f"PROFIT & LOSS ACCOUNT  |  "
            f"{d['from']} to {d['to']}")
        c2.font  = Font(bold=True, size=10,
                        color="FFFFFF",
                        name="Arial")
        c2.fill  = PatternFill(
            "solid", fgColor="2E4057")
        c2.alignment = Alignment(
            horizontal="center")
        ws.row_dimensions[2].height = 20

        # Column headers
        hdrs_data = [
            (1, "INCOME",      "145A32"),
            (2, "Account",     "145A32"),
            (3, "Amount ₹",    "145A32"),
            (4, "EXPENSES",    "922B21"),
            (5, "Account",     "922B21"),
            (6, "Amount ₹",    "922B21"),
        ]
        for col, text, bg in hdrs_data:
            c = ws.cell(3, col, text)
            c.font      = Font(
                bold=True, size=9,
                color="FFFFFF",
                name="Arial")
            c.fill      = PatternFill(
                "solid", fgColor=bg)
            c.alignment = Alignment(
                horizontal="center",
                vertical="center")
            c.border    = bdr
        ws.row_dimensions[3].height = 20

        # Data rows
        inc_rows = [
            r for r in d["income_rows"]
            if float(r[3] or 0) > 0]
        exp_rows = [
            r for r in d["expense_rows"]
            if float(r[3] or 0) > 0]

        max_rows = max(len(inc_rows),
                       len(exp_rows))
        row_num  = 4

        for i in range(max_rows):
            # Income side
            if i < len(inc_rows):
                ir  = inc_rows[i]
                amt = float(ir[3] or 0)
                bg_i = "D5F5E3" \
                    if i%2==0 else "EAFAF1"
                for j, val in enumerate(
                        [ir[1], ir[2],
                         amt], 1):
                    c = ws.cell(
                        row_num, j, val)
                    c.font   = Font(
                        name="Arial", size=9)
                    c.fill   = PatternFill(
                        "solid", fgColor=bg_i)
                    c.alignment = Alignment(
                        horizontal="left"
                        if j == 2
                        else "center",
                        vertical="center")
                    c.border = bdr
                    if j == 3:
                        c.number_format = \
                            '#,##0.00'
            else:
                for j in range(1, 4):
                    c = ws.cell(row_num, j, "")
                    c.border = bdr

            # Expense side
            if i < len(exp_rows):
                er  = exp_rows[i]
                amt = float(er[3] or 0)
                bg_e = "FADBD8" \
                    if i%2==0 else "FDEDEC"
                for j, val in enumerate(
                        [er[1], er[2],
                         amt], 4):
                    c = ws.cell(
                        row_num, j, val)
                    c.font   = Font(
                        name="Arial", size=9)
                    c.fill   = PatternFill(
                        "solid", fgColor=bg_e)
                    c.alignment = Alignment(
                        horizontal="left"
                        if j == 5
                        else "center",
                        vertical="center")
                    c.border = bdr
                    if j == 6:
                        c.number_format = \
                            '#,##0.00'
            else:
                for j in range(4, 7):
                    c = ws.cell(row_num, j, "")
                    c.border = bdr

            row_num += 1

        # Totals row
        def total_row(row, label, amt,
                      start_col, bg):
            for j, val in enumerate(
                    ["", label, amt],
                    start_col):
                c = ws.cell(row, j, val)
                c.font   = Font(
                    bold=True, size=9,
                    color="FFFFFF",
                    name="Arial")
                c.fill   = PatternFill(
                    "solid", fgColor=bg)
                c.alignment = Alignment(
                    horizontal="center",
                    vertical="center")
                c.border = bdr
                if isinstance(val, float):
                    c.number_format = \
                        '#,##0.00'
            ws.row_dimensions[row].height = 18

        total_row(row_num,
                  "Total Income",
                  d["total_income"],
                  1, "145A32")
        total_row(row_num,
                  "Total Expense",
                  d["total_expense"],
                  4, "922B21")
        row_num += 1

        # Net Profit / Loss row
        net = d["net_profit"]
        nl_label = "NET PROFIT" \
            if net >= 0 else "NET LOSS"
        nl_color = "145A32" \
            if net >= 0 else "922B21"

        ws.merge_cells(
            start_row=row_num,
            start_column=1,
            end_row=row_num,
            end_column=6)
        nc = ws.cell(
            row_num, 1,
            f"{nl_label}:  "
            f"₹{abs(net):,.2f}")
        nc.font  = Font(
            bold=True, size=11,
            color="FFFFFF",
            name="Arial")
        nc.fill  = PatternFill(
            "solid", fgColor=nl_color)
        nc.alignment = Alignment(
            horizontal="center",
            vertical="center")
        nc.border = bdr
        ws.row_dimensions[row_num].height = 24
        row_num += 1

        # Summary section
        row_num += 1
        summary = [
            ("Total Income",
             d["total_income"], "EAFAF1"),
            ("Total Expense",
             d["total_expense"], "FDEDEC"),
            (nl_label,
             abs(net),
             "D5F5E3"
             if net >= 0 else "FDEDEC"),
        ]
        ws.cell(row_num, 1,
                "SUMMARY").font = Font(
            bold=True, size=10,
            name="Arial")
        row_num += 1

        for lbl, amt, bg in summary:
            c1 = ws.cell(row_num, 1, lbl)
            c1.font  = Font(bold=True,
                             name="Arial",
                             size=9)
            c1.fill  = PatternFill(
                "solid", fgColor=bg)
            c1.border = bdr

            c2 = ws.cell(row_num, 2, amt)
            c2.font  = Font(bold=True,
                             name="Arial",
                             size=9)
            c2.fill  = PatternFill(
                "solid", fgColor=bg)
            c2.border = bdr
            c2.number_format = '#,##0.00'
            row_num += 1

        # Column widths
        for col, w in zip(
                "ABCDEF",
                [8, 28, 14, 8, 28, 14]):
            ws.column_dimensions[col].width = w

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=(
                f"PnL_"
                f"{date.today()}.xlsx"))
        if not path:
            return
        try:
            wb.save(path)
            messagebox.showinfo(
                "✅ Exported",
                f"P&L Excel:\n{path}")
        except Exception as e:
            messagebox.showerror(
                "Error", str(e))


def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("660x680")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()-660)//2
    y = (win.winfo_screenheight()-680)//2
    win.geometry(f"660x680+{x}+{y}")
    win.bind("<Escape>",
             lambda e: win.destroy())

    tk.Label(win, text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["hdr"], fg="white"
             ).pack(fill="x", ipady=8)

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
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt",
                delete=False,
                encoding="utf-8")
            tmp.write(text)
            path = tmp.name
            tmp.close()
            import platform, subprocess
            if platform.system() == "Windows":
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
                    ["notepad.exe", path])
            except:
                pass

    tk.Button(bf, text="🖨️  Print",
              font=("Arial", 10, "bold"),
              bg=CLR["success"], fg="white",
              relief="flat", cursor="hand2",
              padx=16, pady=6,
              command=do_print
              ).pack(side="right",
                     padx=8, pady=6)
    tk.Button(bf, text="✖  Close",
              font=("Arial", 9),
              bg=CLR["danger"], fg="white",
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=win.destroy
              ).pack(side="right", pady=6)
    tk.Label(bf,
             text="ESC = Close  "
                  "| Ctrl+P = Print",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5", fg=CLR["muted"]
             ).pack(side="left", padx=10)
    win.bind("<Control-p>",
             lambda e: do_print())
