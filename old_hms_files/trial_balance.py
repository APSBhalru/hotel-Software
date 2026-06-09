"""
trial_balance.py  –  Hotel Management System
Trial Balance Module
- All accounts Dr/Cr totals
- Opening + Period + Closing
- Difference check (Dr = Cr)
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
    TrialBalanceFrame(parent, current_user, get_conn)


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

class TrialBalanceFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = get_hotel(get_conn)
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self.parent,
                       bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="⚖️  Trial Balance",
                 font=("Arial", 13, "bold"),
                 bg=CLR["hdr"], fg="white"
                 ).pack(side="left", padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=(10, 4))

        def flbl(t):
            tk.Label(ff, text=t,
                     font=("Arial", 9, "bold"),
                     bg=CLR["white"], fg=CLR["dark"]
                     ).pack(side="left",
                            padx=(10, 3), pady=8)

        def fentry(var, w=12):
            e = tk.Entry(ff, textvariable=var,
                         font=("Arial", 10), width=w,
                         bg=CLR["input"],
                         relief="solid", bd=1)
            e.pack(side="left", padx=3, ipady=3)
            return e

        flbl("As on Date:")
        self.v_date = tk.StringVar(
            value=str(date.today()))
        fentry(self.v_date)

        flbl("From:")
        self.v_from = tk.StringVar(
            value=str(date.today().replace(day=1)))
        fentry(self.v_from)

        flbl("To:")
        self.v_to = tk.StringVar(
            value=str(date.today()))
        fentry(self.v_to)

        # Show zero balance option
        self.v_show_zero = tk.BooleanVar(value=False)
        tk.Checkbutton(
            ff, text="Show Zero Balance",
            variable=self.v_show_zero,
            font=("Arial", 9),
            bg=CLR["white"], fg=CLR["dark"],
            activebackground=CLR["white"],
            cursor="hand2"
        ).pack(side="left", padx=10)

        tk.Button(ff, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=5,
                  command=self._load
                  ).pack(side="left", padx=8)

        # Summary bar
        sb = tk.Frame(self.parent, bg="#EBF3FB",
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        sb.pack(fill="x", padx=12, pady=(0, 4))

        self.lbl_accs   = self._sl(sb, "Accounts: 0")
        self.lbl_tot_dr = self._sl(sb, "Total Dr: ₹0",
                                   CLR["success"])
        self.lbl_tot_cr = self._sl(sb, "Total Cr: ₹0",
                                   CLR["danger"])
        self.lbl_diff   = self._sl(sb, "Diff: ₹0 ✅",
                                   CLR["success"])

        # Treeview
        tf = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        cols   = ("code", "account", "type",
                  "op_dr", "op_cr",
                  "pd_dr", "pd_cr",
                  "cl_dr", "cl_cr")
        hdrs   = ("Code", "Account Name", "Type",
                  "Opening Dr", "Opening Cr",
                  "Period Dr", "Period Cr",
                  "Closing Dr", "Closing Cr")
        widths = (65, 220, 85,
                  90, 90,
                  90, 90,
                  95, 95)

        s = ttk.Style()
        s.configure("TB.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24,
                    font=("Arial", 9))
        s.configure("TB.Treeview.Heading",
                    background=CLR["hdr"],
                    foreground="white",
                    font=("Arial", 9, "bold"))
        s.map("TB.Treeview",
              background=[("selected", "#D6EAF8")],
              foreground=[("selected", CLR["dark"])])

        self.tb_tree = ttk.Treeview(
            tf, columns=cols,
            show="headings", style="TB.Treeview")

        for c, h, w in zip(cols, hdrs, widths):
            self.tb_tree.heading(c, text=h)
            self.tb_tree.column(
                c, width=w,
                anchor="w" if c == "account"
                else "center")

        # Color tags by type
        self.tb_tree.tag_configure(
            "Asset",     background="#EBF5FB")
        self.tb_tree.tag_configure(
            "Income",    background="#EAFAF1")
        self.tb_tree.tag_configure(
            "Liability", background="#FDEDEC")
        self.tb_tree.tag_configure(
            "Expense",   background="#FEF9E7")
        self.tb_tree.tag_configure(
            "Equity",    background="#F5EEF8")
        self.tb_tree.tag_configure(
            "total",     background=CLR["hdr"],
            foreground="white")
        self.tb_tree.tag_configure(
            "section",   background="#2E4057",
            foreground="white")

        vsb = ttk.Scrollbar(tf, orient="vertical",
                            command=self.tb_tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",
                            command=self.tb_tree.xview)
        self.tb_tree.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        self.tb_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        # Bottom buttons
        btn_bar = tk.Frame(self.parent, bg="#E8EDF5",
                           height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="📊  Export Excel",
                  font=("Arial", 9, "bold"),
                  bg=CLR["success"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._export_excel
                  ).pack(side="right", padx=6, pady=6)

        tk.Button(btn_bar, text="🖨️  Print",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._print_tb
                  ).pack(side="right", pady=6)

        tk.Button(btn_bar, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["hdr"], fg="white",
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._load
                  ).pack(side="right",
                         padx=6, pady=6)

        tk.Label(btn_bar,
                 text="Dr = Cr hona chahiye — balanced trial balance",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["muted"]
                 ).pack(side="left", padx=10)

        self._load()

    def _sl(self, parent, text, color=None):
        c = color or CLR["accent"]
        lbl = tk.Label(parent, text=text,
                       font=("Arial", 9, "bold"),
                       bg="#EBF3FB", fg=c,
                       padx=14, pady=5)
        lbl.pack(side="left")
        return lbl

    def _load(self):
        for r in self.tb_tree.get_children():
            self.tb_tree.delete(r)

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Get all active accounts
            cur.execute("""
                SELECT id, code, name, type
                FROM coa
                WHERE is_active=TRUE
                ORDER BY code
            """)
            accounts = cur.fetchall()

            # For each account get
            # opening + period totals
            results = []
            for acc in accounts:
                acc_id = acc[0]

                # Opening (before from date)
                cur.execute("""
                    SELECT
                        COALESCE(SUM(jl.debit),0),
                        COALESCE(SUM(jl.credit),0)
                    FROM journal_lines jl
                    JOIN journal_entries je
                         ON je.id=jl.entry_id
                    WHERE jl.account_id=%s
                      AND je.entry_date < %s
                """, (acc_id, self.v_from.get()))
                ob = cur.fetchone()
                op_dr = float(ob[0] or 0)
                op_cr = float(ob[1] or 0)

                # Period transactions
                cur.execute("""
                    SELECT
                        COALESCE(SUM(jl.debit),0),
                        COALESCE(SUM(jl.credit),0)
                    FROM journal_lines jl
                    JOIN journal_entries je
                         ON je.id=jl.entry_id
                    WHERE jl.account_id=%s
                      AND je.entry_date
                          BETWEEN %s AND %s
                """, (acc_id,
                      self.v_from.get(),
                      self.v_to.get()))
                pd = cur.fetchone()
                pd_dr = float(pd[0] or 0)
                pd_cr = float(pd[1] or 0)

                # Closing = opening + period
                cl_dr_total = op_dr + pd_dr
                cl_cr_total = op_cr + pd_cr

                # Net balance
                net = cl_dr_total - cl_cr_total
                if net >= 0:
                    cl_dr = net
                    cl_cr = 0.0
                else:
                    cl_dr = 0.0
                    cl_cr = abs(net)

                # Skip zero balance if checkbox off
                if (not self.v_show_zero.get()
                        and op_dr == 0
                        and op_cr == 0
                        and pd_dr == 0
                        and pd_cr == 0):
                    continue

                results.append({
                    "id":    acc_id,
                    "code":  acc[1],
                    "name":  acc[2],
                    "type":  acc[3],
                    "op_dr": op_dr,
                    "op_cr": op_cr,
                    "pd_dr": pd_dr,
                    "pd_cr": pd_cr,
                    "cl_dr": cl_dr,
                    "cl_cr": cl_cr,
                })

            cur.close(); conn.close()

            # Group by type and insert
            type_order = ["Asset", "Liability",
                          "Income", "Expense",
                          "Equity"]
            type_labels = {
                "Asset":     "🔵  ASSETS",
                "Liability": "🔴  LIABILITIES",
                "Income":    "🟢  INCOME",
                "Expense":   "🟡  EXPENSES",
                "Equity":    "🟣  EQUITY",
            }

            tot_op_dr = tot_op_cr = 0.0
            tot_pd_dr = tot_pd_cr = 0.0
            tot_cl_dr = tot_cl_cr = 0.0
            acc_count = 0

            for atype in type_order:
                type_rows = [
                    r for r in results
                    if r["type"] == atype]
                if not type_rows:
                    continue

                # Section header
                self.tb_tree.insert(
                    "", "end",
                    values=(
                        "", type_labels[atype],
                        "", "", "", "", "", "", ""),
                    tags=("section",))

                s_op_dr = s_op_cr = 0.0
                s_pd_dr = s_pd_cr = 0.0
                s_cl_dr = s_cl_cr = 0.0

                for row in type_rows:
                    self.tb_tree.insert(
                        "", "end",
                        values=(
                            row["code"],
                            row["name"],
                            row["type"],
                            f"₹{row['op_dr']:,.2f}"
                            if row["op_dr"] > 0
                            else "",
                            f"₹{row['op_cr']:,.2f}"
                            if row["op_cr"] > 0
                            else "",
                            f"₹{row['pd_dr']:,.2f}"
                            if row["pd_dr"] > 0
                            else "",
                            f"₹{row['pd_cr']:,.2f}"
                            if row["pd_cr"] > 0
                            else "",
                            f"₹{row['cl_dr']:,.2f}"
                            if row["cl_dr"] > 0
                            else "",
                            f"₹{row['cl_cr']:,.2f}"
                            if row["cl_cr"] > 0
                            else ""),
                        tags=(atype,))

                    s_op_dr += row["op_dr"]
                    s_op_cr += row["op_cr"]
                    s_pd_dr += row["pd_dr"]
                    s_pd_cr += row["pd_cr"]
                    s_cl_dr += row["cl_dr"]
                    s_cl_cr += row["cl_cr"]
                    acc_count += 1

                # Sub-total row
                self.tb_tree.insert(
                    "", "end",
                    values=(
                        "",
                        f"  Sub-Total {atype}",
                        "",
                        f"₹{s_op_dr:,.2f}",
                        f"₹{s_op_cr:,.2f}",
                        f"₹{s_pd_dr:,.2f}",
                        f"₹{s_pd_cr:,.2f}",
                        f"₹{s_cl_dr:,.2f}",
                        f"₹{s_cl_cr:,.2f}"),
                    tags=("section",))

                tot_op_dr += s_op_dr
                tot_op_cr += s_op_cr
                tot_pd_dr += s_pd_dr
                tot_pd_cr += s_pd_cr
                tot_cl_dr += s_cl_dr
                tot_cl_cr += s_cl_cr

            # Grand Total row
            self.tb_tree.insert(
                "", "end",
                values=(
                    "", "GRAND TOTAL", "",
                    f"₹{tot_op_dr:,.2f}",
                    f"₹{tot_op_cr:,.2f}",
                    f"₹{tot_pd_dr:,.2f}",
                    f"₹{tot_pd_cr:,.2f}",
                    f"₹{tot_cl_dr:,.2f}",
                    f"₹{tot_cl_cr:,.2f}"),
                tags=("total",))

            # Update summary
            self.lbl_accs.config(
                text=f"Accounts: {acc_count}")
            self.lbl_tot_dr.config(
                text=f"Closing Dr: "
                     f"₹{tot_cl_dr:,.2f}")
            self.lbl_tot_cr.config(
                text=f"Closing Cr: "
                     f"₹{tot_cl_cr:,.2f}")

            diff = abs(tot_cl_dr - tot_cl_cr)
            if diff < 0.01:
                self.lbl_diff.config(
                    text="Diff: ₹0 ✅ Balanced!",
                    fg=CLR["success"])
            else:
                self.lbl_diff.config(
                    text=f"Diff: ₹{diff:,.2f} ❌",
                    fg=CLR["danger"])

            # Store for print/export
            self._results    = results
            self._totals     = {
                "op_dr": tot_op_dr,
                "op_cr": tot_op_cr,
                "pd_dr": tot_pd_dr,
                "pd_cr": tot_pd_cr,
                "cl_dr": tot_cl_dr,
                "cl_cr": tot_cl_cr,
            }

        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _print_tb(self):
        if not hasattr(self, "_results"):
            messagebox.showwarning(
                "Empty", "Pehle generate karein")
            return

        h = self.hotel
        W = 110
        lines = []
        lines.append("=" * W)
        lines.append(
            h.get("hotel_name", "Hotel").center(W))
        if h.get("address"):
            lines.append(h["address"].center(W))
        lines.append("TRIAL BALANCE".center(W))
        lines.append(
            f"Period: {self.v_from.get()}"
            f"  to  {self.v_to.get()}".center(W))
        lines.append("=" * W)
        lines.append(
            f"{'Code':<8}"
            f"{'Account Name':<30}"
            f"{'Type':<12}"
            f"{'Opening Dr':>12}"
            f"{'Opening Cr':>12}"
            f"{'Period Dr':>12}"
            f"{'Period Cr':>12}"
            f"{'Closing Dr':>12}"
            f"{'Closing Cr':>12}")
        lines.append("-" * W)

        type_order = ["Asset", "Liability",
                      "Income", "Expense",
                      "Equity"]

        for atype in type_order:
            type_rows = [
                r for r in self._results
                if r["type"] == atype]
            if not type_rows:
                continue

            lines.append(
                f"\n  ── {atype.upper()} ──")

            s_op_dr=s_op_cr=0.0
            s_pd_dr=s_pd_cr=0.0
            s_cl_dr=s_cl_cr=0.0

            for row in type_rows:
                lines.append(
                    f"{row['code']:<8}"
                    f"{row['name'][:30]:<30}"
                    f"{row['type']:<12}"
                    f"{row['op_dr']:>12,.2f}"
                    f"{row['op_cr']:>12,.2f}"
                    f"{row['pd_dr']:>12,.2f}"
                    f"{row['pd_cr']:>12,.2f}"
                    f"{row['cl_dr']:>12,.2f}"
                    f"{row['cl_cr']:>12,.2f}")
                s_op_dr += row["op_dr"]
                s_op_cr += row["op_cr"]
                s_pd_dr += row["pd_dr"]
                s_pd_cr += row["pd_cr"]
                s_cl_dr += row["cl_dr"]
                s_cl_cr += row["cl_cr"]

            lines.append(
                f"{'':8}"
                f"{'Sub-Total '+atype:<30}"
                f"{'':12}"
                f"{s_op_dr:>12,.2f}"
                f"{s_op_cr:>12,.2f}"
                f"{s_pd_dr:>12,.2f}"
                f"{s_pd_cr:>12,.2f}"
                f"{s_cl_dr:>12,.2f}"
                f"{s_cl_cr:>12,.2f}")

        t = self._totals
        lines.append("=" * W)
        lines.append(
            f"{'':8}"
            f"{'GRAND TOTAL':<30}"
            f"{'':12}"
            f"{t['op_dr']:>12,.2f}"
            f"{t['op_cr']:>12,.2f}"
            f"{t['pd_dr']:>12,.2f}"
            f"{t['pd_cr']:>12,.2f}"
            f"{t['cl_dr']:>12,.2f}"
            f"{t['cl_cr']:>12,.2f}")
        lines.append("=" * W)

        diff = abs(t["cl_dr"] - t["cl_cr"])
        if diff < 0.01:
            lines.append(
                "✅  TRIAL BALANCE IS BALANCED"
                .center(W))
        else:
            lines.append(
                f"❌  DIFFERENCE: ₹{diff:,.2f}"
                .center(W))

        _print_text("\n".join(lines),
                    "Trial Balance",
                    self.parent)

    def _export_excel(self):
        if not hasattr(self, "_results"):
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
                "Missing",
                "pip install openpyxl")
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "Trial Balance"
        ws.sheet_view.showGridLines = False

        thin = Side(style="thin", color="CCCCCC")
        bdr  = Border(left=thin, right=thin,
                      top=thin, bottom=thin)

        h = self.hotel

        # Title rows
        ws.merge_cells("A1:I1")
        c = ws["A1"]
        c.value = h.get("hotel_name", "Hotel")
        c.font  = Font(bold=True, size=13,
                       color="FFFFFF", name="Arial")
        c.fill  = PatternFill("solid", fgColor="1B2A4A")
        c.alignment = Alignment(horizontal="center")
        ws.row_dimensions[1].height = 28

        ws.merge_cells("A2:I2")
        c2 = ws["A2"]
        c2.value = (f"TRIAL BALANCE  |  "
                    f"{self.v_from.get()} to "
                    f"{self.v_to.get()}")
        c2.font  = Font(bold=True, size=10,
                        color="FFFFFF", name="Arial")
        c2.fill  = PatternFill("solid", fgColor="2E4057")
        c2.alignment = Alignment(horizontal="center")
        ws.row_dimensions[2].height = 20

        # Column headers — 3 groups
        # Opening | Period | Closing
        for col, text, bg in [
                (1, "Code",         "1B2A4A"),
                (2, "Account Name", "1B2A4A"),
                (3, "Type",         "1B2A4A"),
                (4, "Opening Dr ₹", "1A5276"),
                (5, "Opening Cr ₹", "1A5276"),
                (6, "Period Dr ₹",  "145A32"),
                (7, "Period Cr ₹",  "145A32"),
                (8, "Closing Dr ₹", "6E2F1A"),
                (9, "Closing Cr ₹", "6E2F1A"),
        ]:
            c = ws.cell(3, col, text)
            c.font      = Font(bold=True, size=9,
                               color="FFFFFF",
                               name="Arial")
            c.fill      = PatternFill("solid",
                                       fgColor=bg)
            c.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True)
            c.border    = bdr
        ws.row_dimensions[3].height = 22

        # Data
        row_num = 4
        type_order  = ["Asset", "Liability",
                       "Income", "Expense",
                       "Equity"]
        type_colors = {
            "Asset":     "EBF5FB",
            "Liability": "FDEDEC",
            "Income":    "EAFAF1",
            "Expense":   "FEF9E7",
            "Equity":    "F5EEF8",
        }
        section_bg = "2E4057"

        for atype in type_order:
            type_rows = [
                r for r in self._results
                if r["type"] == atype]
            if not type_rows:
                continue

            # Section header
            ws.merge_cells(
                start_row=row_num,
                start_column=1,
                end_row=row_num,
                end_column=9)
            sc = ws.cell(row_num, 1,
                         f"  {atype.upper()}")
            sc.font  = Font(bold=True, size=9,
                            color="FFFFFF",
                            name="Arial")
            sc.fill  = PatternFill(
                "solid", fgColor=section_bg)
            sc.alignment = Alignment(
                horizontal="left",
                vertical="center")
            ws.row_dimensions[row_num].height = 18
            row_num += 1

            bg = type_colors.get(atype, "FFFFFF")
            s_op_dr=s_op_cr=0.0
            s_pd_dr=s_pd_cr=0.0
            s_cl_dr=s_cl_cr=0.0

            for r in type_rows:
                vals = [
                    r["code"], r["name"],
                    r["type"],
                    r["op_dr"] if r["op_dr"]>0 else "",
                    r["op_cr"] if r["op_cr"]>0 else "",
                    r["pd_dr"] if r["pd_dr"]>0 else "",
                    r["pd_cr"] if r["pd_cr"]>0 else "",
                    r["cl_dr"] if r["cl_dr"]>0 else "",
                    r["cl_cr"] if r["cl_cr"]>0 else "",
                ]
                for j, val in enumerate(vals, 1):
                    cell = ws.cell(row_num, j,
                                   val if val != "" else "")
                    cell.font   = Font(name="Arial", size=9)
                    cell.fill   = PatternFill(
                        "solid", fgColor=bg)
                    cell.alignment = Alignment(
                        horizontal="left"
                        if j == 2 else "center",
                        vertical="center")
                    cell.border = bdr
                    if isinstance(val, float) and j > 3:
                        cell.number_format = '#,##0.00'

                s_op_dr += r["op_dr"]
                s_op_cr += r["op_cr"]
                s_pd_dr += r["pd_dr"]
                s_pd_cr += r["pd_cr"]
                s_cl_dr += r["cl_dr"]
                s_cl_cr += r["cl_cr"]
                row_num += 1

            # Sub-total
            sub_vals = [
                "", f"Sub-Total {atype}", "",
                s_op_dr, s_op_cr,
                s_pd_dr, s_pd_cr,
                s_cl_dr, s_cl_cr]
            for j, val in enumerate(sub_vals, 1):
                cell = ws.cell(row_num, j, val)
                cell.font  = Font(bold=True,
                                   name="Arial",
                                   size=9,
                                   color="FFFFFF")
                cell.fill  = PatternFill(
                    "solid", fgColor=section_bg)
                cell.alignment = Alignment(
                    horizontal="center",
                    vertical="center")
                cell.border = bdr
                if isinstance(val, float):
                    cell.number_format = '#,##0.00'
            ws.row_dimensions[row_num].height = 18
            row_num += 1

        # Grand total
        t = self._totals
        gt_vals = [
            "", "GRAND TOTAL", "",
            t["op_dr"], t["op_cr"],
            t["pd_dr"], t["pd_cr"],
            t["cl_dr"], t["cl_cr"]]
        for j, val in enumerate(gt_vals, 1):
            cell = ws.cell(row_num, j, val)
            cell.font  = Font(bold=True,
                               name="Arial",
                               size=10,
                               color="FFFFFF")
            cell.fill  = PatternFill(
                "solid", fgColor="1B2A4A")
            cell.alignment = Alignment(
                horizontal="center",
                vertical="center")
            cell.border = bdr
            if isinstance(val, float):
                cell.number_format = '#,##0.00'
        ws.row_dimensions[row_num].height = 22
        row_num += 1

        # Balanced check row
        diff = abs(t["cl_dr"] - t["cl_cr"])
        ws.merge_cells(
            start_row=row_num,
            start_column=1,
            end_row=row_num,
            end_column=9)
        bc = ws.cell(
            row_num, 1,
            "✅  TRIAL BALANCE IS BALANCED"
            if diff < 0.01
            else f"❌  DIFFERENCE: ₹{diff:,.2f}")
        bc.font  = Font(bold=True, size=10,
                        name="Arial",
                        color="FFFFFF")
        bc.fill  = PatternFill(
            "solid",
            fgColor="145A32"
            if diff < 0.01 else "922B21")
        bc.alignment = Alignment(
            horizontal="center")
        ws.row_dimensions[row_num].height = 22

        # Column widths
        for col, w in zip(
                "ABCDEFGHI",
                [8, 28, 12, 13, 13,
                 13, 13, 13, 13]):
            ws.column_dimensions[col].width = w

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel", "*.xlsx")],
            initialfile=(
                f"Trial_Balance_"
                f"{date.today()}.xlsx"))
        if not path:
            return
        try:
            wb.save(path)
            messagebox.showinfo(
                "✅ Exported",
                f"Trial Balance Excel:\n{path}")
        except Exception as e:
            messagebox.showerror("Error", str(e))


def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("800x700")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()-800)//2
    y = (win.winfo_screenheight()-700)//2
    win.geometry(f"800x700+{x}+{y}")
    win.bind("<Escape>", lambda e: win.destroy())

    tk.Label(win, text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["hdr"], fg="white"
             ).pack(fill="x", ipady=8)

    txt = tk.Text(win,
                  font=("Courier New", 8),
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
