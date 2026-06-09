"""
tax_report.py  –  Hotel Management System
GST / Tax Report — correct column names
  guests    : first_name, last_name
  rooms     : type_id
  room_types: type_name, base_rate
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date


CLR = {
    "header_bg":  "#1B2A4A",
    "content_bg": "#F4F6FA",
    "white":      "#FFFFFF",
    "text_dark":  "#2C3E50",
    "text_light": "#7F8FA6",
    "accent":     "#4A90D9",
    "success":    "#27AE60",
    "danger":     "#E74C3C",
    "warning":    "#F39C12",
    "border":     "#DDE3EE",
    "input_bg":   "#FAFBFD",
}

# GST rates (change karo agar alag ho)
CGST_PCT  = 6.0    # %
SGST_PCT  = 6.0    # %
LUXURY_PCT= 0.0    # %


def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    TaxReport(parent, current_user, get_conn)


class TaxReport:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        # Header
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🧾  GST / Tax Report",
                 font=("Arial", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]
                 ).pack(side="left", padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(ff, text="From:", font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["text_dark"]
                 ).pack(side="left", padx=(12, 4), pady=8)

        self.v_from = tk.StringVar(
            value=str(date.today().replace(day=1)))
        tk.Entry(ff, textvariable=self.v_from,
                 font=("Arial", 10), width=12,
                 bg=CLR["input_bg"], relief="solid", bd=1
                 ).pack(side="left", padx=4, ipady=3)

        tk.Label(ff, text="To:", font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["text_dark"]
                 ).pack(side="left", padx=(10, 4))

        self.v_to = tk.StringVar(value=str(date.today()))
        tk.Entry(ff, textvariable=self.v_to,
                 font=("Arial", 10), width=12,
                 bg=CLR["input_bg"], relief="solid", bd=1
                 ).pack(side="left", padx=4, ipady=3)

        # GST % fields
        tk.Label(ff, text="CGST%:", font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["text_dark"]
                 ).pack(side="left", padx=(14, 3))
        self.v_cgst = tk.StringVar(value=str(CGST_PCT))
        tk.Entry(ff, textvariable=self.v_cgst,
                 font=("Arial", 9), width=5,
                 bg=CLR["input_bg"], relief="solid", bd=1
                 ).pack(side="left", padx=3)

        tk.Label(ff, text="SGST%:", font=("Arial", 9, "bold"),
                 bg=CLR["white"], fg=CLR["text_dark"]
                 ).pack(side="left", padx=(8, 3))
        self.v_sgst = tk.StringVar(value=str(SGST_PCT))
        tk.Entry(ff, textvariable=self.v_sgst,
                 font=("Arial", 9), width=5,
                 bg=CLR["input_bg"], relief="solid", bd=1
                 ).pack(side="left", padx=3)

        tk.Button(ff, text="🔍  Generate",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=5,
                  command=self._load
                  ).pack(side="left", padx=10)

        tk.Button(ff, text="📊  Export CSV",
                  font=("Arial", 9),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=12, pady=5,
                  command=self._export_csv
                  ).pack(side="left")

        # Summary totals bar
        self.summary = tk.Frame(self.parent, bg="#FEF9E7",
                                highlightbackground=CLR["border"],
                                highlightthickness=1)
        self.summary.pack(fill="x", padx=12, pady=(0, 4))

        self.lbl_taxable = self._slbl("Taxable: ₹0")
        self.lbl_cgst    = self._slbl("CGST: ₹0")
        self.lbl_sgst    = self._slbl("SGST: ₹0")
        self.lbl_total   = self._slbl("Grand Total: ₹0")

        # Treeview
        tf = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cols = ("res_id", "guest", "room", "type",
                "check_in", "check_out", "nights",
                "taxable", "cgst", "sgst", "total", "status")
        hdrs = ("Res#", "Guest", "Room", "Type",
                "Check-In", "Check-Out", "Nights",
                "Taxable (₹)", "CGST (₹)", "SGST (₹)",
                "Total (₹)", "Status")
        widths = (50, 165, 58, 90,
                  85, 85, 48,
                  90, 75, 75, 85, 85)

        style = ttk.Style()
        style.configure("TR.Treeview",
                        background=CLR["white"],
                        fieldbackground=CLR["white"],
                        rowheight=24, font=("Arial", 9))
        style.configure("TR.Treeview.Heading",
                        background=CLR["header_bg"],
                        foreground=CLR["white"],
                        font=("Arial", 9, "bold"))
        style.map("TR.Treeview",
                  background=[("selected", "#D6EAF8")],
                  foreground=[("selected", CLR["text_dark"])])

        self.tree = ttk.Treeview(
            tf, columns=cols, show="headings",
            style="TR.Treeview")

        for c, h, w in zip(cols, hdrs, widths):
            self.tree.heading(c, text=h)
            self.tree.column(
                c, width=w,
                anchor="w" if c == "guest" else "center")

        vsb = ttk.Scrollbar(tf, orient="vertical",
                            command=self.tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",
                            command=self.tree.xview)
        self.tree.configure(
            yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        self._load()

    def _slbl(self, text):
        lbl = tk.Label(self.summary, text=text,
                       font=("Arial", 9, "bold"),
                       bg="#FEF9E7", fg=CLR["warning"],
                       padx=18, pady=5)
        lbl.pack(side="left")
        return lbl

    def _load(self):
        for r in self.tree.get_children():
            self.tree.delete(r)

        try:
            cgst_pct = float(self.v_cgst.get() or 0)
            sgst_pct = float(self.v_sgst.get() or 0)
        except:
            messagebox.showwarning("Input",
                "CGST/SGST percentage sahi likhein")
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            # ── CORRECT column names ──────────────────────────────
            cur.execute("""
                SELECT
                    r.id,
                    g.first_name || ' ' || g.last_name  AS guest,
                    rm.room_number,
                    rt.type_name,
                    r.check_in,
                    r.check_out,
                    (r.check_out - r.check_in)          AS nights,
                    (r.check_out - r.check_in)
                        * r.rate_per_night              AS taxable,
                    r.status
                FROM   reservations r
                JOIN   guests       g  ON g.id  = r.guest_id
                JOIN   rooms        rm ON rm.id = r.room_id
                LEFT JOIN room_types rt ON rt.id = rm.type_id
                WHERE  r.check_in BETWEEN %s AND %s
                  AND  r.status IN ('CheckedIn','CheckedOut')
                ORDER  BY r.check_in DESC
            """, (self.v_from.get(), self.v_to.get()))

            rows = cur.fetchall()
            cur.close(); conn.close()

            sum_taxable = 0.0
            sum_cgst    = 0.0
            sum_sgst    = 0.0
            sum_total   = 0.0

            for row in rows:
                (res_id, guest, room, rtype,
                 ci, co, nights, taxable, status) = row

                taxable_amt = float(taxable or 0)
                cgst_amt    = round(taxable_amt * cgst_pct / 100, 2)
                sgst_amt    = round(taxable_amt * sgst_pct / 100, 2)
                total_amt   = round(
                    taxable_amt + cgst_amt + sgst_amt, 2)

                self.tree.insert("", "end", values=(
                    res_id, guest, room, rtype,
                    ci, co, nights,
                    f"{taxable_amt:,.2f}",
                    f"{cgst_amt:,.2f}",
                    f"{sgst_amt:,.2f}",
                    f"{total_amt:,.2f}",
                    status
                ))

                sum_taxable += taxable_amt
                sum_cgst    += cgst_amt
                sum_sgst    += sgst_amt
                sum_total   += total_amt

            self.lbl_taxable.config(
                text=f"Taxable: ₹{sum_taxable:,.2f}")
            self.lbl_cgst.config(
                text=f"CGST: ₹{sum_cgst:,.2f}")
            self.lbl_sgst.config(
                text=f"SGST: ₹{sum_sgst:,.2f}")
            self.lbl_total.config(
                text=f"Grand Total: ₹{sum_total:,.2f}")

            if not rows:
                self.tree.insert("", "end",
                    values=("", "— Is period mein koi data nahi —",
                            "", "", "", "", "",
                            "", "", "", "", ""))

        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _export_csv(self):
        import csv
        from tkinter import filedialog
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv")],
            initialfile=f"tax_report_{date.today()}.csv")
        if not path:
            return
        try:
            with open(path, "w", newline="",
                      encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow([
                    "Res#", "Guest", "Room", "Type",
                    "Check-In", "Check-Out", "Nights",
                    "Taxable", "CGST", "SGST",
                    "Total", "Status"])
                for row_id in self.tree.get_children():
                    writer.writerow(
                        self.tree.item(row_id, "values"))
            messagebox.showinfo("Exported",
                f"Tax report save ho gayi:\n{path}")
        except Exception as e:
            messagebox.showerror("Export Error", str(e))
