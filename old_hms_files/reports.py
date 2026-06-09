"""
reports.py  –  Hotel Management System
Complete Reports Module
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Reports:
  1.  Reservation Report
  2.  Room Rent Report
  3.  Food Bill Report
  4.  Room Service Report
  5.  Check-Out Bill Report
  6.  GST / Tax Report
  7.  Guest Report
  8.  Daily Revenue Report
  9.  Occupancy Report
  10. Pending KOT Report

Har report mein:
  ✅ Filter (date range, status)
  🖨️ Print
  📊 Export to Excel
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import date
import os, tempfile

try:
    from openpyxl import Workbook
    from openpyxl.styles import (
        Font, PatternFill, Alignment, Border, Side)
    from openpyxl.utils import get_column_letter
    XL = True
except ImportError:
    XL = False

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
    "alt":     "#EBF5FB",
    "green":   "#EAFAF1",
    "red":     "#FDEDEC",
    "yellow":  "#FEF9E7",
    "blue":    "#EBF5FB",
}

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ════════════════════════════════════════════════════════
def show(parent, current_user, get_conn):
    for w in parent.winfo_children():
        w.destroy()
    ReportsFrame(parent, current_user, get_conn)


# ════════════════════════════════════════════════════════
#  Excel helpers
# ════════════════════════════════════════════════════════
def _thin():
    s = Side(style="thin", color="CCCCCC")
    return Border(
        left=s, right=s, top=s, bottom=s)


def _xl_hdr(cell, bg="1B2A4A", fg="FFFFFF"):
    cell.font = Font(
        bold=True, color=fg,
        name="Arial", size=9)
    cell.fill = PatternFill(
        "solid", fgColor=bg)
    cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
        wrap_text=True)
    cell.border = _thin()


def _xl_data(cell, bold=False,
             align="left", bg=None,
             color="2C3E50"):
    cell.font = Font(
        name="Arial", size=9,
        bold=bold, color=color)
    cell.alignment = Alignment(
        horizontal=align,
        vertical="center")
    cell.border = _thin()
    if bg:
        cell.fill = PatternFill(
            "solid", fgColor=bg)


def _xl_title(ws, text, ncols):
    ws.merge_cells(
        start_row=1, start_column=1,
        end_row=1, end_column=ncols)
    c = ws.cell(1, 1, text)
    c.font = Font(
        bold=True, size=12,
        color="FFFFFF", name="Arial")
    c.fill = PatternFill(
        "solid", fgColor="1B2A4A")
    c.alignment = Alignment(
        horizontal="center",
        vertical="center")
    ws.row_dimensions[1].height = 26


def _xl_hdrs(ws, row, headers):
    for col, h in enumerate(headers, 1):
        _xl_hdr(ws.cell(row, col, h))
    ws.row_dimensions[row].height = 20


def _xl_widths(ws, widths):
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[
            get_column_letter(i)].width = w


def save_excel(wb, report_name):
    path = filedialog.asksaveasfilename(
        defaultextension=".xlsx",
        filetypes=[("Excel", "*.xlsx"),
                   ("All", "*.*")],
        initialfile=(
            f"{report_name.replace(' ','_')}"
            f"_{date.today()}.xlsx"))
    if not path:
        return
    try:
        wb.save(path)
        messagebox.showinfo(
            "✅  Exported",
            f"Excel file save ho gayi!\n\n{path}")
    except Exception as e:
        messagebox.showerror(
            "Export Error", str(e))


# ════════════════════════════════════════════════════════
#  Print helper
# ════════════════════════════════════════════════════════
def print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("600x680")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth()  - 600) // 2
    y = (win.winfo_screenheight() - 680) // 2
    win.geometry(f"600x680+{x}+{y}")
    win.bind("<Escape>",
             lambda e: win.destroy())

    tk.Label(win, text=f"🖨️  {title}",
             font=("Arial", 11, "bold"),
             bg=CLR["hdr"], fg="white"
             ).pack(fill="x", ipady=8)

    txt = tk.Text(
        win,
        font=("Courier New", 9),
        bg="#FFFFF0", fg="#111",
        relief="flat", padx=10, pady=8)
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
                    ["notepad.exe", "/p", path],
                    timeout=10)
            else:
                subprocess.run(["lpr", path])
            messagebox.showinfo(
                "Print",
                "Printer ko bheja gaya!",
                parent=win)
        except Exception as e:
            try:
                import subprocess
                subprocess.Popen(
                    ["notepad.exe", path])
                messagebox.showinfo(
                    "Print",
                    "Notepad mein khula hai.\n"
                    "Ctrl+P se print karein.",
                    parent=win)
            except:
                messagebox.showinfo(
                    "Print",
                    "File copy karke\n"
                    "manually print karein.",
                    parent=win)

    def save_txt():
        path = filedialog.asksaveasfilename(
            parent=win,
            defaultextension=".txt",
            filetypes=[("Text", "*.txt")],
            initialfile=f"{title}.txt")
        if path:
            with open(path, "w",
                      encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo(
                "Saved", f"Saved:\n{path}",
                parent=win)

    tk.Button(bf, text="🖨️  Print",
              font=("Arial", 10, "bold"),
              bg=CLR["success"], fg="white",
              relief="flat", cursor="hand2",
              padx=16, pady=6,
              command=do_print
              ).pack(side="right", padx=8, pady=6)
    tk.Button(bf, text="💾  Save TXT",
              font=("Arial", 9),
              bg=CLR["accent"], fg="white",
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=save_txt
              ).pack(side="right", pady=6)
    tk.Button(bf, text="✖  Close",
              font=("Arial", 9),
              bg=CLR["danger"], fg="white",
              relief="flat", cursor="hand2",
              padx=12, pady=6,
              command=win.destroy
              ).pack(side="right",
                     padx=4, pady=6)
    tk.Label(bf,
             text="Ctrl+P = Print  |  ESC = Close",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5",
             fg=CLR["muted"]
             ).pack(side="left", padx=10)
    win.bind("<Control-p>",
             lambda e: do_print())


# ════════════════════════════════════════════════════════
#  Treeview style helper
# ════════════════════════════════════════════════════════
_tv_count = 0


def make_tree(parent, cols, hdrs, widths,
              height=12):
    global _tv_count
    _tv_count += 1
    sname = f"RPT{_tv_count}.Treeview"
    s = ttk.Style()
    s.configure(sname,
                background=CLR["white"],
                fieldbackground=CLR["white"],
                rowheight=23,
                font=("Arial", 9))
    s.configure(sname + ".Heading",
                background=CLR["hdr"],
                foreground="white",
                font=("Arial", 9, "bold"))
    s.map(sname,
          background=[("selected", "#D6EAF8")],
          foreground=[("selected", CLR["dark"])])

    tv = ttk.Treeview(
        parent, columns=cols,
        show="headings",
        style=sname, height=height)
    for c, h, w in zip(cols, hdrs, widths):
        tv.heading(c, text=h)
        tv.column(
            c, width=w,
            anchor="w"
            if c in ("guest", "item", "desc",
                     "name", "description")
            else "center")
    tv.tag_configure(
        "alt", background=CLR["alt"])
    tv.tag_configure(
        "green", background=CLR["green"])
    tv.tag_configure(
        "red",   background=CLR["red"])
    tv.tag_configure(
        "yellow", background=CLR["yellow"])
    tv.tag_configure(
        "blue",  background=CLR["blue"])
    return tv


# ════════════════════════════════════════════════════════
#  Filter bar builder
# ════════════════════════════════════════════════════════
def filter_bar(parent, show_status=False,
               status_vals=None,
               show_room=False,
               extra_btn=None):
    ff = tk.Frame(parent, bg=CLR["white"],
                  highlightbackground=CLR["border"],
                  highlightthickness=1)
    ff.pack(fill="x", padx=12, pady=(8, 4))

    def flbl(t):
        tk.Label(ff, text=t,
                 font=("Arial", 9, "bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",
                        padx=(10, 3), pady=7)

    def fentry(var, w=12):
        e = tk.Entry(
            ff, textvariable=var,
            font=("Arial", 10), width=w,
            bg=CLR["input"],
            relief="solid", bd=1)
        e.pack(side="left", padx=3, ipady=3)
        return e

    flbl("From:")
    v_from = tk.StringVar(
        value=str(date.today().replace(day=1)))
    fentry(v_from)

    flbl("To:")
    v_to = tk.StringVar(value=str(date.today()))
    fentry(v_to)

    v_status = None
    if show_status:
        flbl("Status:")
        v_status = tk.StringVar(value="All")
        ttk.Combobox(
            ff, textvariable=v_status,
            values=status_vals or ["All"],
            state="readonly",
            font=("Arial", 9), width=12
        ).pack(side="left", padx=4)

    v_room = None
    if show_room:
        flbl("Room:")
        v_room = tk.StringVar()
        fentry(v_room, w=8)

    return ff, v_from, v_to, v_status, v_room


# ════════════════════════════════════════════════════════
#  Summary bar
# ════════════════════════════════════════════════════════
def sum_bar(parent, labels):
    sb = tk.Frame(parent, bg="#EBF3FB",
                  highlightbackground=CLR["border"],
                  highlightthickness=1)
    sb.pack(fill="x", padx=12, pady=(0, 4))
    lbls = {}
    for key, text in labels.items():
        l = tk.Label(sb, text=text,
                     font=("Arial", 9, "bold"),
                     bg="#EBF3FB",
                     fg=CLR["accent"],
                     padx=14, pady=5)
        l.pack(side="left")
        lbls[key] = l
    return lbls


# ════════════════════════════════════════════════════════
#  Bottom button bar
# ════════════════════════════════════════════════════════
def btn_bar(parent, on_load, on_print,
            on_excel, extra=None):
    bb = tk.Frame(parent, bg="#E8EDF5",
                  highlightbackground=CLR["border"],
                  highlightthickness=1,
                  height=46)
    bb.pack(side="bottom", fill="x")
    bb.pack_propagate(False)

    tk.Button(bb, text="📊  Export Excel",
              font=("Arial", 9, "bold"),
              bg=CLR["success"], fg="white",
              relief="flat", cursor="hand2",
              padx=14, pady=6,
              command=on_excel
              ).pack(side="right", padx=6, pady=6)

    tk.Button(bb, text="🖨️  Print",
              font=("Arial", 9, "bold"),
              bg=CLR["accent"], fg="white",
              relief="flat", cursor="hand2",
              padx=14, pady=6,
              command=on_print
              ).pack(side="right", pady=6)

    tk.Button(bb, text="🔍  Load Report",
              font=("Arial", 9, "bold"),
              bg=CLR["hdr"], fg="white",
              relief="flat", cursor="hand2",
              padx=14, pady=6,
              command=on_load
              ).pack(side="right",
                     padx=6, pady=6)

    if extra:
        for lbl, cmd, clr in extra:
            tk.Button(bb, text=lbl,
                      font=("Arial", 9),
                      bg=clr, fg="white",
                      relief="flat",
                      cursor="hand2",
                      padx=12, pady=6,
                      command=cmd
                      ).pack(side="right",
                             padx=3, pady=6)

    tk.Label(bb,
             text="Enter date YYYY-MM-DD format mein",
             font=("Arial", 8, "italic"),
             bg="#E8EDF5",
             fg=CLR["muted"]
             ).pack(side="left", padx=10)


# ════════════════════════════════════════════════════════
#  Main Reports Frame
# ════════════════════════════════════════════════════════
class ReportsFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn
        self._hotel   = self._load_hotel()
        self._build()

    def _load_hotel(self):
        info = {
            "hotel_name": "My Hotel",
            "address":    "",
            "phone":      "",
            "gstin":      "",
        }
        conn = self.get_conn()
        if conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT key, value "
                    "FROM hotel_info")
                for r in cur.fetchall():
                    info[r[0]] = r[1]
                cur.close(); conn.close()
            except:
                pass
        return info

    def _build(self):
        # Header
        hdr = tk.Frame(
            self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(
            hdr, text="📊  Reports Center",
            font=("Arial", 13, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(side="left", padx=16, pady=10)

        # Left sidebar + right content
        main = tk.Frame(
            self.parent, bg=CLR["bg"])
        main.pack(fill="both", expand=True)

        # Sidebar
        sb = tk.Frame(main, bg=CLR["hdr"],
                      width=180)
        sb.pack(side="left", fill="y")
        sb.pack_propagate(False)

        tk.Label(sb, text="SELECT REPORT",
                 font=("Arial", 8, "bold"),
                 bg=CLR["hdr"],
                 fg="#7F9EC0",
                 padx=10
                 ).pack(anchor="w",
                        pady=(12, 4))

        reports = [
            ("📋", "Reservation",
             self._rpt_reservation),
            ("🏨", "Room Rent",
             self._rpt_room_rent),
            ("🍽️", "Food Bill",
             self._rpt_food_bill),
            ("🔄", "Room Service",
             self._rpt_room_service),
            ("🧾", "Check-Out Bill",
             self._rpt_checkout),
            ("💹", "GST / Tax",
             self._rpt_gst),
            ("👥", "Guest Report",
             self._rpt_guest),
            ("📊", "Daily Revenue",
             self._rpt_daily),
            ("🏠", "Occupancy",
             self._rpt_occupancy),
            ("⏳", "Pending KOT",
             self._rpt_pending_kot),
        ]

        self._active_btn = None
        self._content = tk.Frame(
            main, bg=CLR["bg"])
        self._content.pack(
            side="left", fill="both",
            expand=True)

        for icon, name, fn in reports:
            b = tk.Button(
                sb,
                text=f"  {icon}  {name}",
                font=("Arial", 10),
                bg=CLR["hdr"], fg="white",
                relief="flat",
                cursor="hand2",
                anchor="w", padx=10,
                pady=8,
                activebackground="#4A90D9",
                activeforeground="white",
                command=lambda f=fn, b_=None,
                n=name: self._open(f, n)
            )
            b.pack(fill="x")
            b.bind("<Enter>",
                   lambda e, btn=b: btn.config(
                       bg="#4A90D9"))
            b.bind("<Leave>",
                   lambda e, btn=b: btn.config(
                       bg=CLR["hdr"]
                       if btn
                          != self._active_btn
                       else "#2E5F9A"))

        # Load first report by default
        self._open(
            self._rpt_reservation,
            "Reservation")

    def _open(self, fn, name):
        for w in self._content.winfo_children():
            w.destroy()
        fn(self._content)

    def _hotel_header(self, W=56):
        h = self._hotel
        lines = []
        lines.append("=" * W)
        lines.append(
            h.get("hotel_name",
                  "Hotel").center(W))
        if h.get("address"):
            lines.append(
                h["address"].center(W))
        if h.get("phone"):
            lines.append(
                f"Ph: {h['phone']}".center(W))
        if h.get("gstin"):
            lines.append(
                f"GSTIN: {h['gstin']}"
                .center(W))
        return lines

    # ══════════════════════════════════════════
    #  1. RESERVATION REPORT
    # ══════════════════════════════════════════
    def _rpt_reservation(self, parent):
        tk.Label(
            parent, text="📋  Reservation Report",
            font=("Arial", 11, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=5, padx=12,
               pady=(8, 0))

        ff, v_from, v_to, v_status, _ = \
            filter_bar(
                parent, show_status=True,
                status_vals=[
                    "All", "Reserved",
                    "CheckedIn", "CheckedOut",
                    "Cancelled"])

        slbls = sum_bar(parent, {
            "total": "Total: 0",
            "ci":    "Check-Ins: 0",
            "co":    "Check-Outs: 0",
            "rev":   "Revenue: ₹0",
        })

        cols   = ("id","guest","mobile","room",
                  "type","ci","co","nts",
                  "rate","total","status")
        hdrs   = ("Res#","Guest","Mobile","Room",
                  "Type","Check-In","Check-Out",
                  "Nts","Rate","Total ₹","Status")
        widths = (50,165,105,58,90,
                  85,85,45,80,85,85)

        tf = tk.Frame(
            parent, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        tv = make_tree(tf, cols, hdrs, widths)
        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=tv.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=tv.xview)
        tv.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                sql = """
                    SELECT r.id,
                        g.first_name||' '||
                            g.last_name,
                        g.mobile,
                        rm.room_number,
                        COALESCE(rt.type_name,''),
                        r.check_in, r.check_out,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER),
                        r.rate_per_night,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER)
                         * r.rate_per_night,
                        r.status
                    FROM reservations r
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    LEFT JOIN room_types rt
                         ON rt.id=rm.type_id
                    WHERE r.check_in
                          BETWEEN %s AND %s
                """
                params = [
                    v_from.get(), v_to.get()]
                st = v_status.get() \
                    if v_status else "All"
                if st != "All":
                    sql += " AND r.status=%s"
                    params.append(st)
                sql += " ORDER BY r.id DESC"
                cur.execute(sql, params)
                rows = cur.fetchall()
                cur.close(); conn.close()

                tot=ci=co=rev=0
                for i, row in enumerate(rows):
                    tag = (
                        "green"
                        if row[10]=="CheckedIn"
                        else "red"
                        if row[10]=="CheckedOut"
                        else "blue"
                        if row[10]=="Reserved"
                        else "alt"
                        if i%2==0 else "")
                    tv.insert("", "end",
                              values=row,
                              tags=(tag,))
                    tot += 1
                    if row[10]=="CheckedIn":
                        ci += 1
                    if row[10]=="CheckedOut":
                        co += 1
                    try:
                        rev += float(row[9] or 0)
                    except:
                        pass

                slbls["total"].config(
                    text=f"Total: {tot}")
                slbls["ci"].config(
                    text=f"Check-Ins: {ci}")
                slbls["co"].config(
                    text=f"Check-Outs: {co}")
                slbls["rev"].config(
                    text=f"Revenue: ₹{rev:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error", str(e))

        def do_print():
            rows = [tv.item(i, "values")
                    for i in tv.get_children()]
            if not rows:
                messagebox.showwarning(
                    "Empty",
                    "Pehle report load karein")
                return
            W = 98
            lines = self._hotel_header(W)
            lines.append(
                "RESERVATION REPORT".center(W))
            lines.append(
                f"Period: {v_from.get()}"
                f" to {v_to.get()}".center(W))
            lines.append("-" * W)
            lines.append(
                f"{'Res#':>5} "
                f"{'Guest':<20}"
                f"{'Room':>6}"
                f"{'Check-In':>12}"
                f"{'Check-Out':>12}"
                f"{'Nts':>5}"
                f"{'Rate':>8}"
                f"{'Total':>10}"
                f"{'Status':>12}")
            lines.append("-" * W)
            for r in rows:
                try:
                    lines.append(
                        f"{str(r[0]):>5} "
                        f"{str(r[1])[:20]:<20}"
                        f"{str(r[3]):>6}"
                        f"{str(r[5]):>12}"
                        f"{str(r[6]):>12}"
                        f"{str(r[7]):>5}"
                        f"{float(r[8] or 0):>8.0f}"
                        f"{float(r[9] or 0):>10.0f}"
                        f"{str(r[10]):>12}")
                except:
                    pass
            lines.append("=" * W)
            print_text(
                "\n".join(lines),
                "Reservation Report",
                parent)

        def do_excel():
            if not XL:
                messagebox.showerror(
                    "Error",
                    "openpyxl install karein:\n"
                    "pip install openpyxl")
                return
            rows = [tv.item(i, "values")
                    for i in tv.get_children()]
            if not rows:
                messagebox.showwarning(
                    "Empty",
                    "Pehle report load karein")
                return
            wb = Workbook()
            ws = wb.active
            ws.title = "Reservation Report"
            ws.sheet_view.showGridLines = False
            _xl_title(ws,
                      "RESERVATION REPORT",
                      11)
            _xl_hdrs(ws, 2,
                     ["Res#","Guest","Mobile",
                      "Room","Type",
                      "Check-In","Check-Out",
                      "Nights","Rate",
                      "Total ₹","Status"])
            for i, row in enumerate(rows, 3):
                bg = "EBF5FB" \
                    if i % 2 == 0 else None
                for j, val in enumerate(row,1):
                    c = ws.cell(i, j,
                        val if val else "")
                    _xl_data(c, bg=bg,
                             align="center"
                             if j in (1,4,6,7,
                                      8,9,10)
                             else "left")
            _xl_widths(ws,
                [7,18,13,8,12,12,12,7,
                 10,10,12])
            save_excel(wb, "Reservation_Report")

        btn_bar(parent, load,
                do_print, do_excel)
        load()

    # ══════════════════════════════════════════
    #  2. ROOM RENT REPORT
    # ══════════════════════════════════════════
    def _rpt_room_rent(self, parent):
        tk.Label(
            parent, text="🏨  Room Rent Report",
            font=("Arial", 11, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=5, padx=12,
               pady=(8, 0))

        ff, v_from, v_to, v_status, _ = \
            filter_bar(
                parent, show_status=True,
                status_vals=[
                    "All","CheckedIn",
                    "CheckedOut"])

        slbls = sum_bar(parent, {
            "recs":  "Records: 0",
            "rent":  "Room Rent: ₹0",
            "cgst":  "CGST: ₹0",
            "sgst":  "SGST: ₹0",
            "grand": "Grand Total: ₹0",
        })

        cols   = ("id","guest","room","type",
                  "ci","co","nts","rate",
                  "rent","cgst","sgst",
                  "grand","status")
        hdrs   = ("Res#","Guest","Room","Type",
                  "Check-In","Check-Out",
                  "Nts","Rate",
                  "Rent ₹","CGST ₹","SGST ₹",
                  "Grand ₹","Status")
        widths = (50,155,58,90,
                  82,82,42,80,
                  82,70,70,82,82)

        tf = tk.Frame(
            parent, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        tv = make_tree(tf, cols, hdrs, widths)
        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=tv.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=tv.xview)
        tv.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                sql = """
                    SELECT r.id,
                        g.first_name||' '||
                            g.last_name,
                        rm.room_number,
                        COALESCE(rt.type_name,''),
                        r.check_in, r.check_out,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER),
                        r.rate_per_night,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER)
                         * r.rate_per_night,
                        r.status
                    FROM reservations r
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    LEFT JOIN room_types rt
                         ON rt.id=rm.type_id
                    WHERE r.check_in
                          BETWEEN %s AND %s
                """
                params = [
                    v_from.get(), v_to.get()]
                st = v_status.get() \
                    if v_status else "All"
                if st != "All":
                    sql += " AND r.status=%s"
                    params.append(st)
                sql += " ORDER BY r.id DESC"
                cur.execute(sql, params)
                rows = cur.fetchall()
                cur.close(); conn.close()

                t_rent=t_cgst=t_sgst=t_g=0
                for i, row in enumerate(rows):
                    rent = float(row[8] or 0)
                    cgst = round(rent*0.06, 2)
                    sgst = round(rent*0.06, 2)
                    g    = round(
                        rent+cgst+sgst, 2)
                    display = list(row[:9]) + [
                        cgst, sgst, g, row[9]]
                    tag = (
                        "green"
                        if row[9]=="CheckedIn"
                        else "red"
                        if row[9]=="CheckedOut"
                        else "alt"
                        if i%2==0 else "")
                    tv.insert("", "end",
                              values=display,
                              tags=(tag,))
                    t_rent += rent
                    t_cgst += cgst
                    t_sgst += sgst
                    t_g    += g

                slbls["recs"].config(
                    text=f"Records: {len(rows)}")
                slbls["rent"].config(
                    text=f"Room Rent: "
                         f"₹{t_rent:,.0f}")
                slbls["cgst"].config(
                    text=f"CGST: ₹{t_cgst:,.0f}")
                slbls["sgst"].config(
                    text=f"SGST: ₹{t_sgst:,.0f}")
                slbls["grand"].config(
                    text=f"Grand: ₹{t_g:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error", str(e))

        def do_print():
            rows = [tv.item(i,"values")
                    for i in tv.get_children()]
            if not rows:
                messagebox.showwarning(
                    "Empty",
                    "Pehle load karein")
                return
            W = 90
            lines = self._hotel_header(W)
            lines.append(
                "ROOM RENT REPORT".center(W))
            lines.append(
                f"Period: {v_from.get()}"
                f" to {v_to.get()}".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'#':>5} "
                f"{'Guest':<18}"
                f"{'Room':>6}"
                f"{'CI':>12}"
                f"{'CO':>12}"
                f"{'N':>4}"
                f"{'Rent':>9}"
                f"{'CGST':>8}"
                f"{'SGST':>8}"
                f"{'Total':>9}")
            lines.append("-"*W)
            t_g = 0
            for r in rows:
                try:
                    g = float(r[11] or 0)
                    t_g += g
                    lines.append(
                        f"{str(r[0]):>5} "
                        f"{str(r[1])[:18]:<18}"
                        f"{str(r[2]):>6}"
                        f"{str(r[4]):>12}"
                        f"{str(r[5]):>12}"
                        f"{str(r[6]):>4}"
                        f"{float(r[8] or 0):>9.2f}"
                        f"{float(r[9] or 0):>8.2f}"
                        f"{float(r[10] or 0):>8.2f}"
                        f"{g:>9.2f}")
                except:
                    pass
            lines.append("="*W)
            lines.append(
                f"{'GRAND TOTAL':<60}"
                f"{t_g:>9.2f}")
            print_text(
                "\n".join(lines),
                "Room Rent Report", parent)

        def do_excel():
            if not XL:
                return
            rows = [tv.item(i,"values")
                    for i in tv.get_children()]
            if not rows:
                return
            wb = Workbook()
            ws = wb.active
            ws.title = "Room Rent Report"
            ws.sheet_view.showGridLines = False
            _xl_title(ws,"ROOM RENT REPORT",13)
            _xl_hdrs(ws,2,
                ["Res#","Guest","Room","Type",
                 "Check-In","Check-Out","Nights",
                 "Rate","Rent ₹",
                 "CGST 6% ₹","SGST 6% ₹",
                 "Grand Total ₹","Status"])
            for i,row in enumerate(rows,3):
                bg = "EBF5FB" \
                    if i%2==0 else None
                for j,val in enumerate(row,1):
                    c = ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="center"
                        if j in (1,3,5,6,7,8,
                                 9,10,11,12)
                        else "left")
            _xl_widths(ws,
                [7,18,8,12,12,12,7,9,
                 10,10,10,12,12])
            save_excel(wb,"Room_Rent_Report")

        btn_bar(parent, load,
                do_print, do_excel)
        load()

    # ══════════════════════════════════════════
    #  3. FOOD BILL REPORT
    # ══════════════════════════════════════════
    def _rpt_food_bill(self, parent):
        tk.Label(
            parent,
            text="🍽️  Food Bill Report",
            font=("Arial", 11, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=5, padx=12,
               pady=(8, 0))

        ff, v_from, v_to, v_status, _ = \
            filter_bar(
                parent, show_status=True,
                status_vals=[
                    "All","Pending","Served",
                    "Billed","Cancelled"])

        slbls = sum_bar(parent, {
            "orders": "Orders: 0",
            "sub":    "Subtotal: ₹0",
            "tax":    "Tax: ₹0",
            "grand":  "Grand: ₹0",
        })

        cols   = ("id","date","table","type",
                  "items","sub","cgst",
                  "sgst","total","status")
        hdrs   = ("Order#","Date","Table/Room",
                  "Type","Items",
                  "Sub ₹","CGST ₹","SGST ₹",
                  "Total ₹","Status")
        widths = (65,100,95,80,200,
                  75,70,70,80,80)

        tf = tk.Frame(
            parent, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        tv = make_tree(tf, cols, hdrs, widths)
        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=tv.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=tv.xview)
        tv.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                sql = """
                    SELECT
                        o.id,
                        DATE(o.order_date),
                        COALESCE(o.table_no,
                         'Rm-'||
                         CAST(o.room_id AS TEXT),
                         'T/A'),
                        o.order_type,
                        GROUP_CONCAT(
                            mi.item_name||
                            'x'||
                            CAST(oi.quantity
                                 AS TEXT),', '),
                        o.total_amount,
                        o.status
                    FROM fb_orders o
                    LEFT JOIN fb_order_items oi
                         ON oi.order_id=o.id
                    LEFT JOIN menu_items mi
                         ON mi.id=oi.item_id
                    WHERE DATE(o.order_date)
                          BETWEEN %s AND %s
                """
                params = [
                    v_from.get(), v_to.get()]
                st = v_status.get() \
                    if v_status else "All"
                if st != "All":
                    sql += " AND o.status=%s"
                    params.append(st)
                sql += (" GROUP BY o.id"
                        " ORDER BY o.id DESC")
                cur.execute(sql, params)
                rows = cur.fetchall()
                cur.close(); conn.close()

                t_sub=t_tax=t_g=0
                for i, row in enumerate(rows):
                    sub  = float(row[5] or 0)
                    cgst = round(sub*0.025, 2)
                    sgst = round(sub*0.025, 2)
                    g    = round(
                        sub+cgst+sgst, 2)
                    st   = row[6]
                    tag  = (
                        "yellow"
                        if st=="Pending"
                        else "green"
                        if st=="Served"
                        else "blue"
                        if st=="Billed"
                        else "red"
                        if st=="Cancelled"
                        else "alt"
                        if i%2==0 else "")
                    tv.insert("", "end",
                        values=(
                            row[0],row[1],
                            row[2],row[3],
                            row[4],
                            f"{sub:.2f}",
                            f"{cgst:.2f}",
                            f"{sgst:.2f}",
                            f"{g:.2f}",
                            st),
                        tags=(tag,))
                    t_sub += sub
                    t_tax += cgst+sgst
                    t_g   += g

                slbls["orders"].config(
                    text=f"Orders: {len(rows)}")
                slbls["sub"].config(
                    text=f"Sub: ₹{t_sub:,.0f}")
                slbls["tax"].config(
                    text=f"Tax: ₹{t_tax:,.0f}")
                slbls["grand"].config(
                    text=f"Grand: ₹{t_g:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error", str(e))

        def do_print():
            rows = [tv.item(i,"values")
                    for i in tv.get_children()]
            if not rows:
                return
            W = 90
            lines = self._hotel_header(W)
            lines.append(
                "FOOD BILL REPORT".center(W))
            lines.append(
                f"{v_from.get()} to "
                f"{v_to.get()}".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'Ord#':>6} "
                f"{'Date':>12}"
                f"{'Table':>10}"
                f"{'Type':>10}"
                f"{'Sub':>9}"
                f"{'CGST':>8}"
                f"{'SGST':>8}"
                f"{'Total':>9}"
                f"{'Status':>12}")
            lines.append("-"*W)
            t_g = 0
            for r in rows:
                try:
                    g = float(r[8] or 0)
                    t_g += g
                    lines.append(
                        f"{str(r[0]):>6} "
                        f"{str(r[1]):>12}"
                        f"{str(r[2]):>10}"
                        f"{str(r[3]):>10}"
                        f"{float(r[5] or 0):>9.2f}"
                        f"{float(r[6] or 0):>8.2f}"
                        f"{float(r[7] or 0):>8.2f}"
                        f"{g:>9.2f}"
                        f"{str(r[9]):>12}")
                except:
                    pass
            lines.append("="*W)
            lines.append(
                f"{'TOTAL':<60}{t_g:>9.2f}")
            print_text(
                "\n".join(lines),
                "Food Bill Report", parent)

        def do_excel():
            if not XL: return
            rows = [tv.item(i,"values")
                    for i in tv.get_children()]
            if not rows: return
            wb = Workbook()
            ws = wb.active
            ws.title = "Food Bill Report"
            ws.sheet_view.showGridLines = False
            _xl_title(ws,"FOOD BILL REPORT",10)
            _xl_hdrs(ws,2,
                ["Order#","Date","Table/Room",
                 "Type","Items",
                 "Sub ₹","CGST ₹","SGST ₹",
                 "Total ₹","Status"])
            for i,row in enumerate(rows,3):
                bg = "EBF5FB" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c = ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j==5 else "center")
            _xl_widths(ws,
                [8,12,12,10,30,9,9,9,10,10])
            save_excel(wb,"Food_Bill_Report")

        btn_bar(parent, load,
                do_print, do_excel)
        load()

    # ══════════════════════════════════════════
    #  4. ROOM SERVICE REPORT
    # ══════════════════════════════════════════
    def _rpt_room_service(self, parent):
        tk.Label(
            parent,
            text="🔄  Room Service Report",
            font=("Arial", 11, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=5, padx=12,
               pady=(8, 0))

        ff, v_from, v_to, _, _ = \
            filter_bar(parent)

        slbls = sum_bar(parent, {
            "recs":  "Records: 0",
            "total": "Total: ₹0",
        })

        cols   = ("id","date","room","guest",
                  "res","desc","amt",
                  "cgst","sgst","total","type")
        hdrs   = ("#","Date","Room","Guest",
                  "Res#","Description",
                  "Amt ₹","CGST ₹",
                  "SGST ₹","Total ₹","Type")
        widths = (50,100,70,140,
                  60,180,80,70,70,80,70)

        tf = tk.Frame(
            parent, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0, 4))

        tv = make_tree(tf, cols, hdrs, widths)
        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=tv.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=tv.xview)
        tv.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        tv.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                cur.execute("""
                    SELECT
                        fc.id,
                        fc.charge_date,
                        rm.room_number,
                        g.first_name||' '||
                            g.last_name,
                        r.id,
                        fc.description,
                        fc.amount,
                        fc.charge_type
                    FROM folio_charges fc
                    JOIN reservations r
                         ON r.id=
                            fc.reservation_id
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    WHERE fc.charge_type='F&B'
                      AND fc.charge_date
                          BETWEEN %s AND %s
                    ORDER BY fc.id DESC
                """, [v_from.get(),
                      v_to.get()])
                rows = cur.fetchall()
                cur.close(); conn.close()

                t_tot = 0
                for i, row in enumerate(rows):
                    amt  = float(row[6] or 0)
                    cgst = round(amt*0.025, 2)
                    sgst = round(amt*0.025, 2)
                    tot  = round(
                        amt+cgst+sgst, 2)
                    tag  = "alt" \
                        if i%2==0 else ""
                    tv.insert("", "end",
                        values=(
                            row[0],row[1],
                            row[2],row[3],
                            row[4],row[5],
                            f"{amt:.2f}",
                            f"{cgst:.2f}",
                            f"{sgst:.2f}",
                            f"{tot:.2f}",
                            row[7]),
                        tags=(tag,))
                    t_tot += tot

                slbls["recs"].config(
                    text=f"Records: {len(rows)}")
                slbls["total"].config(
                    text=f"Total: ₹{t_tot:,.2f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error", str(e))

        def do_print():
            rows = [tv.item(i,"values")
                    for i in tv.get_children()]
            if not rows: return
            W=88
            lines=self._hotel_header(W)
            lines.append(
                "ROOM SERVICE REPORT".center(W))
            lines.append(
                f"{v_from.get()} to "
                f"{v_to.get()}".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'#':>5} {'Date':>12}"
                f" {'Room':>6} {'Guest':<18}"
                f" {'Desc':<20}"
                f" {'Amt':>8} {'Total':>9}")
            lines.append("-"*W)
            t=0
            for r in rows:
                try:
                    tot=float(r[9] or 0)
                    t += tot
                    lines.append(
                        f"{str(r[0]):>5}"
                        f" {str(r[1]):>12}"
                        f" {str(r[2]):>6}"
                        f" {str(r[3])[:18]:<18}"
                        f" {str(r[5])[:20]:<20}"
                        f" {float(r[6] or 0):>8.2f}"
                        f" {tot:>9.2f}")
                except:
                    pass
            lines.append("="*W)
            lines.append(
                f"{'TOTAL':<68}{t:>9.2f}")
            print_text("\n".join(lines),
                "Room Service Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="Room Service Report"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                "ROOM SERVICE REPORT",11)
            _xl_hdrs(ws,2,
                ["#","Date","Room","Guest",
                 "Res#","Description",
                 "Amt ₹","CGST ₹","SGST ₹",
                 "Total ₹","Type"])
            for i,row in enumerate(rows,3):
                bg="EBF5FB" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j in (4,6)
                        else "center")
            _xl_widths(ws,
                [7,12,8,18,7,24,
                 9,9,9,10,9])
            save_excel(wb,"Room_Service_Report")

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  5. CHECK-OUT BILL REPORT
    # ══════════════════════════════════════════
    def _rpt_checkout(self, parent):
        tk.Label(
            parent,
            text="🧾  Check-Out Bill Report",
            font=("Arial", 11, "bold"),
            bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=5, padx=12,
               pady=(8, 0))

        ff, v_from, v_to, _, _ = \
            filter_bar(parent)

        slbls = sum_bar(parent, {
            "recs":  "Records: 0",
            "rent":  "Room: ₹0",
            "fb":    "F&B: ₹0",
            "cgst":  "CGST: ₹0",
            "sgst":  "SGST: ₹0",
            "grand": "Grand: ₹0",
        })

        cols   = ("id","guest","room","ci","co",
                  "nts","rent","fb","sub",
                  "cgst","sgst","grand")
        hdrs   = ("Res#","Guest","Room",
                  "Check-In","Check-Out","Nts",
                  "Rent ₹","F&B ₹","Sub ₹",
                  "CGST ₹","SGST ₹","Grand ₹")
        widths = (50,155,60,85,85,42,
                  80,80,82,72,72,85)

        tf = tk.Frame(
            parent, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        tf.pack(fill="both", expand=True,
                padx=12, pady=(0,4))

        tv = make_tree(tf,cols,hdrs,widths)
        vsb = ttk.Scrollbar(
            tf, orient="vertical",
            command=tv.yview)
        hsb = ttk.Scrollbar(
            tf, orient="horizontal",
            command=tv.xview)
        tv.configure(
            yscrollcommand=vsb.set,
            xscrollcommand=hsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        hsb.grid(row=1,column=0,sticky="ew")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                cur.execute("""
                    SELECT
                        r.id,
                        g.first_name||' '||
                            g.last_name,
                        rm.room_number,
                        r.check_in,r.check_out,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER),
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER)
                         *r.rate_per_night,
                        COALESCE((
                         SELECT SUM(fc.amount)
                         FROM folio_charges fc
                         WHERE fc.reservation_id
                               =r.id
                           AND fc.charge_type
                               ='F&B'),0)
                    FROM reservations r
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    WHERE r.status='CheckedOut'
                      AND r.check_out
                          BETWEEN %s AND %s
                    ORDER BY r.id DESC
                """, [v_from.get(),v_to.get()])
                rows=cur.fetchall()
                cur.close(); conn.close()

                tr=tf_=tc=ts=tg=0
                for i,row in enumerate(rows):
                    rent=float(row[6] or 0)
                    fb  =float(row[7] or 0)
                    sub =rent+fb
                    cgst=round(sub*0.06,2)
                    sgst=round(sub*0.06,2)
                    g   =round(sub+cgst+sgst,2)
                    tag ="alt" \
                        if i%2==0 else ""
                    tv.insert("","end",
                        values=(
                            row[0],row[1],
                            row[2],row[3],
                            row[4],row[5],
                            f"{rent:.2f}",
                            f"{fb:.2f}",
                            f"{sub:.2f}",
                            f"{cgst:.2f}",
                            f"{sgst:.2f}",
                            f"{g:.2f}"),
                        tags=(tag,))
                    tr  += rent
                    tf_ += fb
                    tc  += cgst
                    ts  += sgst
                    tg  += g

                slbls["recs"].config(
                    text=f"Records:{len(rows)}")
                slbls["rent"].config(
                    text=f"Room:₹{tr:,.0f}")
                slbls["fb"].config(
                    text=f"F&B:₹{tf_:,.0f}")
                slbls["cgst"].config(
                    text=f"CGST:₹{tc:,.0f}")
                slbls["sgst"].config(
                    text=f"SGST:₹{ts:,.0f}")
                slbls["grand"].config(
                    text=f"Grand:₹{tg:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=88
            lines=self._hotel_header(W)
            lines.append(
                "CHECK-OUT BILL REPORT".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'#':>5} {'Guest':<18}"
                f" {'Rm':>5}"
                f" {'CI':>11} {'CO':>11}"
                f" {'N':>3}"
                f" {'Rent':>8}"
                f" {'F&B':>7}"
                f" {'CGST':>7}"
                f" {'Total':>8}")
            lines.append("-"*W)
            tg=0
            for r in rows:
                try:
                    g=float(r[11] or 0)
                    tg+=g
                    lines.append(
                        f"{str(r[0]):>5}"
                        f" {str(r[1])[:18]:<18}"
                        f" {str(r[2]):>5}"
                        f" {str(r[3]):>11}"
                        f" {str(r[4]):>11}"
                        f" {str(r[5]):>3}"
                        f" {float(r[6] or 0):>8.2f}"
                        f" {float(r[7] or 0):>7.2f}"
                        f" {float(r[9] or 0):>7.2f}"
                        f" {g:>8.2f}")
                except: pass
            lines.append("="*W)
            lines.append(
                f"{'GRAND TOTAL':<69}{tg:>8.2f}")
            print_text("\n".join(lines),
                "Check-Out Bill Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="CheckOut Bill Report"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                "CHECK-OUT BILL REPORT",12)
            _xl_hdrs(ws,2,
                ["Res#","Guest","Room",
                 "Check-In","Check-Out","Nts",
                 "Rent ₹","F&B ₹","Sub ₹",
                 "CGST 6% ₹","SGST 6% ₹",
                 "Grand Total ₹"])
            for i,row in enumerate(rows,3):
                bg="EBF5FB" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j==2 else "center")
                gc=ws.cell(i,12)
                _xl_data(gc,bold=True,
                    color="1E8449",
                    bg="EAFAF1",
                    align="center")
            _xl_widths(ws,
                [7,18,8,12,12,6,10,9,
                 10,10,10,12])
            save_excel(wb,"CheckOut_Bill_Report")

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  6. GST / TAX REPORT
    # ══════════════════════════════════════════
    def _rpt_gst(self, parent):
        tk.Label(
            parent,"💹  GST / Tax Report",
            font=("Arial",11,"bold"),
            bg=CLR["hdr"],fg="white"
        ).pack(fill="x",ipady=5,padx=12,
               pady=(8,0))

        ff,v_from,v_to,_,_=filter_bar(parent)

        # GST rate inputs
        rf=tk.Frame(ff,bg=CLR["white"])
        rf.pack(side="left",padx=8)
        tk.Label(rf,text="CGST%:",
                 font=("Arial",9,"bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",padx=(8,2))
        v_cgst=tk.StringVar(value="6")
        tk.Entry(rf,textvariable=v_cgst,
                 font=("Arial",9),width=4,
                 bg=CLR["input"],
                 relief="solid",bd=1
                 ).pack(side="left",padx=2)
        tk.Label(rf,text="SGST%:",
                 font=("Arial",9,"bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",padx=(6,2))
        v_sgst=tk.StringVar(value="6")
        tk.Entry(rf,textvariable=v_sgst,
                 font=("Arial",9),width=4,
                 bg=CLR["input"],
                 relief="solid",bd=1
                 ).pack(side="left",padx=2)

        slbls=sum_bar(parent,{
            "recs":  "Records: 0",
            "tax":   "Taxable: ₹0",
            "cgst":  "CGST: ₹0",
            "sgst":  "SGST: ₹0",
            "grand": "Grand: ₹0",
        })

        cols  =("id","guest","room","type",
                "ci","co","nts",
                "taxable","cgst","sgst",
                "grand","source")
        hdrs  =("Res#","Guest","Room","Type",
                "Check-In","Check-Out","Nts",
                "Taxable ₹","CGST ₹",
                "SGST ₹","Total ₹","Source")
        widths=(50,150,58,88,
                82,82,42,
                85,72,72,82,72)

        tf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        tf.pack(fill="both",expand=True,
                padx=12,pady=(0,4))
        tv=make_tree(tf,cols,hdrs,widths)
        vsb=ttk.Scrollbar(tf,orient="vertical",
                          command=tv.yview)
        hsb=ttk.Scrollbar(tf,orient="horizontal",
                          command=tv.xview)
        tv.configure(yscrollcommand=vsb.set,
                     xscrollcommand=hsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        hsb.grid(row=1,column=0,sticky="ew")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            try:
                cgst_r=float(v_cgst.get() or 6)
                sgst_r=float(v_sgst.get() or 6)
            except:
                messagebox.showwarning(
                    "Input","GST % number likhein")
                return
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                cur.execute("""
                    SELECT r.id,
                        g.first_name||' '||
                            g.last_name,
                        rm.room_number,
                        COALESCE(rt.type_name,''),
                        r.check_in,r.check_out,
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER),
                        CAST(JULIANDAY(r.check_out)
                         -JULIANDAY(r.check_in)
                         AS INTEGER)
                         *r.rate_per_night,
                        'Room Rent'
                    FROM reservations r
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    LEFT JOIN room_types rt
                         ON rt.id=rm.type_id
                    WHERE r.status IN
                          ('CheckedIn',
                           'CheckedOut')
                      AND r.check_in
                          BETWEEN %s AND %s
                    UNION ALL
                    SELECT
                        fc.reservation_id,
                        g.first_name||' '||
                            g.last_name,
                        rm.room_number,
                        fc.charge_type,
                        fc.charge_date,
                        fc.charge_date,
                        0,
                        fc.amount,
                        'F&B Charge'
                    FROM folio_charges fc
                    JOIN reservations r
                         ON r.id=
                            fc.reservation_id
                    JOIN guests g
                         ON g.id=r.guest_id
                    JOIN rooms rm
                         ON rm.id=r.room_id
                    WHERE fc.charge_type='F&B'
                      AND fc.charge_date
                          BETWEEN %s AND %s
                    ORDER BY 1 DESC
                """, [v_from.get(),v_to.get(),
                      v_from.get(),v_to.get()])
                rows=cur.fetchall()
                cur.close(); conn.close()

                tt=tc=ts=tg=0
                for i,row in enumerate(rows):
                    t=float(row[7] or 0)
                    c=round(t*cgst_r/100,2)
                    s=round(t*sgst_r/100,2)
                    g=round(t+c+s,2)
                    tag="alt" if i%2==0 else ""
                    tv.insert("","end",
                        values=(
                            row[0],row[1],
                            row[2],row[3],
                            row[4],row[5],
                            row[6],
                            f"{t:.2f}",
                            f"{c:.2f}",
                            f"{s:.2f}",
                            f"{g:.2f}",
                            row[8]),
                        tags=(tag,))
                    tt+=t; tc+=c
                    ts+=s; tg+=g

                slbls["recs"].config(
                    text=f"Records:{len(rows)}")
                slbls["tax"].config(
                    text=f"Taxable:₹{tt:,.0f}")
                slbls["cgst"].config(
                    text=f"CGST:₹{tc:,.0f}")
                slbls["sgst"].config(
                    text=f"SGST:₹{ts:,.0f}")
                slbls["grand"].config(
                    text=f"Grand:₹{tg:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=88
            lines=self._hotel_header(W)
            lines.append(
                "GST / TAX REPORT".center(W))
            lines.append(
                f"CGST: {v_cgst.get()}%  "
                f"SGST: {v_sgst.get()}%"
                .center(W))
            lines.append("-"*W)
            lines.append(
                f"{'#':>5} {'Guest':<18}"
                f" {'Room':>6}"
                f" {'Taxable':>10}"
                f" {'CGST':>9}"
                f" {'SGST':>9}"
                f" {'Total':>10}"
                f" {'Source':>10}")
            lines.append("-"*W)
            tg=0
            for r in rows:
                try:
                    g=float(r[10] or 0)
                    tg+=g
                    lines.append(
                        f"{str(r[0]):>5}"
                        f" {str(r[1])[:18]:<18}"
                        f" {str(r[2]):>6}"
                        f" {float(r[7] or 0):>10.2f}"
                        f" {float(r[8] or 0):>9.2f}"
                        f" {float(r[9] or 0):>9.2f}"
                        f" {g:>10.2f}"
                        f" {str(r[11]):>10}")
                except: pass
            lines.append("="*W)
            lines.append(
                f"{'TOTAL':<65}{tg:>10.2f}")
            print_text("\n".join(lines),
                "GST Tax Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="GST Tax Report"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                f"GST TAX REPORT  "
                f"CGST:{v_cgst.get()}%  "
                f"SGST:{v_sgst.get()}%",12)
            _xl_hdrs(ws,2,
                ["Res#","Guest","Room","Type",
                 "Check-In","Check-Out","Nts",
                 "Taxable ₹","CGST ₹",
                 "SGST ₹","Total ₹","Source"])
            for i,row in enumerate(rows,3):
                bg="FEF9E7" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j==2 else "center")
            _xl_widths(ws,
                [7,18,8,12,12,12,6,
                 10,9,9,10,10])
            save_excel(wb,"GST_Tax_Report")

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  7. GUEST REPORT
    # ══════════════════════════════════════════
    def _rpt_guest(self, parent):
        tk.Label(
            parent,"👥  Guest Report",
            font=("Arial",11,"bold"),
            bg=CLR["hdr"],fg="white"
        ).pack(fill="x",ipady=5,padx=12,
               pady=(8,0))

        sf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        sf.pack(fill="x",padx=12,pady=(8,4))
        tk.Label(sf,text="Search:",
                 font=("Arial",9,"bold"),
                 bg=CLR["white"],
                 fg=CLR["dark"]
                 ).pack(side="left",padx=10,pady=7)
        v_s=tk.StringVar()
        se=tk.Entry(sf,textvariable=v_s,
                    font=("Arial",10),width=22,
                    bg=CLR["input"],
                    relief="solid",bd=1)
        se.pack(side="left",padx=5,ipady=3)
        se.bind("<Return>",lambda e:load())
        tk.Button(sf,text="Search",
                  font=("Arial",9),
                  bg=CLR["accent"],fg="white",
                  relief="flat",cursor="hand2",
                  padx=10,pady=4,
                  command=load if True else None
                  ).pack(side="left",padx=4)

        slbls=sum_bar(parent,{
            "total":"Total Guests: 0",
            "stays":"Total Stays: 0",
        })

        cols  =("id","name","mobile","email",
                "company","id_type","id_no",
                "nation","stays","last_visit")
        hdrs  =("ID","Name","Mobile","Email",
                "Company","ID Type","ID No",
                "Nationality","Stays",
                "Last Visit")
        widths=(50,160,110,160,
                120,90,110,90,55,100)

        tf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        tf.pack(fill="both",expand=True,
                padx=12,pady=(0,4))
        tv=make_tree(tf,cols,hdrs,widths)
        vsb=ttk.Scrollbar(tf,orient="vertical",
                          command=tv.yview)
        hsb=ttk.Scrollbar(tf,orient="horizontal",
                          command=tv.xview)
        tv.configure(yscrollcommand=vsb.set,
                     xscrollcommand=hsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        hsb.grid(row=1,column=0,sticky="ew")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                sql="""
                    SELECT
                        g.id,
                        g.first_name||' '||
                            g.last_name,
                        g.mobile,g.email,
                        COALESCE(g.company,''),
                        COALESCE(g.id_type,''),
                        COALESCE(g.id_number,''),
                        COALESCE(g.nationality,''),
                        COUNT(r.id),
                        MAX(r.check_in)
                    FROM guests g
                    LEFT JOIN reservations r
                         ON r.guest_id=g.id
                """
                params=[]
                s=v_s.get().strip()
                if s:
                    sql+=(
                        " WHERE LOWER(g.first_name"
                        "||' '||g.last_name)"
                        " LIKE %s"
                        " OR g.mobile LIKE %s"
                        " OR g.company LIKE %s")
                    sq=f"%{s.lower()}%"
                    params=[sq,sq,sq]
                sql+=(" GROUP BY g.id"
                      " ORDER BY g.id DESC")
                cur.execute(sql,params)
                rows=cur.fetchall()
                cur.close(); conn.close()

                tot_stays=0
                for i,row in enumerate(rows):
                    tag="alt" if i%2==0 else ""
                    tv.insert("","end",
                              values=row,
                              tags=(tag,))
                    tot_stays+=int(row[8] or 0)

                slbls["total"].config(
                    text=f"Total: {len(rows)}")
                slbls["stays"].config(
                    text=f"Stays: {tot_stays}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=88
            lines=self._hotel_header(W)
            lines.append(
                "GUEST REPORT".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'ID':>5} {'Name':<20}"
                f" {'Mobile':>13}"
                f" {'Company':<18}"
                f" {'Stays':>6}"
                f" {'Last Visit':>12}")
            lines.append("-"*W)
            for r in rows:
                try:
                    lines.append(
                        f"{str(r[0]):>5}"
                        f" {str(r[1])[:20]:<20}"
                        f" {str(r[2]):>13}"
                        f" {str(r[4])[:18]:<18}"
                        f" {str(r[8]):>6}"
                        f" {str(r[9] or ''):>12}")
                except: pass
            lines.append("="*W)
            print_text("\n".join(lines),
                "Guest Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="Guest Report"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,"GUEST REPORT",10)
            _xl_hdrs(ws,2,
                ["ID","Name","Mobile","Email",
                 "Company","ID Type","ID No",
                 "Nationality","Stays",
                 "Last Visit"])
            for i,row in enumerate(rows,3):
                bg="EBF5FB" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j in (2,4,5) else
                        "center")
            _xl_widths(ws,
                [7,20,13,22,16,10,14,
                 12,7,12])
            save_excel(wb,"Guest_Report")

        # Fix: rebind load after def
        sf.winfo_children()[2].config(
            command=load)
        se.bind("<Return>",lambda e: load())

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  8. DAILY REVENUE
    # ══════════════════════════════════════════
    def _rpt_daily(self, parent):
        tk.Label(
            parent,"📊  Daily Revenue Report",
            font=("Arial",11,"bold"),
            bg=CLR["hdr"],fg="white"
        ).pack(fill="x",ipady=5,padx=12,
               pady=(8,0))

        ff,v_from,v_to,_,_=filter_bar(parent)

        slbls=sum_bar(parent,{
            "days":  "Days: 0",
            "room":  "Room Rev: ₹0",
            "fb":    "F&B Rev: ₹0",
            "grand": "Grand: ₹0",
        })

        cols  =("date","occ","rooms",
                "occ_pct","room_rev",
                "fb_rev","total")
        hdrs  =("Date","Occupied",
                "Total Rooms","Occupancy %",
                "Room Rev ₹","F&B Rev ₹",
                "Total ₹")
        widths=(110,90,100,110,110,100,110)

        tf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        tf.pack(fill="both",expand=True,
                padx=12,pady=(0,4))
        tv=make_tree(tf,cols,hdrs,widths)
        vsb=ttk.Scrollbar(tf,orient="vertical",
                          command=tv.yview)
        tv.configure(yscrollcommand=vsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                cur.execute(
                    "SELECT COUNT(*) FROM rooms")
                total_rooms=cur.fetchone()[0]

                cur.execute("""
                    SELECT
                        r.check_in,
                        COUNT(DISTINCT r.id),
                        SUM(CAST(
                            JULIANDAY(r.check_out)
                            -JULIANDAY(r.check_in)
                            AS INTEGER)
                            *r.rate_per_night),
                        COALESCE((
                         SELECT SUM(o.total_amount)
                         FROM fb_orders o
                         WHERE DATE(o.order_date)
                               =r.check_in),0)
                    FROM reservations r
                    WHERE r.check_in
                          BETWEEN %s AND %s
                      AND r.status IN
                          ('CheckedIn',
                           'CheckedOut')
                    GROUP BY r.check_in
                    ORDER BY r.check_in DESC
                """, [v_from.get(),v_to.get()])
                rows=cur.fetchall()
                cur.close(); conn.close()

                tr=tf_=tg=0
                for i,row in enumerate(rows):
                    occ=int(row[1] or 0)
                    rr =float(row[2] or 0)
                    fb =float(row[3] or 0)
                    tot=rr+fb
                    pct=round(
                        occ/total_rooms*100
                        if total_rooms>0 else 0,1)
                    tag="alt" if i%2==0 else ""
                    tv.insert("","end",
                        values=(
                            str(row[0]),
                            occ,total_rooms,
                            f"{pct}%",
                            f"{rr:,.2f}",
                            f"{fb:,.2f}",
                            f"{tot:,.2f}"),
                        tags=(tag,))
                    tr+=rr; tf_+=fb; tg+=tot

                slbls["days"].config(
                    text=f"Days:{len(rows)}")
                slbls["room"].config(
                    text=f"Room:₹{tr:,.0f}")
                slbls["fb"].config(
                    text=f"F&B:₹{tf_:,.0f}")
                slbls["grand"].config(
                    text=f"Grand:₹{tg:,.0f}")

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=72
            lines=self._hotel_header(W)
            lines.append(
                "DAILY REVENUE REPORT".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'Date':<14}"
                f"{'Occ':>6}"
                f"{'Occ%':>8}"
                f"{'Room Rev':>12}"
                f"{'F&B Rev':>10}"
                f"{'Total':>11}")
            lines.append("-"*W)
            tg=0
            for r in rows:
                try:
                    t=float(
                        str(r[6]).replace(",","")
                        or 0)
                    tg+=t
                    lines.append(
                        f"{str(r[0]):<14}"
                        f"{str(r[1]):>6}"
                        f"{str(r[3]):>8}"
                        f"{str(r[4]):>12}"
                        f"{str(r[5]):>10}"
                        f"{t:>11.2f}")
                except: pass
            lines.append("="*W)
            lines.append(
                f"{'TOTAL':<46}{tg:>11.2f}")
            print_text("\n".join(lines),
                "Daily Revenue Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="Daily Revenue"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                "DAILY REVENUE REPORT",7)
            _xl_hdrs(ws,2,
                ["Date","Occupied",
                 "Total Rooms","Occupancy %",
                 "Room Revenue ₹",
                 "F&B Revenue ₹",
                 "Total Revenue ₹"])
            for i,row in enumerate(rows,3):
                bg="EBF5FB" if i%2==0 else None
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="center")
                tc=ws.cell(i,7)
                _xl_data(tc,bold=True,
                    color="1E8449",
                    bg="EAFAF1",
                    align="center")
            _xl_widths(ws,
                [14,12,13,14,16,14,16])
            save_excel(wb,"Daily_Revenue_Report")

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  9. OCCUPANCY REPORT
    # ══════════════════════════════════════════
    def _rpt_occupancy(self, parent):
        tk.Label(
            parent,"🏠  Occupancy Report",
            font=("Arial",11,"bold"),
            bg=CLR["hdr"],fg="white"
        ).pack(fill="x",ipady=5,padx=12,
               pady=(8,0))

        ff,v_from,v_to,_,_=filter_bar(parent)

        slbls=sum_bar(parent,{
            "total": "Total Rooms: 0",
            "occ":   "Occupied: 0",
            "avail": "Available: 0",
            "pct":   "Occupancy: 0%",
        })

        cols  =("room","type","floor",
                "status","guest","ci","co","nts")
        hdrs  =("Room","Type","Floor",
                "Status","Current Guest",
                "Check-In","Check-Out","Nights")
        widths=(70,110,60,90,160,90,90,60)

        tf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        tf.pack(fill="both",expand=True,
                padx=12,pady=(0,4))
        tv=make_tree(tf,cols,hdrs,widths)
        vsb=ttk.Scrollbar(tf,orient="vertical",
                          command=tv.yview)
        tv.configure(yscrollcommand=vsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                cur.execute("""
                    SELECT
                        rm.room_number,
                        COALESCE(rt.type_name,''),
                        rm.floor,
                        rm.status,
                        COALESCE(
                         g.first_name||' '||
                             g.last_name,''),
                        COALESCE(
                         CAST(r.check_in AS TEXT),
                         ''),
                        COALESCE(
                         CAST(r.check_out AS TEXT),
                         ''),
                        COALESCE(
                         CAST(JULIANDAY(r.check_out)
                          -JULIANDAY(r.check_in)
                          AS INTEGER),0)
                    FROM rooms rm
                    LEFT JOIN room_types rt
                         ON rt.id=rm.type_id
                    LEFT JOIN reservations r
                         ON r.room_id=rm.id
                         AND r.status='CheckedIn'
                    LEFT JOIN guests g
                         ON g.id=r.guest_id
                    ORDER BY rm.room_number
                """)
                rows=cur.fetchall()
                cur.close(); conn.close()

                occ=avail=0
                for i,row in enumerate(rows):
                    st=row[3]
                    tag=(
                        "green"
                        if st=="Available"
                        else "red"
                        if st=="Occupied"
                        else "yellow"
                        if st in
                           ("Dirty","Maintenance")
                        else "alt"
                        if i%2==0 else "")
                    tv.insert("","end",
                              values=row,
                              tags=(tag,))
                    if st=="Occupied": occ+=1
                    if st=="Available": avail+=1

                tot=len(rows)
                pct=round(occ/tot*100
                    if tot>0 else 0,1)
                slbls["total"].config(
                    text=f"Total: {tot}")
                slbls["occ"].config(
                    text=f"Occupied: {occ}")
                slbls["avail"].config(
                    text=f"Available: {avail}")
                slbls["pct"].config(
                    text=f"Occupancy: {pct}%")

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=78
            lines=self._hotel_header(W)
            lines.append(
                "OCCUPANCY REPORT".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'Room':>6} {'Type':<14}"
                f" {'Floor':>5}"
                f" {'Status':<12}"
                f" {'Guest':<20}"
                f" {'CI':>10} {'CO':>10}")
            lines.append("-"*W)
            for r in rows:
                try:
                    lines.append(
                        f"{str(r[0]):>6}"
                        f" {str(r[1])[:14]:<14}"
                        f" {str(r[2]):>5}"
                        f" {str(r[3]):<12}"
                        f" {str(r[4])[:20]:<20}"
                        f" {str(r[5]):>10}"
                        f" {str(r[6]):>10}")
                except: pass
            lines.append("="*W)
            print_text("\n".join(lines),
                "Occupancy Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="Occupancy Report"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                "OCCUPANCY REPORT",8)
            _xl_hdrs(ws,2,
                ["Room","Type","Floor",
                 "Status","Current Guest",
                 "Check-In","Check-Out",
                 "Nights"])
            for i,row in enumerate(rows,3):
                st=str(row[3])
                bg=(
                    "EAFAF1" if st=="Available"
                    else "FDEDEC"
                    if st=="Occupied"
                    else "FEF9E7"
                    if st in
                       ("Dirty","Maintenance")
                    else "EBF5FB"
                    if i%2==0 else None)
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j==5 else "center")
            _xl_widths(ws,
                [9,14,8,12,20,12,12,8])
            save_excel(wb,"Occupancy_Report")

        btn_bar(parent,load,do_print,do_excel)
        load()

    # ══════════════════════════════════════════
    #  10. PENDING KOT
    # ══════════════════════════════════════════
    def _rpt_pending_kot(self, parent):
        tk.Label(
            parent,"⏳  Pending KOT Report",
            font=("Arial",11,"bold"),
            bg=CLR["hdr"],fg="white"
        ).pack(fill="x",ipady=5,padx=12,
               pady=(8,0))

        slbls=sum_bar(parent,{
            "pend":  "Pending: 0",
            "served":"Served: 0",
            "amt":   "Total Amt: ₹0",
        })

        cols  =("id","time","table","type",
                "items","amount","status")
        hdrs  =("Order#","Time",
                "Table/Room","Type",
                "Items","Amount ₹","Status")
        widths=(65,110,100,80,280,85,85)

        tf=tk.Frame(parent,bg=CLR["white"],
                    highlightbackground=CLR["border"],
                    highlightthickness=1)
        tf.pack(fill="both",expand=True,
                padx=12,pady=(0,4))
        tv=make_tree(tf,cols,hdrs,widths)
        vsb=ttk.Scrollbar(tf,orient="vertical",
                          command=tv.yview)
        hsb=ttk.Scrollbar(tf,orient="horizontal",
                          command=tv.xview)
        tv.configure(yscrollcommand=vsb.set,
                     xscrollcommand=hsb.set)
        tv.grid(row=0,column=0,sticky="nsew")
        vsb.grid(row=0,column=1,sticky="ns")
        hsb.grid(row=1,column=0,sticky="ew")
        tf.rowconfigure(0,weight=1)
        tf.columnconfigure(0,weight=1)

        def load():
            for r in tv.get_children():
                tv.delete(r)
            conn=self.get_conn()
            if not conn: return
            try:
                cur=conn.cursor()
                cur.execute("""
                    SELECT
                        o.id,
                        o.order_date,
                        COALESCE(o.table_no,
                         'Room-'||
                         CAST(o.room_id AS TEXT),
                         'T/A'),
                        o.order_type,
                        GROUP_CONCAT(
                            mi.item_name||
                            ' x'||
                            CAST(oi.quantity
                                 AS TEXT),
                            ', '),
                        o.total_amount,
                        o.status
                    FROM fb_orders o
                    LEFT JOIN fb_order_items oi
                         ON oi.order_id=o.id
                    LEFT JOIN menu_items mi
                         ON mi.id=oi.item_id
                    WHERE o.status IN
                          ('Pending','Served')
                      AND o.posted_to_folio=0
                    GROUP BY o.id
                    ORDER BY o.order_date
                """)
                rows=cur.fetchall()
                cur.close(); conn.close()

                pend=serv=amt=0
                for i,row in enumerate(rows):
                    st=row[6]
                    tag=(
                        "yellow"
                        if st=="Pending"
                        else "green")
                    tv.insert("","end",
                              values=row,
                              tags=(tag,))
                    if st=="Pending": pend+=1
                    else: serv+=1
                    try:
                        amt+=float(row[5] or 0)
                    except: pass

                slbls["pend"].config(
                    text=f"⏳ Pending: {pend}")
                slbls["served"].config(
                    text=f"✅ Served: {serv}")
                slbls["amt"].config(
                    text=f"Total: ₹{amt:,.0f}")

                if not rows:
                    tv.insert("","end",
                        values=("","","",
                            "","✅ Koi pending "
                            "KOT nahi!","",""))

            except Exception as e:
                messagebox.showerror(
                    "DB Error",str(e))

        def do_print():
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            W=80
            lines=self._hotel_header(W)
            lines.append(
                "PENDING KOT REPORT".center(W))
            lines.append(
                f"Date: {date.today()}".center(W))
            lines.append("-"*W)
            lines.append(
                f"{'Ord#':>6} {'Time':<18}"
                f" {'Table':<12}"
                f" {'Items':<25}"
                f" {'Amt':>8}"
                f" {'Status':>8}")
            lines.append("-"*W)
            for r in rows:
                try:
                    items=str(r[4] or '')[:24]
                    lines.append(
                        f"{str(r[0]):>6}"
                        f" {str(r[1])[:18]:<18}"
                        f" {str(r[2])[:12]:<12}"
                        f" {items:<25}"
                        f" {float(r[5] or 0):>8.2f}"
                        f" {str(r[6]):>8}")
                except: pass
            lines.append("="*W)
            print_text("\n".join(lines),
                "Pending KOT Report",parent)

        def do_excel():
            if not XL: return
            rows=[tv.item(i,"values")
                  for i in tv.get_children()]
            if not rows: return
            wb=Workbook()
            ws=wb.active
            ws.title="Pending KOT"
            ws.sheet_view.showGridLines=False
            _xl_title(ws,
                f"PENDING KOT REPORT — "
                f"{date.today()}",7)
            _xl_hdrs(ws,2,
                ["Order#","Time","Table/Room",
                 "Type","Items",
                 "Amount ₹","Status"])
            for i,row in enumerate(rows,3):
                st=str(row[6])
                bg=(
                    "FEF9E7"
                    if st=="Pending"
                    else "EAFAF1"
                    if st=="Served"
                    else "EBF5FB"
                    if i%2==0 else None)
                for j,val in enumerate(row,1):
                    c=ws.cell(i,j,
                        val if val else "")
                    _xl_data(c,bg=bg,
                        align="left"
                        if j==5 else "center")
            _xl_widths(ws,
                [8,18,14,10,40,10,10])
            save_excel(wb,"Pending_KOT_Report")

        btn_bar(parent,load,do_print,do_excel,
                extra=[("🔄 Refresh",
                        load,CLR["accent"])])
        load()
