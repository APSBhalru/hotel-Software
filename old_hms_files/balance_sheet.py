"""
balance_sheet.py  –  Hotel Management System
Balance Sheet Module
- Assets = Liabilities + Equity
- Current + Fixed Assets
- Current + Long Term Liabilities
- Capital + Retained Earnings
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
    BalanceSheetFrame(parent, current_user, get_conn)


def get_hotel(get_conn):
    info = {"hotel_name": "My Hotel",
            "address": "", "gstin": ""}
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute("SELECT key,value FROM hotel_info")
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

class BalanceSheetFrame:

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
                 text="🏦  Balance Sheet",
                 font=("Arial", 13, "bold"),
                 bg=CLR["hdr"], fg="white"
                 ).pack(side="left", padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(ff, text="As on Date:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["dark"]
                 ).pack(side="left", padx=(12, 4), pady=8)

        self.v_date = tk.StringVar(value=str(date.today()))
        tk.Entry(ff, textvariable=self.v_date,
                 font=("Arial", 10), width=14,
                 bg=CLR["input"], relief="solid", bd=1
                 ).pack(side="left", padx=4, ipady=3)

        tk.Label(ff, text="From:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["dark"]
                 ).pack(side="left", padx=(12, 4))

        self.v_from = tk.StringVar(
            value=str(date.today().replace(day=1)))
        tk.Entry(ff, textvariable=self.v_from,
                 font=("Arial", 10), width=12,
                 bg=CLR["input"], relief="solid", bd=1
                 ).pack(side="left", padx=4, ipady=3)

        tk.Label(ff, text="To:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["dark"]
                 ).pack(side="left", padx=(8, 4))

        self.v_to = tk.StringVar(value=str(date.today()))
        tk.Entry(ff, textvariable=self.v_to,
                 font=("Arial", 10), width=12,
                 bg=CLR["input"], relief="solid", bd=1
                 ).pack(side="left", padx=4, ipady=3)

        tk.Button(ff, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=5,
                  command=self._load
                  ).pack(side="left", padx=10)

        # Summary cards
        cards = tk.Frame(self.parent, bg=CLR["bg"])
        cards.pack(fill="x", padx=12, pady=(0, 4))

        self.card_assets   = self._card(cards, "Total Assets",       "₹0", CLR["accent"],  0)
        self.card_liab     = self._card(cards, "Total Liabilities",  "₹0", CLR["danger"],  1)
        self.card_equity   = self._card(cards, "Equity / Capital",   "₹0", "#8E44AD",      2)
        self.card_balanced = self._card(cards, "Balance Check",      "—",  CLR["success"], 3)

        # Main content — two panels
        paned = tk.PanedWindow(self.parent,
                               orient="horizontal",
                               bg=CLR["bg"],
                               sashwidth=6)
        paned.pack(fill="both", expand=True,
                   padx=12, pady=(0, 4))

        # ── LEFT: Assets ──────────────────────────────────────
        left = tk.Frame(paned, bg=CLR["white"],
                        highlightbackground=CLR["border"],
                        highlightthickness=1)
        paned.add(left, minsize=320)

        tk.Label(left, text="  🔵  ASSETS",
                 font=("Arial", 10, "bold"),
                 bg="#1A5276", fg="white"
                 ).pack(fill="x", ipady=5)

        s1 = ttk.Style()
        s1.configure("AST.Treeview",
                     background=CLR["white"],
                     fieldbackground=CLR["white"],
                     rowheight=24, font=("Arial", 9))
        s1.configure("AST.Treeview.Heading",
                     background="#1A5276",
                     foreground="white",
                     font=("Arial", 9, "bold"))
        s1.map("AST.Treeview",
               background=[("selected", "#D6EAF8")],
               foreground=[("selected", "#1A5276")])

        self.ast_tree = ttk.Treeview(
            left,
            columns=("code", "account", "amount"),
            show="headings", style="AST.Treeview")

        for c, h, w in zip(
                ("code", "account", "amount"),
                ("Code", "Account Name", "Amount ₹"),
                (65, 210, 100)):
            self.ast_tree.heading(c, text=h)
            self.ast_tree.column(
                c, width=w,
                anchor="w" if c == "account" else "center")

        self.ast_tree.tag_configure("row",    background="#EBF5FB")
        self.ast_tree.tag_configure("alt",    background="#D6EAF8")
        self.ast_tree.tag_configure("section",background="#2E86C1", foreground="white")
        self.ast_tree.tag_configure("sub",    background="#AED6F1")
        self.ast_tree.tag_configure("total",  background="#1A5276", foreground="white")

        vsb1 = ttk.Scrollbar(left, orient="vertical",
                             command=self.ast_tree.yview)
        self.ast_tree.configure(yscrollcommand=vsb1.set)
        self.ast_tree.pack(side="left", fill="both", expand=True)
        vsb1.pack(side="right", fill="y")

        # ── RIGHT: Liabilities + Equity ───────────────────────
        right = tk.Frame(paned, bg=CLR["white"],
                         highlightbackground=CLR["border"],
                         highlightthickness=1)
        paned.add(right, minsize=320)

        tk.Label(right,
                 text="  🔴  LIABILITIES & EQUITY",
                 font=("Arial", 10, "bold"),
                 bg="#922B21", fg="white"
                 ).pack(fill="x", ipady=5)

        s2 = ttk.Style()
        s2.configure("LIB.Treeview",
                     background=CLR["white"],
                     fieldbackground=CLR["white"],
                     rowheight=24, font=("Arial", 9))
        s2.configure("LIB.Treeview.Heading",
                     background="#922B21",
                     foreground="white",
                     font=("Arial", 9, "bold"))
        s2.map("LIB.Treeview",
               background=[("selected", "#FDEDEC")],
               foreground=[("selected", "#922B21")])

        self.lib_tree = ttk.Treeview(
            right,
            columns=("code", "account", "amount"),
            show="headings", style="LIB.Treeview")

        for c, h, w in zip(
                ("code", "account", "amount"),
                ("Code", "Account Name", "Amount ₹"),
                (65, 210, 100)):
            self.lib_tree.heading(c, text=h)
            self.lib_tree.column(
                c, width=w,
                anchor="w" if c == "account" else "center")

        self.lib_tree.tag_configure("row",     background="#FDEDEC")
        self.lib_tree.tag_configure("alt",     background="#F5B7B1")
        self.lib_tree.tag_configure("section", background="#C0392B", foreground="white")
        self.lib_tree.tag_configure("equity",  background="#8E44AD", foreground="white")
        self.lib_tree.tag_configure("eq_row",  background="#F5EEF8")
        self.lib_tree.tag_configure("sub",     background="#FADBD8")
        self.lib_tree.tag_configure("total",   background="#922B21", foreground="white")
        self.lib_tree.tag_configure("grand",   background="#1B2A4A", foreground="white")

        vsb2 = ttk.Scrollbar(right, orient="vertical",
                             command=self.lib_tree.yview)
        self.lib_tree.configure(yscrollcommand=vsb2.set)
        self.lib_tree.pack(side="left", fill="both", expand=True)
        vsb2.pack(side="right", fill="y")

        # Bottom buttons
        btn_bar = tk.Frame(self.parent, bg="#E8EDF5", height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="📊  Export Excel",
                  font=("Arial", 9, "bold"),
                  bg=CLR["success"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._export_excel
                  ).pack(side="right", padx=6, pady=6)

        tk.Button(btn_bar, text="🖨️  Print Balance Sheet",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._print_bs
                  ).pack(side="right", pady=6)

        tk.Button(btn_bar, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["hdr"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._load
                  ).pack(side="right", padx=6, pady=6)

        tk.Label(btn_bar,
                 text="Assets = Liabilities + Equity",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["muted"]
                 ).pack(side="left", padx=10)

        self._load()

    def _card(self, parent, title, value, color, col):
        f = tk.Frame(parent, bg=CLR["white"],
                     highlightbackground=CLR["border"],
                     highlightthickness=1)
        f.grid(row=0, column=col,
               padx=6, pady=6,
               ipadx=10, ipady=8, sticky="nsew")
        parent.columnconfigure(col, weight=1)

        tk.Label(f, text=title,
                 font=("Arial", 8, "bold"),
                 bg=CLR["white"], fg=CLR["muted"]
                 ).pack(pady=(6, 2))
        lbl = tk.Label(f, text=value,
                       font=("Arial", 13, "bold"),
                       bg=CLR["white"], fg=color)
        lbl.pack(pady=(0, 6))
        tk.Frame(f, bg=color, height=4).pack(fill="x", side="bottom")
        return lbl

    def _get_account_balance(self, cur, acc_id, as_on):
        """Get net balance of account up to given date."""
        cur.execute("""
            SELECT
                COALESCE(SUM(jl.debit), 0),
                COALESCE(SUM(jl.credit), 0)
            FROM journal_lines jl
            JOIN journal_entries je
                 ON je.id = jl.entry_id
            WHERE jl.account_id = %s
              AND je.entry_date <= %s
        """, (acc_id, as_on))
        row = cur.fetchone()
        return float(row[0] or 0), float(row[1] or 0)

    def _load(self):
        for t in [self.ast_tree, self.lib_tree]:
            for r in t.get_children():
                t.delete(r)

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            as_on = self.v_to.get()

            # Get all accounts
            cur.execute("""
                SELECT id, code, name, type
                FROM coa
                WHERE is_active=TRUE
                ORDER BY code
            """)
            all_accounts = cur.fetchall()

            # Calculate net profit/loss for period
            # (Income - Expense for current period)
            cur.execute("""
                SELECT
                    COALESCE(SUM(
                        CASE WHEN c.type='Income'
                             THEN jl.credit - jl.debit
                             ELSE 0 END), 0)
                    -
                    COALESCE(SUM(
                        CASE WHEN c.type='Expense'
                             THEN jl.debit - jl.credit
                             ELSE 0 END), 0)
                FROM journal_lines jl
                JOIN journal_entries je ON je.id = jl.entry_id
                JOIN coa c ON c.id = jl.account_id
                WHERE je.entry_date BETWEEN %s AND %s
            """, (self.v_from.get(), self.v_to.get()))
            net_profit = float(
                cur.fetchone()[0] or 0)

            # Categorize accounts
            assets     = []
            liabilities= []
            equity     = []

            for acc in all_accounts:
                acc_id = acc[0]
                dr, cr = self._get_account_balance(
                    cur, acc_id, as_on)
                net = dr - cr

                if acc[3] == "Asset":
                    if net != 0:
                        assets.append({
                            "id":   acc_id,
                            "code": acc[1],
                            "name": acc[2],
                            "balance": net,
                        })
                elif acc[3] == "Liability":
                    if net != 0:
                        liabilities.append({
                            "id":   acc_id,
                            "code": acc[1],
                            "name": acc[2],
                            "balance": abs(net),
                        })
                elif acc[3] == "Equity":
                    if net != 0:
                        equity.append({
                            "id":   acc_id,
                            "code": acc[1],
                            "name": acc[2],
                            "balance": abs(net),
                        })

            cur.close(); conn.close()

            # ── Fill Assets ───────────────────
            total_assets = 0.0

            self.ast_tree.insert(
                "", "end",
                values=("", "ASSETS", ""),
                tags=("section",))

            for i, acc in enumerate(assets):
                bal = acc["balance"]
                total_assets += bal
                tag = "row" if i % 2 == 0 else "alt"
                self.ast_tree.insert(
                    "", "end",
                    values=(acc["code"],
                             acc["name"],
                             f"₹{bal:,.2f}"),
                    tags=(tag,))

            self.ast_tree.insert(
                "", "end",
                values=("", "Total Assets",
                         f"₹{total_assets:,.2f}"),
                tags=("total",))

            # ── Fill Liabilities + Equity ─────
            total_liab   = 0.0
            total_equity = 0.0

            # Liabilities section
            self.lib_tree.insert(
                "", "end",
                values=("", "LIABILITIES", ""),
                tags=("section",))

            for i, acc in enumerate(liabilities):
                bal = acc["balance"]
                total_liab += bal
                tag = "row" if i % 2 == 0 else "alt"
                self.lib_tree.insert(
                    "", "end",
                    values=(acc["code"],
                             acc["name"],
                             f"₹{bal:,.2f}"),
                    tags=(tag,))

            self.lib_tree.insert(
                "", "end",
                values=("", "Total Liabilities",
                         f"₹{total_liab:,.2f}"),
                tags=("total",))

            # Equity section
            self.lib_tree.insert(
                "", "end",
                values=("", "", ""),
                tags=("row",))
            self.lib_tree.insert(
                "", "end",
                values=("", "EQUITY / CAPITAL", ""),
                tags=("equity",))

            for i, acc in enumerate(equity):
                bal = acc["balance"]
                total_equity += bal
                tag = "eq_row"
                self.lib_tree.insert(
                    "", "end",
                    values=(acc["code"],
                             acc["name"],
                             f"₹{bal:,.2f}"),
                    tags=(tag,))

            # Add Net Profit to Equity
            if net_profit != 0:
                np_label = ("Net Profit (Current Period)"
                            if net_profit >= 0
                            else "Net Loss (Current Period)")
                np_val   = abs(net_profit)
                if net_profit >= 0:
                    total_equity += np_val
                else:
                    total_equity -= np_val
                self.lib_tree.insert(
                    "", "end",
                    values=("", np_label,
                             f"₹{np_val:,.2f}"),
                    tags=("eq_row",))

            self.lib_tree.insert(
                "", "end",
                values=("", "Total Equity",
                         f"₹{total_equity:,.2f}"),
                tags=("total",))

            # Grand Total Liab + Equity
            grand_total = total_liab + total_equity
            self.lib_tree.insert(
                "", "end",
                values=("",
                         "Total Liab + Equity",
                         f"₹{grand_total:,.2f}"),
                tags=("grand",))

            # Grand Total Assets
            self.ast_tree.insert(
                "", "end",
                values=("",
                         "Total Assets",
                         f"₹{total_assets:,.2f}"),
                tags=("grand",))

            # Update cards
            self.card_assets.config(
                text=f"₹{total_assets:,.2f}")
            self.card_liab.config(
                text=f"₹{total_liab:,.2f}")
            self.card_equity.config(
                text=f"₹{total_equity:,.2f}")

            diff = abs(total_assets - grand_total)
            if diff < 0.01:
                self.card_balanced.config(
                    text="✅  BALANCED",
                    fg=CLR["success"])
            else:
                self.card_balanced.config(
                    text=f"❌  DIFF: ₹{diff:,.2f}",
                    fg=CLR["danger"])

            # Store for print/export
            self._data = {
                "assets":       assets,
                "liabilities":  liabilities,
                "equity":       equity,
                "net_profit":   net_profit,
                "total_assets": total_assets,
                "total_liab":   total_liab,
                "total_equity": total_equity,
                "grand_total":  grand_total,
                "as_on":        as_on,
                "from":         self.v_from.get(),
                "to":           self.v_to.get(),
            }

        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _print_bs(self):
        if not self._data:
            messagebox.showwarning(
                "Empty", "Pehle generate karein")
            return

        d  = self._data
        h  = self.hotel
        W  = 82

        lines = []
        lines.append("=" * W)
        lines.append(
            h.get("hotel_name", "Hotel").center(W))
        if h.get("address"):
            lines.append(h["address"].center(W))
        lines.append("BALANCE SHEET".center(W))
        lines.append(
            f"As on: {d['as_on']}".center(W))
        lines.append("=" * W)

        # Two column layout
        ast_lines = []
        lib_lines = []

        # Assets
        ast_lines.append(f"{'ASSETS':^38}")
        ast_lines.append("-" * 38)
        for acc in d["assets"]:
            nm = str(acc["name"])[:22]
            ast_lines.append(
                f"  {nm:<22}"
                f"{acc['balance']:>12,.2f}")
        ast_lines.append("-" * 38)
        ast_lines.append(
            f"  {'Total Assets':<22}"
            f"{d['total_assets']:>12,.2f}")
        ast_lines.append("=" * 38)
        ast_lines.append(
            f"  {'TOTAL ASSETS':<22}"
            f"{d['total_assets']:>12,.2f}")

        # Liabilities
        lib_lines.append(
            f"{'LIABILITIES':^38}")
        lib_lines.append("-" * 38)
        for acc in d["liabilities"]:
            nm = str(acc["name"])[:22]
            lib_lines.append(
                f"  {nm:<22}"
                f"{acc['balance']:>12,.2f}")
        lib_lines.append("-" * 38)
        lib_lines.append(
            f"  {'Total Liabilities':<22}"
            f"{d['total_liab']:>12,.2f}")

        # Equity
        lib_lines.append("")
        lib_lines.append(
            f"{'EQUITY / CAPITAL':^38}")
        lib_lines.append("-" * 38)
        for acc in d["equity"]:
            nm = str(acc["name"])[:22]
            lib_lines.append(
                f"  {nm:<22}"
                f"{acc['balance']:>12,.2f}")

        net = d["net_profit"]
        if net != 0:
            np_lbl = ("Net Profit"
                      if net >= 0
                      else "Net Loss")
            lib_lines.append(
                f"  {np_lbl:<22}"
                f"{abs(net):>12,.2f}")

        lib_lines.append("-" * 38)
        lib_lines.append(
            f"  {'Total Equity':<22}"
            f"{d['total_equity']:>12,.2f}")
        lib_lines.append("=" * 38)
        lib_lines.append(
            f"  {'TOTAL LIAB+EQUITY':<22}"
            f"{d['grand_total']:>12,.2f}")

        # Pad to same length
        max_len = max(len(ast_lines),
                      len(lib_lines))
        ast_lines += [""] * (max_len - len(ast_lines))
        lib_lines += [""] * (max_len - len(lib_lines))

        for al, ll in zip(ast_lines, lib_lines):
            lines.append(f"{al:<40}  {ll}")

        lines.append("=" * W)

        diff = abs(d["total_assets"] - d["grand_total"])
        if diff < 0.01:
            lines.append(
                "✅  BALANCE SHEET IS BALANCED".center(W))
        else:
            lines.append(
                f"❌  DIFFERENCE: ₹{diff:,.2f}".center(W))

        lines.append("=" * W)

        _print_text("\n".join(lines),
                    "Balance Sheet",
                    self.parent)

    def _export_excel(self):
        if not self._data:
            messagebox.showwarning(
                "Empty", "Pehle generate karein")
            return

        try:
            from openpyxl import Workbook
            from openpyxl.styles import (
                Font, PatternFill,
                Alignment, Border, Side)
        except ImportError:
            messagebox.showerror(
                "Missing", "pip install openpyxl")
            return

        d  = self._data
        h  = self.hotel
        wb = Workbook()
        ws = wb.active
        ws.title = "Balance Sheet"
        ws.sheet_view.showGridLines = False

        thin = Side(style="thin", color="CCCCCC")
        bdr  = Border(left=thin, right=thin,
                      top=thin, bottom=thin)

        def xl_cell(row, col, val,
                    bold=False, size=9,
                    fg="2C3E50", bg=None,
                    align="center",
                    num_fmt=None):
            c = ws.cell(row, col, val)
            c.font      = Font(bold=bold, size=size,
                               color=fg, name="Arial")
            c.alignment = Alignment(
                horizontal=align,
                vertical="center")
            c.border    = bdr
            if bg:
                c.fill = PatternFill(
                    "solid", fgColor=bg)
            if num_fmt:
                c.number_format = num_fmt
            return c

        # Title
        ws.merge_cells("A1:F1")
        xl_cell(1, 1,
                h.get("hotel_name", "Hotel"),
                bold=True, size=13,
                fg="FFFFFF", bg="1B2A4A")
        ws.row_dimensions[1].height = 28

        ws.merge_cells("A2:F2")
        xl_cell(2, 1,
                f"BALANCE SHEET  |  As on: {d['as_on']}",
                bold=True, size=10,
                fg="FFFFFF", bg="2E4057")
        ws.row_dimensions[2].height = 20

        # Column headers
        for col, text, bg in [
                (1, "Code",       "1A5276"),
                (2, "ASSETS",     "1A5276"),
                (3, "Amount ₹",   "1A5276"),
                (4, "Code",       "922B21"),
                (5, "LIAB/EQUITY","922B21"),
                (6, "Amount ₹",   "922B21"),
        ]:
            xl_cell(3, col, text,
                    bold=True, fg="FFFFFF", bg=bg)
        ws.row_dimensions[3].height = 20

        row_num = 4

        # Assets section header
        ws.merge_cells(
            start_row=row_num,
            start_column=1,
            end_row=row_num,
            end_column=3)
        xl_cell(row_num, 1, "ASSETS",
                bold=True, fg="FFFFFF",
                bg="2E86C1")
        for j in (2, 3):
            xl_cell(row_num, j, "",
                    bg="2E86C1")
        ws.row_dimensions[row_num].height = 18

        # Liab+Equity header
        ws.merge_cells(
            start_row=row_num,
            start_column=4,
            end_row=row_num,
            end_column=6)
        xl_cell(row_num, 4,
                "LIABILITIES & EQUITY",
                bold=True, fg="FFFFFF",
                bg="C0392B")
        for j in (5, 6):
            xl_cell(row_num, j, "",
                    bg="C0392B")
        row_num += 1

        # Build parallel rows
        # Assets list
        ast_data = [(a["code"], a["name"],
                     a["balance"])
                    for a in d["assets"]]
        ast_data.append(
            ("", "Total Assets",
             d["total_assets"]))

        # Liabilities list
        lib_data = [(l["code"], l["name"],
                     l["balance"])
                    for l in d["liabilities"]]
        lib_data.append(
            ("", "Total Liabilities",
             d["total_liab"]))
        lib_data.append(("", "", 0))
        lib_data.append(
            ("", "── EQUITY ──", 0))

        for eq in d["equity"]:
            lib_data.append(
                (eq["code"], eq["name"],
                 eq["balance"]))

        net = d["net_profit"]
        if net != 0:
            lib_data.append((
                "",
                "Net Profit"
                if net >= 0
                else "Net Loss",
                abs(net)))

        lib_data.append(
            ("", "Total Equity",
             d["total_equity"]))
        lib_data.append(
            ("", "Total Liab+Equity",
             d["grand_total"]))

        max_rows = max(len(ast_data),
                       len(lib_data))
        for i in range(max_rows):
            is_last_ast = (
                i == len(ast_data) - 1)
            is_last_lib = (
                i == len(lib_data) - 1)

            # Asset side
            if i < len(ast_data):
                a = ast_data[i]
                bg_a = ("1A5276"
                        if is_last_ast
                        else "EBF5FB"
                        if i % 2 == 0
                        else "D6EAF8")
                fg_a = ("FFFFFF"
                        if is_last_ast
                        else "2C3E50")
                xl_cell(row_num, 1, a[0],
                        bold=is_last_ast,
                        fg=fg_a, bg=bg_a)
                xl_cell(row_num, 2, a[1],
                        bold=is_last_ast,
                        fg=fg_a, bg=bg_a,
                        align="left")
                xl_cell(row_num, 3,
                        a[2] if a[2] != 0
                        else "",
                        bold=is_last_ast,
                        fg=fg_a, bg=bg_a,
                        num_fmt='#,##0.00')
            else:
                for j in (1, 2, 3):
                    xl_cell(row_num, j, "")

            # Liab side
            if i < len(lib_data):
                l = lib_data[i]
                is_eq_hdr = (
                    str(l[1]).startswith("──"))
                is_tot    = (
                    "Total" in str(l[1]))
                is_grand  = (
                    "Liab+Equity" in str(l[1]))

                if is_grand:
                    bg_l = "1B2A4A"
                    fg_l = "FFFFFF"
                elif is_eq_hdr:
                    bg_l = "8E44AD"
                    fg_l = "FFFFFF"
                elif is_tot:
                    bg_l = "922B21"
                    fg_l = "FFFFFF"
                elif i % 2 == 0:
                    bg_l = "FDEDEC"
                    fg_l = "2C3E50"
                else:
                    bg_l = "FADBD8"
                    fg_l = "2C3E50"

                bold_l = (is_tot or is_grand
                          or is_eq_hdr)
                xl_cell(row_num, 4, l[0],
                        bold=bold_l,
                        fg=fg_l, bg=bg_l)
                xl_cell(row_num, 5, l[1],
                        bold=bold_l,
                        fg=fg_l, bg=bg_l,
                        align="left")
                xl_cell(row_num, 6,
                        l[2] if l[2] != 0
                        else "",
                        bold=bold_l,
                        fg=fg_l, bg=bg_l,
                        num_fmt='#,##0.00')
            else:
                for j in (4, 5, 6):
                    xl_cell(row_num, j, "")

            row_num += 1

        # Balance check row
        diff = abs(d["total_assets"]
                   - d["grand_total"])
        ws.merge_cells(
            start_row=row_num,
            start_column=1,
            end_row=row_num,
            end_column=6)
        bc_text = (
            "✅  BALANCE SHEET IS BALANCED"
            if diff < 0.01
            else f"❌  DIFFERENCE: ₹{diff:,.2f}")
        bc_bg = "145A32" if diff < 0.01 else "922B21"
        xl_cell(row_num, 1, bc_text,
                bold=True, size=10,
                fg="FFFFFF", bg=bc_bg)
        for j in range(2, 7):
            c = ws.cell(row_num, j, "")
            c.fill = PatternFill(
                "solid", fgColor=bc_bg)
        ws.row_dimensions[row_num].height = 22

        # Summary rows below
        row_num += 2
        summary = [
            ("Total Assets",
             d["total_assets"], "EBF5FB"),
            ("Total Liabilities",
             d["total_liab"],   "FDEDEC"),
            ("Total Equity",
             d["total_equity"], "F5EEF8"),
            ("Net Profit/Loss",
             d["net_profit"],   "EAFAF1"
             if d["net_profit"] >= 0
             else "FDEDEC"),
        ]
        xl_cell(row_num, 1, "SUMMARY",
                bold=True, size=10,
                fg="1B2A4A")
        row_num += 1
        for lbl, amt, bg in summary:
            xl_cell(row_num, 1, lbl,
                    bold=True, bg=bg,
                    align="left")
            xl_cell(row_num, 2, amt,
                    bold=True, bg=bg,
                    num_fmt='#,##0.00')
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
                f"Balance_Sheet_"
                f"{date.today()}.xlsx"))
        if not path:
            return
        try:
            wb.save(path)
            messagebox.showinfo(
                "✅ Exported",
                f"Balance Sheet Excel:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))


def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("700x700")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()-700)//2
    y = (win.winfo_screenheight()-700)//2
    win.geometry(f"700x700+{x}+{y}")
    win.bind("<Escape>", lambda e: win.destroy())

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

    bf = tk.Frame(win, bg="#E8EDF5", height=46)
    bf.pack(fill="x", side="bottom")
    bf.pack_propagate(False)

    def do_print():
        try:
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt",
                delete=False, encoding="utf-8")
            tmp.write(text)
            path = tmp.name
            tmp.close()
            import platform, subprocess
            if platform.system() == "Windows":
                subprocess.run(
                    ["notepad.exe", "/p", path],
                    timeout=10)
            else:
                subprocess.run(["lpr", path])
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
              ).pack(side="right", padx=8, pady=6)
    tk.Button(bf, text="✖  Close",
              font=("Arial", 9),
              bg=CLR["danger"], fg="white",
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=win.destroy
              ).pack(side="right", pady=6)
    tk.Label(bf, text="ESC = Close  | Ctrl+P = Print",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5", fg=CLR["muted"]
             ).pack(side="left", padx=10)
    win.bind("<Control-p>", lambda e: do_print())
