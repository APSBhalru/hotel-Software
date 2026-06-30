"""Accounting, invoicing, and ledger view — Chart of Accounts browser."""

import tkinter as tk
from tkinter import messagebox, ttk

from database import get_conn
from ui.styles import CLR


def show(parent, current_user, get_conn_fn=None):
    for w in parent.winfo_children():
        w.destroy()
    AccountingFrame(parent, current_user, get_conn_fn or get_conn)


class AccountingFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self._build()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="📊  Chart of Accounts", font=("Segoe UI", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]).pack(side="left", padx=16, pady=10)

        # Filter bar
        ff = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        ff.pack(fill="x", padx=12, pady=10)
        tk.Label(ff, text="Filter by Type:", font=("Segoe UI", 9, "bold"), bg=CLR["white"]).pack(side="left", padx=10, pady=8)
        self.type_var = tk.StringVar(value="All")
        for acc_type in ["All", "Asset", "Liability", "Equity", "Income", "Expense"]:
            tk.Radiobutton(ff, text=acc_type, variable=self.type_var, value=acc_type,
                          font=("Segoe UI", 9), bg=CLR["white"],
                          command=self._load_accounts).pack(side="left", padx=8)
        tk.Button(ff, text="➕ Add Account", bg=CLR["success"], fg="white", relief="flat",
                 command=self._show_add_dialog).pack(side="right", padx=10, pady=8)

        # Treeview
        tf = tk.Frame(self.parent, bg=CLR["white"], highlightbackground=CLR["border"], highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 10))

        cols = ("id", "code", "name", "type", "debit", "credit", "balance")
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
        for c, h, w in zip(cols, ("ID", "Code", "Account Name", "Type", "Debit", "Credit", "Balance"),
                          (50, 70, 220, 90, 100, 100, 100)):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="center" if c != "name" else "w")

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        vsb.pack(side="right", fill="y")
        self._load_accounts()

    def _load_accounts(self):
        for i in self.tree.get_children():
            self.tree.delete(i)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            acc_type = self.type_var.get()
            if acc_type == "All":
                cur.execute("""
                    SELECT c.id, c.code, c.name, c.type, 
                           COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) as debit,
                           COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as credit
                    FROM coa c
                    LEFT JOIN journal_lines jl ON c.id = jl.account_id
                    WHERE c.is_active = 1
                    GROUP BY c.id, c.code, c.name, c.type
                    ORDER BY c.code
                """)
            else:
                cur.execute("""
                    SELECT c.id, c.code, c.name, c.type, 
                           COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) as debit,
                           COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as credit
                    FROM coa c
                    LEFT JOIN journal_lines jl ON c.id = jl.account_id
                    WHERE c.type = ? AND c.is_active = 1
                    GROUP BY c.id, c.code, c.name, c.type
                    ORDER BY c.code
                """, (acc_type,))
            
            for row in cur.fetchall():
                id, code, name, acc_type, debit, credit = row
                balance = debit - credit
                self.tree.insert("", "end", values=(id, code, name, acc_type, f"₹{debit:.2f}", f"₹{credit:.2f}", f"₹{balance:.2f}"))
            cur.close()
        except Exception as e:
            print(f"Error loading accounts: {e}")

    def _show_add_dialog(self):
        dlg = tk.Toplevel(self.parent)
        dlg.title("Add Account")
        dlg.geometry("400x300")
        dlg.grab_set()
        
        tk.Label(dlg, text="Code", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", padx=10, pady=5)
        code_var = tk.StringVar()
        tk.Entry(dlg, textvariable=code_var, width=30).grid(row=0, column=1, padx=10, pady=5)
        
        tk.Label(dlg, text="Account Name", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", padx=10, pady=5)
        name_var = tk.StringVar()
        tk.Entry(dlg, textvariable=name_var, width=30).grid(row=1, column=1, padx=10, pady=5)
        
        tk.Label(dlg, text="Type", font=("Segoe UI", 9, "bold")).grid(row=2, column=0, sticky="w", padx=10, pady=5)
        type_var = tk.StringVar(value="Asset")
        ttk.Combobox(dlg, textvariable=type_var, values=["Asset", "Liability", "Equity", "Income", "Expense"],
                    state="readonly", width=27).grid(row=2, column=1, padx=10, pady=5)
        
        def save_account():
            if not code_var.get().strip() or not name_var.get().strip():
                messagebox.showwarning("Input", "Code and Name required.")
                return
            conn = self.get_conn()
            if not conn:
                return
            cur = conn.cursor()
            try:
                cur.execute("""
                    INSERT INTO coa (code, name, type, is_active)
                    VALUES (?, ?, ?, 1)
                """, (code_var.get().strip(), name_var.get().strip(), type_var.get()))
                conn.commit()
                cur.close()
                dlg.destroy()
                self._load_accounts()
                messagebox.showinfo("Success", "Account added successfully.")
            except Exception as e:
                conn.rollback()
                cur.close()
                messagebox.showerror("Error", f"Failed to add account: {e}")
        
        tk.Button(dlg, text="Save", bg=CLR["success"], fg="white", relief="flat",
                 command=save_account).pack(pady=10)

