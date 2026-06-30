"""
Ledger Inquiry System — Professional Ledger-wise Details with Drill-Down Navigation.

Features:
1. Ledger List: Display all ledgers with complete ledger-wise details
   - Ledger Name, Group Name, Opening Balance, Debit Total, Credit Total, Closing Balance

2. Ledger Detail: When a ledger is opened, show all transactions posted to that ledger
   - Columns: Date | Voucher Type | Voucher No | Particulars | Debit | Credit | Balance

3. Drill Down Navigation: Click a transaction to open the original source document
   - F&B Bill → Open Food Bill screen with bill loaded
   - Room Bill → Open Room Billing/Folio with folio loaded
   - Collection → Open Collection record
   - Journal → Open Journal entry

4. Reverse Drill Down: Trace complete accounting flow backward through source documents
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date

from database import get_conn
from database.fb_db import init_fb_db
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    """Entry point for Ledger module."""
    # Ensure database migrations are applied
    init_fb_db()
    
    for w in parent.winfo_children():
        w.destroy()
    LedgerFrame(parent, current_user, get_conn_fn or get_conn)


class LedgerFrame:
    """Main Ledger Inquiry Frame with three-part UI."""

    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        """Build three-part UI: Header, Ledger List, Ledger Detail."""
        # ═══════════════════════════════════════════════════════════
        #  HEADER
        # ═══════════════════════════════════════════════════════════
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(
            hdr, text="📊  Ledger Inquiry", font=("Segoe UI", 13, "bold"),
            bg=CLR["header_bg"], fg=CLR["white"]
        ).pack(side="left", padx=16, pady=10)

        # ═══════════════════════════════════════════════════════════
        #  FILTER & ACTIONS BAR
        # ═══════════════════════════════════════════════════════════
        fb = tk.Frame(self.parent, bg=CLR["white"],
                      highlightbackground=CLR["border"], highlightthickness=1)
        fb.pack(fill="x", padx=12, pady=10)

        tk.Label(fb, text="Filter by Account Type:", font=("Segoe UI", 9, "bold"),
                 bg=CLR["white"]).pack(side="left", padx=10, pady=8)

        self.type_var = tk.StringVar(value="All")
        for acc_type in ["All", "Asset", "Liability", "Equity", "Income", "Expense"]:
            tk.Radiobutton(
                fb, text=acc_type, variable=self.type_var, value=acc_type,
                font=("Segoe UI", 9), bg=CLR["white"],
                command=self._load_ledgers
            ).pack(side="left", padx=8)

        tk.Button(fb, text="🔄 Refresh", bg=CLR["accent"], fg="white", relief="flat",
                  command=self._load_ledgers).pack(side="right", padx=10, pady=8)

        # ═══════════════════════════════════════════════════════════
        #  MAIN CONTENT: PANED WINDOW (LEFT: Ledger List, RIGHT: Detail)
        # ═══════════════════════════════════════════════════════════
        paned = tk.PanedWindow(self.parent, orient="horizontal",
                               bg=CLR["white"], sashwidth=6)
        paned.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        # ───────────────────────────────────────────────────────────
        #  LEFT PANEL: LEDGER LIST
        # ───────────────────────────────────────────────────────────
        left = tk.Frame(paned, bg=CLR["white"],
                        highlightbackground=CLR["border"], highlightthickness=1)
        paned.add(left, minsize=350)

        tk.Label(left, text="  Ledger Accounts", font=("Segoe UI", 9, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(fill="x", ipady=4)

        # Ledger Treeview
        cols = ("code", "name", "type", "debit", "credit", "balance")
        hdrs = ("Code", "Ledger Name", "Type", "Debit ₹", "Credit ₹", "Balance ₹")
        widths = (60, 140, 80, 80, 80, 80)

        lf = tk.Frame(left, bg=CLR["white"])
        lf.pack(fill="both", expand=True, padx=4, pady=4)

        # Style the Treeviews for a professional accounting look
        style = ttk.Style()
        try:
            style.configure("Ledger.Treeview", font=("Segoe UI", 10), rowheight=22, background=CLR["white"], fieldbackground=CLR["white"])
            style.configure("Ledger.Treeview.Heading", font=("Segoe UI", 10, "bold"), background=CLR["header_bg"], foreground=CLR["white"]) 
            style.map("Ledger.Treeview.Heading", background=[('active', CLR['accent'])])
        except Exception:
            pass

        self.ledger_tree = ttk.Treeview(lf, columns=cols, show="headings", height=20, style="Ledger.Treeview")
        for c, h, w in zip(cols, hdrs, widths):
            self.ledger_tree.heading(c, text=h)
            self.ledger_tree.column(c, width=w, anchor="center" if c != "name" else "w")

        vsb = ttk.Scrollbar(lf, orient="vertical", command=self.ledger_tree.yview)
        self.ledger_tree.configure(yscrollcommand=vsb.set)
        self.ledger_tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.ledger_tree.bind("<<TreeviewSelect>>", self._on_ledger_select)
        # Alternating row colors and simple tag styles
        try:
            self.ledger_tree.tag_configure('odd', background=CLR['white'])
            self.ledger_tree.tag_configure('even', background=CLR['alt'])
            self.ledger_tree.tag_configure('amount_positive', foreground=CLR['dark'])
            self.ledger_tree.tag_configure('amount_negative', foreground=CLR['red'])
        except Exception:
            pass

        # ───────────────────────────────────────────────────────────
        #  RIGHT PANEL: LEDGER DETAIL (TRANSACTIONS)
        # ───────────────────────────────────────────────────────────
        right = tk.Frame(paned, bg=CLR["white"],
                         highlightbackground=CLR["border"], highlightthickness=1)
        paned.add(right, minsize=500)

        tk.Label(right, text="  Ledger Transactions", font=("Segoe UI", 9, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(fill="x", ipady=4)

        # Transaction Treeview
        tcols = ("date", "vtype", "vno", "particulars", "debit", "credit", "balance")
        thdrs = ("Date", "Voucher Type", "Voucher No", "Particulars", "Debit ₹", "Credit ₹", "Balance ₹")
        twidths = (90, 100, 90, 200, 80, 80, 100)

        tf = tk.Frame(right, bg=CLR["white"])
        tf.pack(fill="both", expand=True, padx=4, pady=4)

        self.trans_tree = ttk.Treeview(tf, columns=tcols, show="headings", height=20, style="Ledger.Treeview")
        for c, h, w in zip(tcols, thdrs, twidths):
            self.trans_tree.heading(c, text=h)
            self.trans_tree.column(c, width=w, anchor="center" if c not in ("particulars", "vtype") else "w")

        vsb2 = ttk.Scrollbar(tf, orient="vertical", command=self.trans_tree.yview)
        self.trans_tree.configure(yscrollcommand=vsb2.set)
        self.trans_tree.pack(side="left", fill="both", expand=True)
        vsb2.pack(side="right", fill="y")
        self.trans_tree.bind("<Double-1>", self._on_transaction_double_click)
        try:
            self.trans_tree.tag_configure('debit', foreground=CLR['green'])
            self.trans_tree.tag_configure('credit', foreground=CLR['blue'])
            self.trans_tree.tag_configure('negative', foreground=CLR['red'])
            self.trans_tree.tag_configure('alt', background=CLR['alt'])
        except Exception:
            pass

        # Info label
        self.info_lbl = tk.Label(right, text="(Select a ledger to view transactions)",
                                 font=("Segoe UI", 9), bg=CLR["white"], fg=CLR["muted"])
        self.info_lbl.pack(anchor="w", padx=4, pady=4)

        # Totals bar
        totals_frame = tk.Frame(right, bg=CLR['white'])
        totals_frame.pack(fill='x', padx=6, pady=(0,8))
        self.totals_lbl = tk.Label(totals_frame, text="Debits: ₹0.00   Credits: ₹0.00   Balance: ₹0.00",
                       font=("Segoe UI", 10, "bold"), bg=CLR['white'], fg=CLR['text'])
        self.totals_lbl.pack(anchor='e', padx=6)

        # ═══════════════════════════════════════════════════════════
        #  INITIALIZATION
        # ═══════════════════════════════════════════════════════════
        self._current_account_id = None
        self._current_account_name = None
        self._load_ledgers()

    def _load_ledgers(self):
        """Load all ledger accounts with balances."""
        for i in self.ledger_tree.get_children():
            self.ledger_tree.delete(i)

        conn = self.get_conn()
        if not conn:
            messagebox.showerror("Error", "Database connection failed.")
            return

        try:
            cur = conn.cursor()
            acc_type = self.type_var.get()

            # Query: Get all accounts with their debit/credit totals
            if acc_type == "All":
                cur.execute("""
                    SELECT c.id, c.code, c.name, c.type,
                           COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) as total_debit,
                           COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as total_credit
                    FROM coa c
                    LEFT JOIN journal_lines jl ON c.id = jl.account_id
                    WHERE c.is_active = 1
                    GROUP BY c.id, c.code, c.name, c.type
                    ORDER BY c.code
                """)
            else:
                cur.execute("""
                    SELECT c.id, c.code, c.name, c.type,
                           COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) as total_debit,
                           COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as total_credit
                    FROM coa c
                    LEFT JOIN journal_lines jl ON c.id = jl.account_id
                    WHERE c.type = ? AND c.is_active = 1
                    GROUP BY c.id, c.code, c.name, c.type
                    ORDER BY c.code
                """, (acc_type,))

            rows = cur.fetchall()
            for idx, row in enumerate(rows):
                acc_id, code, name, acc_type_val, debit, credit = row
                balance = debit - credit
                balance_str = f"₹{abs(balance):.2f}"
                if balance < 0:
                    balance_str = f"(₹{abs(balance):.2f})"

                tag = 'odd' if idx % 2 == 0 else 'even'
                self.ledger_tree.insert("", "end", values=(
                    code, name, acc_type_val,
                    f"₹{debit:.2f}", f"₹{credit:.2f}", balance_str
                ), tags=(tag, acc_id))

            cur.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load ledgers: {e}")
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _on_ledger_select(self, event):
        """Handle ledger selection to load transactions."""
        sel = self.ledger_tree.selection()
        if not sel:
            return

        # Get account ID from tree tag
        item = self.ledger_tree.item(sel[0])
        tags = item.get("tags", [])
        if not tags:
            return

        # Tags may include an alternation tag (e.g. 'odd'/'even') before account id.
        # Find the first tag that can be parsed as int and use it as account id.
        acc_id = None
        for t in tags:
            try:
                acc_id = int(t)
                break
            except Exception:
                continue
        if acc_id is None:
            # As a fallback, try to parse from values: code column may be present
            try:
                acc_id = int(item.get('values', [None, None])[0])
            except Exception:
                return

        self._current_account_id = int(acc_id)
        self._current_account_name = item["values"][1]

        self._load_transactions()

    def _load_transactions(self):
        """Load all transactions posted to the selected ledger account."""
        for i in self.trans_tree.get_children():
            self.trans_tree.delete(i)

        if not self._current_account_id:
            self.info_lbl.config(text="(Select a ledger to view transactions)")
            return

        conn = self.get_conn()
        if not conn:
            messagebox.showerror("Error", "Database connection failed.")
            return

        try:
            cur = conn.cursor()

            # Query: Get all journal entries with lines for this account
            # Try to include new tracking columns; fall back if they don't exist
            try:
                cur.execute("""
                    SELECT je.id as entry_id, je.entry_date,
                           COALESCE(je.voucher_type, je.ref_type, 'Journal') as vtype,
                           COALESCE(je.voucher_no, 'J-' || je.id) as vno,
                           je.narration,
                           jl.debit, jl.credit,
                           COALESCE(je.source_module, '') as source_module,
                           COALESCE(je.source_id, 0) as source_id
                    FROM journal_entries je
                    JOIN journal_lines jl ON je.id = jl.entry_id
                    WHERE jl.account_id = ?
                    ORDER BY je.entry_date, je.id
                """, (self._current_account_id,))
                rows = cur.fetchall()
            except Exception as query_err:
                # Fallback query if new columns don't exist
                cur.execute("""
                    SELECT je.id as entry_id, je.entry_date,
                           COALESCE(je.ref_type, 'Journal') as vtype,
                           'J-' || je.id as vno,
                           je.narration,
                           jl.debit, jl.credit,
                           '' as source_module,
                           0 as source_id
                    FROM journal_entries je
                    JOIN journal_lines jl ON je.id = jl.entry_id
                    WHERE jl.account_id = ?
                    ORDER BY je.entry_date, je.id
                """, (self._current_account_id,))
                rows = cur.fetchall()

            if not rows:
                self.info_lbl.config(text="(No transactions for this ledger)")
                cur.close()
                conn.close()
                return

            total_debit = 0.0
            total_credit = 0.0
            running_balance = 0.0
            for row in rows:
                entry_id, entry_date, vtype, vno, narration, debit, credit, source_module, source_id = row
                running_balance += (debit - credit)
                total_debit += debit or 0.0
                total_credit += credit or 0.0
                balance_str = f"₹{abs(running_balance):.2f}"
                if running_balance < 0:
                    balance_str = f"(₹{abs(running_balance):.2f})"

                # tags for styling: debit/credit and alternation
                row_tag = 'debit' if debit > 0 else ('credit' if credit > 0 else '')
                if running_balance < 0:
                    row_tag = 'negative'

                self.trans_tree.insert("", "end", values=(
                    entry_date, vtype, vno, narration,
                    f"₹{debit:.2f}" if debit > 0 else "",
                    f"₹{credit:.2f}" if credit > 0 else "",
                    balance_str
                ), tags=(row_tag, entry_id, source_module or "NONE", source_id or 0))

            # Update totals display
            self.totals_lbl.config(text=f"Debits: ₹{total_debit:.2f}   Credits: ₹{total_credit:.2f}   Balance: ₹{running_balance:.2f}")

            self.info_lbl.config(text=f"Account: {self._current_account_name} | Transactions: {len(rows)}")
            cur.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load transactions: {e}")
        finally:
            try:
                conn.close()
            except Exception:
                pass

    def _on_transaction_double_click(self, event):
        """Handle transaction double-click for drill-down navigation."""
        sel = self.trans_tree.selection()
        if not sel:
            return

        item = self.trans_tree.item(sel[0])
        tags = item.get("tags", [])
        if not tags:
            return

        # Tags may include styling tags before the actual data tags.
        # Extract numeric entry_id and source_id, and a source_module string.
        entry_id = None
        source_id = 0
        source_module = ""
        for t in tags:
            # try parse int
            try:
                val = int(t)
                if entry_id is None:
                    entry_id = val
                else:
                    # second int is likely source_id
                    source_id = val
            except Exception:
                # non-int token could be source_module
                if isinstance(t, str) and t and t.upper() != 'DEBIT' and t.upper() != 'CREDIT' and t.upper() != 'NEGATIVE' and t.upper() != 'ALT':
                    source_module = t

        if entry_id is None:
            return

        # If source module not yet tracked, try to infer from journal entry
        if (not source_module) or source_module == "NONE" or not source_id:
            conn = self.get_conn()
            if conn:
                try:
                    cur = conn.cursor()
                    cur.execute("""
                        SELECT source_module, source_id, ref_type, ref_id
                        FROM journal_entries WHERE id = ?
                    """, (entry_id,))
                    row = cur.fetchone()
                    if row:
                        source_module = row[0] or row[2] or source_module or "UNKNOWN"
                        source_id = row[1] or row[3] or source_id or 0
                    cur.close()
                except Exception:
                    pass
                finally:
                    try:
                        conn.close()
                    except Exception:
                        pass

        # Navigate based on source module
        self._navigate_to_source(source_module, source_id, entry_id)

    def _navigate_to_source(self, source_module, source_id, entry_id):
        """Route drill-down navigation to appropriate handler."""
        if not source_module or source_module == "UNKNOWN":
            messagebox.showinfo("Journal Entry",
                                f"Entry ID: {entry_id}\n\n"
                                f"This is a manual journal entry.\n"
                                f"No source document is associated.")
            return

        source_module = source_module.upper()

        # Router logic
        if source_module in ("FB_BILL", "FOOD_BILL"):
            self._open_food_bill(source_id)
        elif source_module in ("ROOM_FOLIO", "FOLIO_CHARGE", "ROOM_RENT", "ROOM_CHARGE", "FOLIO"):
            self._open_room_folio(source_id)
        elif source_module in ("COLLECTION", "FB_COLLECTION"):
            self._open_collection(source_id)
        elif source_module == "JOURNAL":
            self._open_journal_entry(entry_id)
        else:
            # Try to infer source from common tables if handler not configured
            if self._try_infer_and_open(source_module, source_id, entry_id):
                return
            messagebox.showinfo("Navigation",
                                f"Source: {source_module}\n"
                                f"Source ID: {source_id}\n\n"
                                f"Handler not yet configured for this source type.")

    def _try_infer_and_open(self, source_module, source_id, entry_id):
        """Attempt to infer the source type by querying known tables.
        Returns True if a handler was invoked.
        """
        try:
            conn = self.get_conn()
            if not conn:
                return False
            cur = conn.cursor()

            # Check folio_charges
            cur.execute("SELECT id FROM folio_charges WHERE id = ?", (source_id,))
            if cur.fetchone():
                cur.close(); conn.close()
                self._open_room_folio(source_id)
                return True

            # Check reservations / folios (reservation id)
            cur.execute("SELECT id FROM reservations WHERE id = ?", (source_id,))
            if cur.fetchone():
                cur.close(); conn.close()
                from ui.views import front_office
                win = tk.Toplevel(self.parent.winfo_toplevel())
                win.title(f"Folio — Reservation #{source_id}")
                win.transient(self.parent.winfo_toplevel())
                try:
                    win.geometry("1000x700")
                except Exception:
                    pass
                front_office.show(win, self.user, self.get_conn, load_reservation_id=source_id)
                win.grab_set(); win.focus_force(); win.bind("<Escape>", lambda e: win.destroy())
                return True

            # Check fb_bills
            cur.execute("SELECT id, order_id FROM fb_bills WHERE id = ?", (source_id,))
            r = cur.fetchone()
            if r:
                bill_id_val, order_id = r
                cur.close(); conn.close()
                from ui.views import kot
                win = tk.Toplevel(self.parent.winfo_toplevel())
                win.title(f"Food Bill #{bill_id_val}")
                win.transient(self.parent.winfo_toplevel())
                try:
                    win.geometry("900x600")
                except Exception:
                    pass
                kot.show(win, self.user, self.get_conn, load_id=order_id or bill_id_val)
                win.grab_set(); win.focus_force(); win.bind("<Escape>", lambda e: win.destroy())
                return True

            cur.close(); conn.close()
        except Exception:
            pass
        return False

    def _open_food_bill(self, bill_id):
        """Drill-down: Open Food Bill screen and load the bill."""
        try:
            conn = self.get_conn()
            if not conn:
                messagebox.showerror("Error", "Database connection failed.")
                return

            cur = conn.cursor()
            cur.execute("""
                SELECT id, bill_no, order_id, bill_date, table_no, grand_total, status
                FROM fb_bills WHERE id = ?
            """, (bill_id,))
            row = cur.fetchone()
            cur.close()
            conn.close()

            if not row:
                messagebox.showwarning("Not Found", f"Food Bill #{bill_id} not found.")
                return

            bill_id_val, bill_no, order_id, bill_date, table_no, grand_total, status = row

            msg = (f"Food Bill Details\n"
                   f"──────────────────\n"
                   f"Bill ID: {bill_id_val}\n"
                   f"Bill No: {bill_no}\n"
                   f"Order ID: {order_id}\n"
                   f"Date: {bill_date}\n"
                   f"Table/Room: {table_no}\n"
                   f"Amount: ₹{grand_total:.2f}\n"
                   f"Status: {status}\n\n"
                   f"(To open in KOT screen, click 'View Bill')")

            if messagebox.askyesno("View Food Bill", msg + "\n\nOpen KOT screen?"):
                from ui.views import kot
                # Open KOT in a separate window so ledger state is preserved
                win = tk.Toplevel(self.parent.winfo_toplevel())
                win.title(f"Food Bill #{bill_id_val}")
                win.transient(self.parent.winfo_toplevel())
                try:
                    win.geometry("900x600")
                except Exception:
                    pass
                kot.show(win, self.user, self.get_conn, load_id=order_id)
                win.grab_set()
                win.focus_force()
                win.bind("<Escape>", lambda e: win.destroy())
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open food bill: {e}")

    def _open_room_folio(self, folio_id):
        """Drill-down: Open Room Folio."""
        try:
            conn = self.get_conn()
            if not conn:
                messagebox.showerror("Error", "Database connection failed.")
                return

            cur = conn.cursor()
            
            # Try to get folio charge details
            cur.execute("""
                SELECT id, reservation_id, charge_date, description, amount, charge_type
                FROM folio_charges WHERE id = ?
            """, (folio_id,))
            row = cur.fetchone()

            if row:
                folio_id_val, res_id, charge_date, description, amount, charge_type = row
                
                # Get guest name from reservation
                cur.execute("""
                    SELECT g.first_name, g.last_name, r.folio_no
                    FROM reservations r
                    JOIN guests g ON r.guest_id = g.id
                    WHERE r.id = ?
                """, (res_id,))
                guest_row = cur.fetchone()
                guest_name = f"{guest_row[0]} {guest_row[1]}" if guest_row else "Unknown"
                folio_no = guest_row[2] if guest_row else "N/A"

                msg = (f"Room Folio Charge\n"
                       f"──────────────────\n"
                       f"Charge ID: {folio_id_val}\n"
                       f"Reservation ID: {res_id}\n"
                       f"Folio No: {folio_no}\n"
                       f"Guest: {guest_name}\n"
                       f"Date: {charge_date}\n"
                       f"Description: {description}\n"
                       f"Amount: ₹{amount:.2f}\n"
                       f"Type: {charge_type}")

                if messagebox.askyesno("Room Folio Charge", msg + "\n\nOpen Folio in Front Office?"):
                    from ui.views import front_office
                    win = tk.Toplevel(self.parent.winfo_toplevel())
                    win.title(f"Folio — Reservation #{res_id}")
                    win.transient(self.parent.winfo_toplevel())
                    try:
                        win.geometry("1000x700")
                    except Exception:
                        pass
                    front_office.show(win, self.user, self.get_conn, load_reservation_id=res_id)
                    win.grab_set(); win.focus_force()
                    win.bind("<Escape>", lambda e: win.destroy())
                else:
                    messagebox.showinfo("Room Folio Charge", msg)
            else:
                messagebox.showwarning("Not Found", f"Folio Charge #{folio_id} not found.")

            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open folio: {e}")

    def _open_collection(self, coll_id):
        """Drill-down: Open Collection record."""
        try:
            conn = self.get_conn()
            if not conn:
                messagebox.showerror("Error", "Database connection failed.")
                return

            cur = conn.cursor()
            cur.execute("""
                SELECT id, bill_id, order_id, coll_date, coll_type, amount, created_by
                FROM fb_collections WHERE id = ?
            """, (coll_id,))
            row = cur.fetchone()

            if row:
                coll_id_val, bill_id, order_id, coll_date, coll_type, amount, created_by = row

                # Get bill details
                cur.execute("""
                    SELECT table_no, grand_total FROM fb_bills WHERE id = ?
                """, (bill_id,))
                bill_row = cur.fetchone()
                table_no = bill_row[0] if bill_row else "Unknown"
                bill_amount = bill_row[1] if bill_row else 0

                msg = (f"Collection Record\n"
                       f"──────────────────\n"
                       f"Collection ID: {coll_id_val}\n"
                       f"Bill ID: {bill_id}\n"
                       f"Order ID: {order_id}\n"
                       f"Table/Room: {table_no}\n"
                       f"Date: {coll_date}\n"
                       f"Payment Mode: {coll_type}\n"
                       f"Amount Collected: ₹{amount:.2f}\n"
                       f"Bill Amount: ₹{bill_amount:.2f}")

                # Open collection details in a window to preserve ledger
                win = tk.Toplevel(self.parent.winfo_toplevel())
                win.title(f"Collection #{coll_id_val}")
                win.transient(self.parent.winfo_toplevel())
                try:
                    win.geometry("700x420")
                except Exception:
                    pass
                from ui.views import bill_collection
                # bill_collection.show expects a parent frame
                bill_collection.show(win, self.user, self.get_conn)
                # Optionally, if bill_collection has a loader API we could pass bill_id; using generic open for now
                win.grab_set(); win.focus_force()
                win.bind("<Escape>", lambda e: win.destroy())
            else:
                messagebox.showwarning("Not Found", f"Collection #{coll_id} not found.")

            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open collection: {e}")

    def _open_journal_entry(self, entry_id):
        """Drill-down: Show Journal Entry details."""
        try:
            conn = self.get_conn()
            if not conn:
                messagebox.showerror("Error", "Database connection failed.")
                return

            cur = conn.cursor()
            cur.execute("""
                SELECT id, entry_date, ref_type, ref_id, narration, created_by, created_at
                FROM journal_entries WHERE id = ?
            """, (entry_id,))
            row = cur.fetchone()

            if row:
                entry_id_val, entry_date, ref_type, ref_id, narration, created_by, created_at = row

                # Get all lines in this entry
                cur.execute("""
                    SELECT c.code, c.name, jl.debit, jl.credit, jl.narration
                    FROM journal_lines jl
                    JOIN coa c ON jl.account_id = c.id
                    WHERE jl.entry_id = ?
                    ORDER BY jl.id
                """, (entry_id_val,))
                lines = cur.fetchall()

                msg = (f"Journal Entry Details\n"
                       f"──────────────────────\n"
                       f"Entry ID: {entry_id_val}\n"
                       f"Date: {entry_date}\n"
                       f"Ref Type: {ref_type}\n"
                       f"Ref ID: {ref_id}\n"
                       f"Narration: {narration}\n"
                       f"Created By: {created_by}\n"
                       f"Created At: {created_at}\n\n"
                       f"Line Items:\n"
                       f"─────────────")

                for line in lines:
                    code, name, debit, credit, line_narr = line
                    dr_str = f"Dr {debit:.2f}" if debit > 0 else ""
                    cr_str = f"Cr {credit:.2f}" if credit > 0 else ""
                    side = dr_str if debit > 0 else cr_str
                    msg += f"\n{code:6} {name:30} {side:12}"

                messagebox.showinfo("Journal Entry", msg)
            else:
                messagebox.showwarning("Not Found", f"Journal Entry #{entry_id} not found.")

            cur.close()
            conn.close()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to open journal entry: {e}")
