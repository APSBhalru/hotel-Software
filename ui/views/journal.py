
"""
Journal Entries Module
- Auto entries from KOT/Room Rent  
- Manual journal entries
- View/Search/Print/Export
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import tempfile, os

from database import get_conn
from ui.styles import CLR

# BASE_DIR removed — not needed in modular layout


def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    JournalFrame(parent, current_user,
                 get_conn)


def get_hotel(get_conn):
    info = {"hotel_name": "My Hotel",
            "address": "", "gstin": ""}
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute(
            "SELECT key,value "
            "FROM hotel_info")
        for r in cur.fetchall():
            info[r[0]] = r[1]
        cur.close(); conn.close()
    except:
        pass
    return info


# ══════════════════════════════════════════════
#  Ensure tables exist
# ══════════════════════════════════════════════
def ensure_tables(get_conn):
    conn = get_conn()
    if not conn:
        return
    try:
        cur = conn.cursor()
        cur.execute("""
            CREATE TABLE IF NOT EXISTS coa (
                id        INTEGER PRIMARY KEY
                              AUTOINCREMENT,
                code      TEXT UNIQUE NOT NULL,
                name      TEXT NOT NULL,
                type      TEXT NOT NULL,
                parent_id INTEGER,
                is_active INTEGER DEFAULT 1
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            journal_entries (
                id         INTEGER PRIMARY KEY
                               AUTOINCREMENT,
                entry_date TEXT NOT NULL,
                ref_type   TEXT,
                ref_id     INTEGER,
                narration  TEXT,
                created_by INTEGER,
                created_at TEXT DEFAULT
                    (datetime('now',
                              'localtime'))
            )
        """)
        cur.execute("""
            CREATE TABLE IF NOT EXISTS
            journal_lines (
                id         INTEGER PRIMARY KEY
                               AUTOINCREMENT,
                entry_id   INTEGER NOT NULL
                    REFERENCES
                    journal_entries(id),
                account_id INTEGER NOT NULL
                    REFERENCES coa(id),
                debit      REAL DEFAULT 0,
                credit     REAL DEFAULT 0,
                narration  TEXT
            )
        """)
        conn.commit()

        # Seed COA
        cur.execute(
            "SELECT COUNT(*) FROM coa")
        if cur.fetchone()[0] == 0:
            accounts = [
                ("1000","Cash Account",
                 "Asset"),
                ("1001","Bank Account",
                 "Asset"),
                ("1100","Debtors Control",
                 "Asset"),
                ("1200","Room Debtors",
                 "Asset"),
                ("1300","Advance from Guests",
                 "Liability"),
                ("2000","Food & Bev Income",
                 "Income"),
                ("2100","Room Rent Income",
                 "Income"),
                ("2200","Laundry Income",
                 "Income"),
                ("2300","Other Income",
                 "Income"),
                ("3000","Creditors",
                 "Liability"),
                ("3100","GST Payable",
                 "Liability"),
                ("4000","Salaries Expense",
                 "Expense"),
                ("4100","Utilities Expense",
                 "Expense"),
                ("4200","Food & Bev Cost",
                 "Expense"),
                ("4300","Maintenance Expense",
                 "Expense"),
                ("4400","Other Expense",
                 "Expense"),
                ("5000","Capital Account",
                 "Equity"),
            ]
            cur.executemany(
                "INSERT INTO coa"
                " (code,name,type)"
                " VALUES (?,?,?)",
                accounts)
            conn.commit()

        cur.close(); conn.close()
    except Exception as e:
        print(f"Journal tables error: {e}")


# ══════════════════════════════════════════════
#  Main Frame
# ══════════════════════════════════════════════
class JournalFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self.hotel    = get_hotel(get_conn)
        ensure_tables(get_conn)
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent,
                       bg=CLR["hdr"],
                       height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr,
                 text="📒  Journal Entries",
                 font=("Arial", 13, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(side="left",
                        padx=16, pady=10)

        style = ttk.Style()
        style.configure(
            "JN.TNotebook",
            background=CLR["bg"],
            borderwidth=0)
        style.configure(
            "JN.TNotebook.Tab",
            padding=[14, 7],
            font=("Arial", 9, "bold"))
        style.map(
            "JN.TNotebook.Tab",
            background=[("selected",
                         CLR["white"])],
            foreground=[("selected",
                         CLR["accent"])])

        self.nb = ttk.Notebook(
            self.parent,
            style="JN.TNotebook")
        self.nb.pack(fill="both",
                     expand=True)

        self._tab_view()
        self._tab_new()
        self._tab_coa()
        root = self.parent.winfo_toplevel()
        root.bind("<<HMSJournalUpdated>>", self._on_external_journal_update, add="+")
        self.parent.bind("<Visibility>", self._on_external_journal_update, add="+")

    def _on_external_journal_update(self, _event=None):
        if hasattr(self, "je_tree"):
            self._load_journal()

    # ══════════════════════════════════════════
    #  TAB 1 — View Journal
    # ══════════════════════════════════════════

    def _tab_view(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="📋  View Journal")

        # Filter bar
        ff = tk.Frame(outer,
                      bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x",
                padx=10, pady=(8, 4))

        def flbl(t):
            tk.Label(ff, text=t,
                     font=("Arial", 9,
                           "bold"),
                     bg=CLR["white"],
                     fg=CLR["dark"]
                     ).pack(side="left",
                            padx=(10, 3),
                            pady=7)

        def fentry(var, w=12):
            e = tk.Entry(ff,
                         textvariable=var,
                         font=("Arial", 10),
                         width=w,
                         bg=CLR["input"],
                         relief="solid",
                         bd=1)
            e.pack(side="left",
                   padx=3, ipady=3)
            return e

        flbl("From:")
        self.v_from = tk.StringVar(
            value=str(
                date.today()
                .replace(day=1)))
        fentry(self.v_from)

        flbl("To:")
        self.v_to = tk.StringVar(
            value=str(date.today()))
        fentry(self.v_to)

        flbl("Search:")
        self.v_search = tk.StringVar()
        fentry(self.v_search, w=18)

        tk.Button(ff,
                  text="🔍  Load",
                  font=("Arial", 9,
                        "bold"),
                  bg=CLR["accent"],
                  fg="white",
                  relief="flat",
                  cursor="hand2",
                  padx=14, pady=5,
                  command=self._load_journal
                  ).pack(side="left",
                         padx=8)

        # Summary
        sb = tk.Frame(outer,
                      bg="#EBF3FB",
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        sb.pack(fill="x",
                padx=10, pady=(0, 4))

        self.lbl_entries = tk.Label(
            sb, text="Entries: 0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["accent"],
            padx=14, pady=5)
        self.lbl_entries.pack(side="left")

        self.lbl_tot_dr = tk.Label(
            sb, text="Total Dr: ₹0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["success"],
            padx=14, pady=5)
        self.lbl_tot_dr.pack(side="left")

        self.lbl_tot_cr = tk.Label(
            sb, text="Total Cr: ₹0",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["danger"],
            padx=14, pady=5)
        self.lbl_tot_cr.pack(side="left")

        self.lbl_diff = tk.Label(
            sb, text="Diff: ₹0 ✅",
            font=("Arial", 9, "bold"),
            bg="#EBF3FB",
            fg=CLR["success"],
            padx=14, pady=5)
        self.lbl_diff.pack(side="left")

        # Split pane
        paned = tk.PanedWindow(
            outer,
            orient="vertical",
            bg=CLR["bg"],
            sashwidth=5)
        paned.pack(fill="both",
                   expand=True,
                   padx=8, pady=(0, 4))

        # Top: entries list
        top_f = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=
            CLR["border"],
            highlightthickness=1)
        paned.add(top_f, minsize=180)

        tk.Label(top_f,
                 text="  Journal Entries",
                 font=("Arial", 9,
                       "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x", ipady=4)

        e_cols  = ("id", "date", "ref",
                   "narration",
                   "dr", "cr")
        e_hdrs  = ("Entry#", "Date",
                   "Ref Type",
                   "Narration",
                   "Debit ₹", "Credit ₹")
        e_widths= (65, 95, 90,
                   300, 95, 95)

        s = ttk.Style()
        s.configure("JE.Treeview",
                    background=CLR["white"],
                    fieldbackground=
                    CLR["white"],
                    rowheight=24,
                    font=("Arial", 9))
        s.configure("JE.Treeview.Heading",
                    background="#2E4057",
                    foreground="white",
                    font=("Arial", 9,
                          "bold"))
        s.map("JE.Treeview",
              background=[("selected",
                           "#D6EAF8")],
              foreground=[("selected",
                           CLR["dark"])])

        self.je_tree = ttk.Treeview(
            top_f, columns=e_cols,
            show="headings",
            style="JE.Treeview",
            height=7)
        for c, h, w in zip(
                e_cols, e_hdrs, e_widths):
            self.je_tree.heading(c, text=h)
            self.je_tree.column(
                c, width=w,
                anchor="w"
                if c == "narration"
                else "center")

        vsb = ttk.Scrollbar(
            top_f, orient="vertical",
            command=self.je_tree.yview)
        hsb = ttk.Scrollbar(
            top_f, orient="horizontal",
            command=self.je_tree.xview)
        self.je_tree.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        self.je_tree.pack(
            side="left", fill="both",
            expand=True)
        vsb.pack(side="right", fill="y")
        hsb.pack(side="bottom", fill="x")

        self.je_tree.bind(
            "<<TreeviewSelect>>",
            self._on_entry_select)

        # Bottom: entry lines
        bot_f = tk.Frame(
            paned, bg=CLR["white"],
            highlightbackground=
            CLR["border"],
            highlightthickness=1)
        paned.add(bot_f, minsize=140)

        tk.Label(bot_f,
                 text="  Entry Lines "
                      "(Dr / Cr)",
                 font=("Arial", 9, "bold"),
                 bg="#2E4257",
                 fg="white"
                 ).pack(fill="x", ipady=4)

        l_cols  = ("account", "code",
                   "type", "debit",
                   "credit", "narration")
        l_hdrs  = ("Account Name",
                   "Code", "Type",
                   "Debit ₹", "Credit ₹",
                   "Narration")
        l_widths= (200, 65, 80,
                   95, 95, 250)

        s2 = ttk.Style()
        s2.configure("JL.Treeview",
                     background=CLR["white"],
                     fieldbackground=
                     CLR["white"],
                     rowheight=24,
                     font=("Arial", 9))
        s2.configure("JL.Treeview.Heading",
                     background="#2E4057",
                     foreground="white",
                     font=("Arial", 9,
                           "bold"))

        self.jl_tree = ttk.Treeview(
            bot_f, columns=l_cols,
            show="headings",
            style="JL.Treeview",
            height=5)
        for c, h, w in zip(
                l_cols, l_hdrs, l_widths):
            self.jl_tree.heading(c, text=h)
            self.jl_tree.column(
                c, width=w,
                anchor="w"
                if c in ("account",
                         "narration")
                else "center")

        self.jl_tree.tag_configure(
            "dr", background="#EAFAF1")
        self.jl_tree.tag_configure(
            "cr", background="#FDEDEC")

        vsb2 = ttk.Scrollbar(
            bot_f, orient="vertical",
            command=self.jl_tree.yview)
        self.jl_tree.configure(
            yscrollcommand=vsb2.set)
        self.jl_tree.pack(
            side="left", fill="both",
            expand=True)
        vsb2.pack(side="right", fill="y")

        # Bottom buttons
        btn_bar = tk.Frame(
            outer, bg="#E8EDF5",
            height=46)
        btn_bar.pack(side="bottom",
                     fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(
            btn_bar,
            text="📊  Export Excel",
            font=("Arial", 9, "bold"),
            bg=CLR["success"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._export_excel
        ).pack(side="right",
               padx=6, pady=6)

        tk.Button(
            btn_bar,
            text="�️  Delete",
            font=("Arial", 9, "bold"),
            bg=CLR["danger"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._delete_entry
        ).pack(side="right", pady=6)

        tk.Button(
            btn_bar,
            text="�🖨️  Print",
            font=("Arial", 9, "bold"),
            bg=CLR["accent"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._print_journal
        ).pack(side="right", pady=6)

        tk.Button(
            btn_bar,
            text="🔍  Load",
            font=("Arial", 9, "bold"),
            bg=CLR["hdr"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._load_journal
        ).pack(side="right",
               padx=6, pady=6)

        tk.Label(
            btn_bar,
            text="Entry select karein"
                 " — lines neeche dikhti hain",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5",
            fg=CLR["muted"]
        ).pack(side="left", padx=10)

        self._load_journal()

    def _load_journal(self):
        for r in self.je_tree.get_children():
            self.je_tree.delete(r)

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            sql = """
                SELECT
                    je.id,
                    je.entry_date,
                    COALESCE(je.ref_type,''),
                    COALESCE(je.narration,''),
                    SUM(jl.debit),
                    SUM(jl.credit)
                FROM journal_entries je
                LEFT JOIN journal_lines jl
                     ON jl.entry_id=je.id
                LEFT JOIN coa c
                     ON c.id=jl.account_id
                WHERE je.entry_date
                      BETWEEN ? AND ?
            """
            params = [
                self.v_from.get(),
                self.v_to.get()]

            s = self.v_search.get().strip()
            if s:
                term = f"%{s.lower()}%"
                sql += (
                    " AND ("
                    "LOWER(je.narration) LIKE ? OR "
                    "LOWER(je.ref_type) LIKE ? OR "
                    "LOWER(c.name) LIKE ? OR "
                    "LOWER(c.code) LIKE ?)"
                )
                params.extend([term, term, term, term])

            sql += (" GROUP BY je.id"
                    " ORDER BY je.id DESC")
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            tot_dr = tot_cr = 0.0
            for i, row in enumerate(rows):
                dr = float(row[4] or 0)
                cr = float(row[5] or 0)
                tag = ("alt"
                       if i % 2 == 0
                       else "")
                self.je_tree.insert(
                    "", "end",
                    values=(
                        row[0], row[1],
                        row[2],
                        row[3][:60],
                        f"{dr:,.2f}",
                        f"{cr:,.2f}"),
                    tags=(tag,))
                tot_dr += dr
                tot_cr += cr

            self.je_tree.tag_configure(
                "alt",
                background=CLR["blue"])

            diff = abs(tot_dr - tot_cr)
            self.lbl_entries.config(
                text=f"Entries: "
                     f"{len(rows)}")
            self.lbl_tot_dr.config(
                text=f"Total Dr: "
                     f"₹{tot_dr:,.2f}")
            self.lbl_tot_cr.config(
                text=f"Total Cr: "
                     f"₹{tot_cr:,.2f}")
            if diff < 0.01:
                self.lbl_diff.config(
                    text="Diff: ₹0 ✅",
                    fg=CLR["success"])
            else:
                self.lbl_diff.config(
                    text=f"Diff: "
                         f"₹{diff:,.2f} ❌",
                    fg=CLR["danger"])

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _delete_entry(self):
        sel = self.je_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select Entry",
                "Pehle journal entry select karein")
            return
        entry_id = self.je_tree.item(
            sel[0], "values")[0]
        if not entry_id:
            return
        if not messagebox.askyesno(
                "Delete Entry",
                f"Journal Entry #{entry_id} ko delete karein?\n"
                "Iske saare lines bhi delete honge."):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "DELETE FROM journal_lines WHERE entry_id=?",
                (entry_id,))
            cur.execute(
                "DELETE FROM journal_entries WHERE id=?",
                (entry_id,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo(
                "Deleted",
                f"Journal Entry #{entry_id} deleted.")
            self._load_journal()
            self._on_entry_select()
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _on_entry_select(self, event=None):
        for r in self.jl_tree.get_children():
            self.jl_tree.delete(r)

        sel = self.je_tree.selection()
        if not sel:
            return
        entry_id = self.je_tree.item(
            sel[0], "values")[0]
        if not entry_id:
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT
                    c.name,
                    c.code,
                    c.type,
                    jl.debit,
                    jl.credit,
                    COALESCE(jl.narration,'')
                FROM journal_lines jl
                JOIN coa c
                     ON c.id=jl.account_id
                WHERE jl.entry_id=?
                ORDER BY jl.id
            """, (entry_id,))
            rows = cur.fetchall()
            cur.close(); conn.close()

            for row in rows:
                dr = float(row[3] or 0)
                cr = float(row[4] or 0)
                tag = "dr" if dr > 0 else "cr"
                self.jl_tree.insert(
                    "", "end",
                    values=(
                        row[0], row[1],
                        row[2],
                        f"{dr:,.2f}"
                        if dr > 0 else "",
                        f"{cr:,.2f}"
                        if cr > 0 else "",
                        row[5]),
                    tags=(tag,))

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _print_journal(self):
        rows = [self.je_tree.item(
            i, "values")
            for i in
            self.je_tree.get_children()]
        if not rows:
            messagebox.showwarning(
                "Empty",
                "Pehle journal load karein")
            return

        h = self.hotel
        W = 90
        lines = []
        lines.append("=" * W)
        lines.append(
            h.get("hotel_name", "Hotel")
            .center(W))
        lines.append(
            "JOURNAL ENTRIES".center(W))
        lines.append(
            f"Period: {self.v_from.get()}"
            f" to {self.v_to.get()}"
            .center(W))
        lines.append("=" * W)
        lines.append(
            f"{'Entry#':>7} "
            f"{'Date':<12}"
            f"{'Ref':<12}"
            f"{'Narration':<40}"
            f"{'Debit':>10}"
            f"{'Credit':>10}")
        lines.append("-" * W)

        tot_dr = tot_cr = 0.0
        for row in rows:
            try:
                dr = float(
                    str(row[4]).replace(
                        ",", "") or 0)
                cr = float(
                    str(row[5]).replace(
                        ",", "") or 0)
                tot_dr += dr
                tot_cr += cr
                lines.append(
                    f"{str(row[0]):>7} "
                    f"{str(row[1]):<12}"
                    f"{str(row[2]):<12}"
                    f"{str(row[3])[:40]:<40}"
                    f"{dr:>10.2f}"
                    f"{cr:>10.2f}")
            except:
                pass

        lines.append("=" * W)
        lines.append(
            f"{'TOTAL':<71}"
            f"{tot_dr:>10.2f}"
            f"{tot_cr:>10.2f}")

        _print_text(
            "\n".join(lines),
            "Journal Entries",
            self.parent)

    def _export_excel(self):
        try:
            from openpyxl import Workbook
            from openpyxl.styles import (
                Font, PatternFill,
                Alignment, Border, Side)
        except ImportError:
            messagebox.showerror(
                "Missing",
                "openpyxl install karein:\n"
                "pip install openpyxl")
            return

        rows = [self.je_tree.item(
            i, "values")
            for i in
            self.je_tree.get_children()]
        if not rows:
            messagebox.showwarning(
                "Empty",
                "Pehle load karein")
            return

        wb = Workbook()
        ws = wb.active
        ws.title = "Journal Entries"
        ws.sheet_view.showGridLines = False

        # Title
        ws.merge_cells("A1:F1")
        c = ws["A1"]
        c.value = (
            f"JOURNAL ENTRIES  "
            f"{self.v_from.get()}"
            f" to {self.v_to.get()}")
        c.font  = Font(bold=True, size=12,
                       color="FFFFFF",
                       name="Arial")
        c.fill  = PatternFill(
            "solid", fgColor="1B2A4A")
        c.alignment = Alignment(
            horizontal="center")
        ws.row_dimensions[1].height = 26

        # Headers
        hdrs = ["Entry#", "Date",
                "Ref Type",
                "Narration",
                "Debit ₹", "Credit ₹"]
        thin = Side(style="thin",
                    color="CCCCCC")
        bdr  = Border(left=thin,
                      right=thin,
                      top=thin,
                      bottom=thin)
        for j, h in enumerate(hdrs, 1):
            c = ws.cell(2, j, h)
            c.font      = Font(
                bold=True, size=9,
                color="FFFFFF",
                name="Arial")
            c.fill      = PatternFill(
                "solid", fgColor="2E4057")
            c.alignment = Alignment(
                horizontal="center",
                vertical="center")
            c.border    = bdr
        ws.row_dimensions[2].height = 20

        # Data
        for i, row in enumerate(rows, 3):
            bg = "EBF5FB" \
                if i % 2 == 0 else None
            for j, val in enumerate(
                    row, 1):
                c = ws.cell(i, j,
                            val
                            if val else "")
                c.font   = Font(
                    name="Arial", size=9)
                c.alignment = Alignment(
                    horizontal="left"
                    if j == 4
                    else "center",
                    vertical="center")
                c.border = bdr
                if bg:
                    c.fill = PatternFill(
                        "solid", fgColor=bg)

        # Widths
        for col, w in zip(
                "ABCDEF",
                [9, 12, 12, 45, 12, 12]):
            ws.column_dimensions[col]\
                .width = w

        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[
                ("Excel", "*.xlsx")],
            initialfile=(
                f"Journal_"
                f"{date.today()}.xlsx"))
        if not path:
            return
        try:
            wb.save(path)
            messagebox.showinfo(
                "✅ Exported",
                f"File saved:\n{path}")
        except Exception as e:
            messagebox.showerror(
                "Error", str(e))

    # ══════════════════════════════════════════
    #  TAB 2 — New Journal Entry
    # ══════════════════════════════════════════
    def _tab_new(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="✏️  New Entry")

        # Header info
        hf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        hf.pack(fill="x",
                padx=10, pady=(8, 4))

        def flbl(t):
            tk.Label(hf, text=t,
                     font=("Arial", 9,
                           "bold"),
                     bg=CLR["white"],
                     fg=CLR["dark"]
                     ).pack(side="left",
                            padx=(10, 3),
                            pady=8)

        flbl("Date:")
        self.new_date = tk.StringVar(
            value=str(date.today()))
        tk.Entry(hf,
                 textvariable=self.new_date,
                 font=("Arial", 10),
                 width=12,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=4, ipady=3)

        flbl("Ref Type:")
        self.new_ref = tk.StringVar(
            value="Manual")
        ttk.Combobox(
            hf,
            textvariable=self.new_ref,
            values=["Manual",
                    "Room Rent",
                    "F&B", "Salary",
                    "Purchase",
                    "Expense",
                    "Other"],
            state="readonly",
            font=("Arial", 9), width=10
        ).pack(side="left", padx=4)

        flbl("Narration:")
        self.new_narr = tk.StringVar()
        tk.Entry(hf,
                 textvariable=self.new_narr,
                 font=("Arial", 10),
                 width=30,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=4, ipady=3,
                        fill="x",
                        expand=True)

        # Lines frame
        lf_outer = tk.LabelFrame(
            outer,
            text="  Entry Lines"
                 " (Add Dr/Cr lines)",
            font=("Arial", 9, "bold"),
            bg=CLR["white"],
            fg=CLR["accent"])
        lf_outer.pack(fill="x",
                      padx=10,
                      pady=(0, 4))

        # Add line form
        add_f = tk.Frame(lf_outer,
                         bg=CLR["white"])
        add_f.pack(fill="x",
                   padx=8, pady=6)

        tk.Label(add_f, text="Account:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",
                        padx=(0, 4))

        self.line_acc_var = tk.StringVar()
        self.line_acc_cb  = ttk.Combobox(
            add_f,
            textvariable=self.line_acc_var,
            state="readonly",
            font=("Arial", 9), width=22)
        self.line_acc_cb.pack(side="left",
                               padx=4)
        self._load_coa_combo()

        tk.Label(add_f, text="Dr:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["success"]
                 ).pack(side="left",
                        padx=(8, 2))
        self.line_dr = tk.StringVar(
            value="0")
        tk.Entry(add_f,
                 textvariable=self.line_dr,
                 font=("Arial", 10),
                 width=10,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=2, ipady=3)

        tk.Label(add_f, text="Cr:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["danger"]
                 ).pack(side="left",
                        padx=(8, 2))
        self.line_cr = tk.StringVar(
            value="0")
        tk.Entry(add_f,
                 textvariable=self.line_cr,
                 font=("Arial", 10),
                 width=10,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=2, ipady=3)

        tk.Button(add_f, text="+ Add Line",
                  font=("Arial", 9, "bold"),
                  bg=CLR["success"],
                  fg="white",
                  relief="flat",
                  cursor="hand2",
                  padx=10, pady=4,
                  command=self._add_line
                  ).pack(side="left",
                         padx=8)

        # Lines treeview
        s3 = ttk.Style()
        s3.configure("NL.Treeview",
                     background=CLR["white"],
                     fieldbackground=
                     CLR["white"],
                     rowheight=24,
                     font=("Arial", 9))
        s3.configure("NL.Treeview.Heading",
                     background="#2E4057",
                     foreground="white",
                     font=("Arial", 9,
                           "bold"))

        self.new_lines_tree = ttk.Treeview(
            lf_outer,
            columns=("account", "dr", "cr"),
            show="headings",
            style="NL.Treeview",
            height=5)
        for c, h, w in zip(
                ("account", "dr", "cr"),
                ("Account", "Debit ₹",
                 "Credit ₹"),
                (280, 120, 120)):
            self.new_lines_tree.heading(
                c, text=h)
            self.new_lines_tree.column(
                c, width=w,
                anchor="w"
                if c == "account"
                else "center")

        self.new_lines_tree.tag_configure(
            "dr", background="#EAFAF1")
        self.new_lines_tree.tag_configure(
            "cr", background="#FDEDEC")

        vsb = ttk.Scrollbar(
            lf_outer,
            orient="vertical",
            command=self.new_lines_tree.yview)
        self.new_lines_tree.configure(
            yscrollcommand=vsb.set)
        self.new_lines_tree.pack(
            side="left", fill="x",
            expand=True,
            padx=(8, 0), pady=(0, 8))
        vsb.pack(side="right",
                 fill="y", pady=8)

        self.new_lines_tree.bind(
            "<Double-1>",
            self._remove_line)

        # Totals
        tot_f = tk.Frame(outer,
                         bg=CLR["white"],
                         highlightbackground=
                         CLR["border"],
                         highlightthickness=1)
        tot_f.pack(fill="x",
                   padx=10, pady=(0, 6))

        self.lbl_new_dr = tk.Label(
            tot_f,
            text="Total Dr: ₹0.00",
            font=("Arial", 10, "bold"),
            bg=CLR["white"],
            fg=CLR["success"],
            padx=16, pady=6)
        self.lbl_new_dr.pack(side="left")

        self.lbl_new_cr = tk.Label(
            tot_f,
            text="Total Cr: ₹0.00",
            font=("Arial", 10, "bold"),
            bg=CLR["white"],
            fg=CLR["danger"],
            padx=16, pady=6)
        self.lbl_new_cr.pack(side="left")

        self.lbl_new_diff = tk.Label(
            tot_f,
            text="Diff: ₹0 ✅",
            font=("Arial", 10, "bold"),
            bg=CLR["white"],
            fg=CLR["success"],
            padx=16, pady=6)
        self.lbl_new_diff.pack(side="left")

        tk.Label(
            tot_f,
            text="Double-click line"
                 " to remove",
            font=("Arial", 8, "italic"),
            bg=CLR["white"],
            fg=CLR["muted"],
            padx=16
        ).pack(side="right")

        # Bottom buttons
        btn_bar = tk.Frame(
            outer, bg="#E8EDF5",
            height=46)
        btn_bar.pack(side="bottom",
                     fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(
            btn_bar,
            text="✅  Post Entry",
            font=("Arial", 10, "bold"),
            bg=CLR["success"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=18, pady=6,
            command=self._post_entry
        ).pack(side="right",
               padx=8, pady=6)

        tk.Button(
            btn_bar,
            text="🔄  Clear",
            font=("Arial", 9),
            bg=CLR["warning"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=14, pady=6,
            command=self._clear_new
        ).pack(side="right", pady=6)

        tk.Label(
            btn_bar,
            text="Dr = Cr hona chahiye"
                 " post karne se pehle",
            font=("Arial", 8, "italic"),
            bg="#E8EDF5",
            fg=CLR["muted"]
        ).pack(side="left", padx=10)

        # Internal lines list
        self._new_lines = []

    def _load_coa_combo(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, code, name,"
                " type "
                "FROM coa "
                "WHERE is_active=1 AND COALESCE(is_group,0)=0 "
                "ORDER BY code")
            rows = cur.fetchall()
            cur.close(); conn.close()
            self._coa_map = {
                f"{r[1]} - {r[2]}":
                (r[0], r[1], r[2], r[3])
                for r in rows}
            self.line_acc_cb["values"] = \
                list(self._coa_map.keys())
            if rows:
                self.line_acc_cb.current(0)
        except:
            self._coa_map = {}

    def _add_line(self):
        acc = self.line_acc_var.get()
        if not acc or acc not in \
                self._coa_map:
            messagebox.showwarning(
                "Account",
                "Account select karein")
            return
        try:
            dr = float(
                self.line_dr.get() or 0)
            cr = float(
                self.line_cr.get() or 0)
        except:
            messagebox.showwarning(
                "Amount",
                "Valid amount likhein")
            return
        if dr == 0 and cr == 0:
            messagebox.showwarning(
                "Amount",
                "Dr ya Cr mein"
                " amount likhein")
            return

        acc_info = self._coa_map[acc]
        self._new_lines.append({
            "acc_id":  acc_info[0],
            "code":    acc_info[1],
            "name":    acc_info[2],
            "type":    acc_info[3],
            "debit":   dr,
            "credit":  cr,
        })
        self._refresh_new_lines()

        # Reset to 0
        self.line_dr.set("0")
        self.line_cr.set("0")

    def _remove_line(self, event=None):
        sel = self.new_lines_tree.selection()
        if not sel:
            return
        idx = self.new_lines_tree.index(
            sel[0])
        if 0 <= idx < len(self._new_lines):
            self._new_lines.pop(idx)
            self._refresh_new_lines()

    def _refresh_new_lines(self):
        for r in self.new_lines_tree\
                .get_children():
            self.new_lines_tree.delete(r)
        tot_dr = tot_cr = 0.0
        for line in self._new_lines:
            tag = "dr" \
                if line["debit"] > 0 \
                else "cr"
            self.new_lines_tree.insert(
                "", "end",
                values=(
                    f"{line['code']}"
                    f" - {line['name']}",
                    f"{line['debit']:,.2f}"
                    if line["debit"] > 0
                    else "",
                    f"{line['credit']:,.2f}"
                    if line["credit"] > 0
                    else ""),
                tags=(tag,))
            tot_dr += line["debit"]
            tot_cr += line["credit"]

        self.lbl_new_dr.config(
            text=f"Total Dr: "
                 f"₹{tot_dr:,.2f}")
        self.lbl_new_cr.config(
            text=f"Total Cr: "
                 f"₹{tot_cr:,.2f}")
        diff = abs(tot_dr - tot_cr)
        if diff < 0.01:
            self.lbl_new_diff.config(
                text="Diff: ₹0 ✅",
                fg=CLR["success"])
        else:
            self.lbl_new_diff.config(
                text=f"Diff: "
                     f"₹{diff:,.2f} ❌",
                fg=CLR["danger"])

    def _post_entry(self):
        if not self._new_lines:
            messagebox.showwarning(
                "Empty",
                "Pehle Dr/Cr lines add"
                " karein")
            return

        tot_dr = sum(
            l["debit"]
            for l in self._new_lines)
        tot_cr = sum(
            l["credit"]
            for l in self._new_lines)
        if abs(tot_dr - tot_cr) > 0.01:
            messagebox.showerror(
                "Unbalanced Entry",
                f"Journal entry balanced"
                f" nahi hai!\n\n"
                f"Total Dr: ₹{tot_dr:.2f}\n"
                f"Total Cr: ₹{tot_cr:.2f}\n"
                f"Diff    : "
                f"₹{abs(tot_dr-tot_cr):.2f}"
                f"\n\nDr = Cr hona chahiye!")
            return

        narr = self.new_narr.get().strip()
        if not narr:
            messagebox.showwarning(
                "Narration",
                "Narration likhein")
            return

        if not messagebox.askyesno(
                "Post Entry",
                f"Date: "
                f"{self.new_date.get()}\n"
                f"Narration: {narr}\n"
                f"Dr = Cr = ₹{tot_dr:.2f}\n\n"
                f"Post karein?"):
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO journal_entries
                    (entry_date, ref_type,
                     narration, created_by)
                VALUES (?,?,?,?)
            """, (self.new_date.get(),
                  self.new_ref.get(),
                  narr,
                  self.user["id"]))
            entry_id = cur.lastrowid

            for line in self._new_lines:
                cur.execute("""
                    INSERT INTO journal_lines
                        (entry_id,
                         account_id,
                         debit, credit,
                         narration)
                    VALUES (?,?,?,?,?)
                """, (entry_id,
                      line["acc_id"],
                      line["debit"],
                      line["credit"],
                      narr))

            conn.commit()
            cur.close(); conn.close()

            messagebox.showinfo(
                "✅ Posted!",
                f"Journal Entry #"
                f"{entry_id} posted!\n\n"
                f"Date: "
                f"{self.new_date.get()}\n"
                f"Dr = Cr = "
                f"₹{tot_dr:.2f}")
            self._clear_new()
            self._load_journal()

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _clear_new(self):
        self._new_lines = []
        self._refresh_new_lines()
        self.new_narr.set("")
        self.new_date.set(
            str(date.today()))
        self.line_dr.set("0")
        self.line_cr.set("0")

    # ══════════════════════════════════════════
    #  TAB 3 — Chart of Accounts
    # ══════════════════════════════════════════
    def _tab_coa(self):
        outer = tk.Frame(self.nb,
                         bg=CLR["bg"])
        self.nb.add(outer,
                    text="📑  Accounts (COA)")

        tk.Label(outer,
                 text="  Chart of Accounts",
                 font=("Arial", 11, "bold"),
                 bg=CLR["hdr"],
                 fg="white"
                 ).pack(fill="x",
                        padx=10,
                        ipady=6,
                        pady=(8, 0))

        tf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=
                      CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=10, pady=8)

        cols  = ("code", "name", "type",
                 "active")
        hdrs  = ("Code", "Account Name",
                 "Type", "Active")
        widths= (70, 260, 100, 60)

        s4 = ttk.Style()
        s4.configure("CA.Treeview",
                     background=CLR["white"],
                     fieldbackground=
                     CLR["white"],
                     rowheight=24,
                     font=("Arial", 9))
        s4.configure("CA.Treeview.Heading",
                     background="#2E4057",
                     foreground="white",
                     font=("Arial", 9,
                           "bold"))

        self.coa_tree = ttk.Treeview(
            tf, columns=cols,
            show="headings",
            style="CA.Treeview")
        for c, h, w in zip(cols, hdrs,
                            widths):
            self.coa_tree.heading(c, text=h)
            self.coa_tree.column(
                c, width=w,
                anchor="w"
                if c == "name"
                else "center")

        self.coa_tree.tag_configure(
            "Asset",
            background="#EBF5FB")
        self.coa_tree.tag_configure(
            "Income",
            background="#EAFAF1")
        self.coa_tree.tag_configure(
            "Liability",
            background="#FDEDEC")
        self.coa_tree.tag_configure(
            "Expense",
            background="#FEF9E7")
        self.coa_tree.tag_configure(
            "Equity",
            background="#F5EEF8")

        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=self.coa_tree.yview)
        self.coa_tree.configure(
            yscrollcommand=vsb.set)
        self.coa_tree.pack(
            side="left", fill="both",
            expand=True)
        vsb.pack(side="right", fill="y")

        # Add new account
        add_f = tk.Frame(outer,
                         bg=CLR["white"],
                         highlightbackground=
                         CLR["border"],
                         highlightthickness=1)
        add_f.pack(fill="x",
                   padx=10, pady=(0, 4))

        tk.Label(add_f,
                 text="Add Account:",
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",
                        padx=8, pady=7)

        self.new_code = tk.StringVar()
        tk.Entry(add_f,
                 textvariable=self.new_code,
                 font=("Arial", 10),
                 width=8,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=3, ipady=3)

        self.new_acc_name = tk.StringVar()
        tk.Entry(add_f,
                 textvariable=
                 self.new_acc_name,
                 font=("Arial", 10),
                 width=22,
                 bg=CLR["input"],
                 relief="solid", bd=1
                 ).pack(side="left",
                        padx=3, ipady=3)

        self.new_acc_type = tk.StringVar(
            value="Asset")
        ttk.Combobox(
            add_f,
            textvariable=self.new_acc_type,
            values=["Asset", "Liability",
                    "Income", "Expense",
                    "Equity"],
            state="readonly",
            font=("Arial", 9), width=10
        ).pack(side="left", padx=3)

        tk.Button(
            add_f, text="+ Add",
            font=("Arial", 9, "bold"),
            bg=CLR["success"],
            fg="white",
            relief="flat",
            cursor="hand2",
            padx=10, pady=5,
            command=self._add_account
        ).pack(side="left", padx=8)

        # Legend
        leg = tk.Frame(outer, bg=CLR["bg"])
        leg.pack(fill="x", padx=10,
                 pady=(0, 4))
        for t, c in [
                ("Asset",    "#EBF5FB"),
                ("Income",   "#EAFAF1"),
                ("Liability","#FDEDEC"),
                ("Expense",  "#FEF9E7"),
                ("Equity",   "#F5EEF8")]:
            tk.Label(leg, text=f" {t} ",
                     font=("Arial", 8),
                     bg=c,
                     fg=CLR["dark"],
                     relief="solid", bd=1
                     ).pack(side="left",
                            padx=3)

        self._load_coa()

    def _load_coa(self):
        for r in self.coa_tree.get_children():
            self.coa_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT code, name, type,"
                " is_active "
                "FROM coa "
                "ORDER BY code")
            rows = cur.fetchall()
            cur.close(); conn.close()
            for row in rows:
                self.coa_tree.insert(
                    "", "end",
                    values=(
                        row[0], row[1],
                        row[2],
                        "✅" if row[3]
                        else "❌"),
                    tags=(row[2],))
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _add_account(self):
        code = self.new_code.get().strip()
        name = self.new_acc_name.get()\
            .strip()
        atype = self.new_acc_type.get()
        if not code or not name:
            messagebox.showwarning(
                "Input",
                "Code aur Name likhein")
            return
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO coa"
                " (code, name, type)"
                " VALUES (?,?,?)",
                (code, name, atype))
            conn.commit()
            cur.close(); conn.close()
            self.new_code.set("")
            self.new_acc_name.set("")
            self._load_coa()
            self._load_coa_combo()
            messagebox.showinfo(
                "✅ Added",
                f"Account '{name}'"
                f" added!")
        except Exception as e:
            messagebox.showerror(
                "Error", str(e))


# ══════════════════════════════════════════════
#  Print helper
# ══════════════════════════════════════════════
def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("600x680")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()-600)//2
    y = (win.winfo_screenheight()-680)//2
    win.geometry(f"600x680+{x}+{y}")
    win.bind("<Escape>",
             lambda e: win.destroy())

    tk.Label(win,
             text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["hdr"],
             fg="white"
             ).pack(fill="x", ipady=8)

    txt = tk.Text(
        win,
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
                subprocess.run(["lpr",path])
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
             bg="#E8EDF5",
             fg=CLR["muted"]
             ).pack(side="left", padx=10)
    win.bind("<Control-p>",
             lambda e: do_print())
