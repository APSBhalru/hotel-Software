import tkinter as tk
from tkinter import ttk, messagebox

class CheckoutTab:
    def __init__(self, notebook, clr_dict, get_conn_func, user_info):
        """
        notebook: Main application ka ttk.Notebook widget
        clr_dict: Aapka CLR color dictionary
        get_conn_func: Database connection ka method/function reference
        user_info: Logged-in user ki details (self.user)
        """
        self.nb = notebook
        self.CLR = clr_dict
        self.get_conn = get_conn_func
        self.user = user_info
        
        # Main Tab Frame create karna
        self.outer = tk.Frame(self.nb, bg=self.CLR["content_bg"])
        self.nb.add(self.outer, text="🚪   Check-Out")
        
        # UI Widgets build karna
        self._build_ui()
        
        # Initial data load
        self._load_co("")

    def _build_ui(self):
        # ─── Search Bar Frame ───────────────────
        sf = tk.Frame(self.outer, bg=self.CLR["white"],
                      highlightbackground=self.CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(sf, text="🔍   Guest / Room / Res#:",
                 font=("Arial", 9), bg=self.CLR["white"],
                 fg=self.CLR["text_dark"]).pack(side="left", padx=10, pady=8)

        self.co_svar = tk.StringVar()
        se = tk.Entry(sf, textvariable=self.co_svar,
                      font=("Arial", 10), width=24,
                      bg=self.CLR["input_bg"], relief="solid", bd=1)
        se.pack(side="left", padx=5, ipady=3)
        se.bind("<Return>", lambda e: self._load_co(self.co_svar.get().strip()))

        tk.Button(sf, text="Search", font=("Arial", 9),
                  bg=self.CLR["accent"], fg=self.CLR["white"],
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_co(self.co_svar.get().strip())
                  ).pack(side="left", padx=3)

        tk.Button(sf, text="Aaj Ke Check-Outs",
                  font=("Arial", 9), bg=self.CLR["warning"],
                  fg=self.CLR["white"], relief="flat",
                  cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_co("")
                  ).pack(side="left", padx=3)

        # ─── Table Frame (Treeview) ─────────────
        tf = tk.Frame(self.outer, bg=self.CLR["white"],
                      highlightbackground=self.CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 4))

        cols   = ("id","guest","room","ci","co","nights","rate","total","status")
        hdrs   = ("Res#","Guest","Room","Check-In","Check-Out","Nights","Rate","Total Bill","Status")
        widths = (50, 175, 62, 88, 88, 52, 80, 92, 88)

        # ─── Treeview Styling (Fixing Heading Visibility) ───
        s = ttk.Style()
        
        # 'clam' theme use karne se custom backgrounds aur foregrounds sahi se apply hote hain
        s.theme_use("clam") 
        
        s.configure("CO.Treeview",
                    background=self.CLR["white"],
                    fieldbackground=self.CLR["white"],
                    foreground=self.CLR["text_dark"], # Data rows ka text color
                    rowheight=24, 
                    font=("Arial", 9))
                    
        s.configure("CO.Treeview.Heading",
                    background=self.CLR["header_bg"],  # Heading ka background (Dark Blue)
                    foreground=self.CLR["white"],      # Heading ka text (White) — Ab visible hoga!
                    font=("Arial", 9, "bold"))
                    
        # Hover ya Selection ke waqt headings ka behavior fixed rakhne ke liye map styling
        s.map("CO.Treeview.Heading",
              background=[('active', self.CLR["header_bg"])],
              foreground=[('active', self.CLR["white"])])

        self.co_tree = ttk.Treeview(tf, columns=cols, show="headings", style="CO.Treeview")
        for c, h, w in zip(cols, hdrs, widths):
            self.co_tree.heading(c, text=h)
            self.co_tree.column(c, width=w, anchor="w" if c == "guest" else "center")

        vsb = ttk.Scrollbar(tf, orient="vertical", command=self.co_tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal", command=self.co_tree.xview)
        self.co_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        
        self.co_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        self.co_tree.bind("<Double-1>", lambda e: self._do_checkout())

        # ─── Bottom Action Bar ──────────────────
        btn_bar = tk.Frame(self.outer, bg="#E8EDF5",
                           highlightbackground=self.CLR["border"],
                           highlightthickness=1, height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="🚪   Check-Out & Settle",
                  font=("Arial", 10, "bold"),
                  bg=self.CLR["danger"], fg=self.CLR["white"],
                  relief="flat", cursor="hand2", padx=18, pady=6,
                  command=self._do_checkout
                  ).pack(side="right", padx=8, pady=6)

        tk.Label(btn_bar, text="Row select karein ya Double-click karein",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=self.CLR["text_light"]
                 ).pack(side="left", padx=12)

    def _load_co(self, search=""):
        for r in self.co_tree.get_children():
            self.co_tree.delete(r)
        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()
            # Dynamic calculation logic using JULIANDAY for accurate stay tracking
            sql = """
                SELECT r.id,
                       g.first_name||' '||g.last_name,
                       rm.room_number,
                       r.check_in, 
                       CURRENT_DATE AS actual_check_out,
                       CASE 
                           WHEN (JULIANDAY(CURRENT_DATE) - JULIANDAY(r.check_in)) <= 0 THEN 1
                           ELSE CAST(JULIANDAY(CURRENT_DATE) - JULIANDAY(r.check_in) AS INTEGER)
                       END AS nights,
                       r.rate_per_night,
                       (CASE 
                           WHEN (JULIANDAY(CURRENT_DATE) - JULIANDAY(r.check_in)) <= 0 THEN 1
                           ELSE CAST(JULIANDAY(CURRENT_DATE) - JULIANDAY(r.check_in) AS INTEGER)
                        END) * r.rate_per_night AS total_bill,
                       r.status
                FROM   reservations r
                JOIN   guests g  ON g.id  = r.guest_id
                JOIN   rooms  rm ON rm.id = r.room_id
                WHERE  r.status = 'CheckedIn'
            """
            params = []
            if search:
                sql += """ AND (
                    LOWER(g.first_name||' '||g.last_name) LIKE %s
                    OR rm.room_number       LIKE %s
                    OR CAST(r.id AS TEXT)   LIKE %s)"""
                s = f"%{search.lower()}%"
                params = [s, s, s]
            
            sql += " ORDER BY rm.room_number"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()
            
            for row in rows:
                self.co_tree.insert("", "end", values=row)
            if not rows:
                self.co_tree.insert("", "end",
                    values=("","— Koi CheckedIn guest nahi —","","","","","","",""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _do_checkout(self):
        sel = self.co_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Ek row select karein")
            return
        vals    = self.co_tree.item(sel[0], "values")
        res_id  = vals[0]; guest = vals[1]
        room_no = vals[2]; total = vals[7]
        if not res_id: return

        if not messagebox.askyesno("Confirm Check-Out",
                f"Guest : {guest}\nRoom  : {room_no}\n"
                f"Total : ₹{total}\n\nCheck-Out confirm?"):
            return
        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()

            # 1. Update reservation table with status and actual current date
            cur.execute("""
                UPDATE reservations 
                SET status='CheckedOut',
                    check_out=CURRENT_DATE 
                WHERE id=%s
            """, (res_id,))
            
            # Make Room Dirty
            cur.execute("""
                UPDATE rooms SET status='Dirty'
                WHERE id=(SELECT room_id FROM reservations WHERE id=%s)
            """, (res_id,))

            # 2. Auto Journal Entry
            jnl_id = None
            try:
                total_amt = float(str(total).replace(",","").replace("₹","") or 0)
                if total_amt > 0:
                    cur.execute("SELECT id FROM coa WHERE code='1000' LIMIT 1")
                    r = cur.fetchone()
                    cash_id = r[0] if r else None

                    cur.execute("SELECT id FROM coa WHERE code='2100' LIMIT 1")
                    r = cur.fetchone()
                    rent_id = r[0] if r else None

                    if cash_id and rent_id:
                        narr = f"Room Rent — {guest} — Room {room_no}"

                        cur.execute("""
                            INSERT INTO journal_entries (entry_date, ref_type, ref_id, narration, created_by)
                            VALUES(CURRENT_DATE, 'CHECKOUT', %s, %s, %s)
                        """, (res_id, narr, self.user["id"]))

                        cur.execute("SELECT lastval()")
                        jnl_id = cur.fetchone()[0]

                        # Dr: Cash A/c
                        cur.execute("""
                            INSERT INTO journal_lines (entry_id, account_id, debit, credit, narration)
                            VALUES(%s, %s, %s, 0, %s)
                        """, (jnl_id, cash_id, total_amt, narr))

                        # Cr: Room Rent Income
                        cur.execute("""
                            INSERT INTO journal_lines (entry_id, account_id, debit, credit, narration)
                            VALUES(%s, %s, 0, %s, %s)
                        """, (jnl_id, rent_id, total_amt, narr))
            except Exception as je:
                print(f"Journal error: {je}")

            conn.commit()
            cur.close(); conn.close()

            jnl_msg = f"\nJournal Entry #{jnl_id} auto-posted ✅" if jnl_id else ""
            messagebox.showinfo("✅ Check-Out Done!",
                                f"Guest  : {guest}\nRoom   : {room_no} → Dirty\nTotal  : ₹{total}{jnl_msg}")
            self._load_co("")
        except Exception as e:
            messagebox.showerror("DB Error", str(e))
            # ─── DIRECT TESTING BLOCK (Sirf check karne ke liye) ───
if __name__ == "__main__":
    root = tk.Tk()
    root.title("Checkout Test Window")
    root.geometry("900x600")

    # Mock Data (Testing ke liye fake structures)
    CLR = {
        "content_bg": "#F4F6F9", "white": "#FFFFFF", "border": "#D1D5DB",
        "text_dark": "#1F2937", "input_bg": "#F9FAFB", "accent": "#3B82F6",
        "warning": "#F59E0B", "header_bg": "#1E3A8A", "danger": "#EF4444",
        "text_light": "#6B7280"
    }
    
    # Fake User Session
    mock_user = {"id": 1, "name": "Admin Test"}

    # Dummy Connection Function (Aapka actual DB chalega jab isay connect karenge)
    def dummy_get_conn():
        import psycopg2 # Ya jo bhi aap use kar rahe ho
        try:
            return psycopg2.connect(dbname="your_db", user="postgres", password="your_password", host="localhost")
        except Exception as e:
            print(f"Direct run DB error: {e}")
            return None

    # Notebook setup
    nb = ttk.Notebook(root)
    nb.pack(fill="both", expand=True)

    # Class Call
    CheckoutTab(notebook=nb, clr_dict=CLR, get_conn_func=dummy_get_conn, user_info=mock_user)

    root.mainloop()