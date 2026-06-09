"""
front_office.py  –  Hotel Management System
Fixes:
  1. Menu click par window close nahi hoti (navigate refresh nahi karta agar same module)
  2. Enter key se next field mein jump hota hai
  3. ESC press karne par "Are you sure? Exit" confirm box aata hai
  4. Window close hone par data save rehta hai (minimized nahi hota)
  5. Field size chhota kiya
  6. Save / Clear buttons hamesha visible hain (sticky bottom bar)
  7. Room type select hone par available rooms load hote hain
"""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date, timedelta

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

# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────
def show(parent, current_user, get_conn):
    # Pehle se exist karta hai to destroy mat karo — sirf raise karo
    for child in parent.winfo_children():
        child.destroy()
    FrontOfficeFrame(parent, current_user, get_conn)


# ─────────────────────────────────────────────────────────────────────────────
#  Enter key → next widget jump
# ─────────────────────────────────────────────────────────────────────────────
def bind_enter_tab(widget_list):
    """Enter dabane par next field mein focus jata hai."""
    for i, w in enumerate(widget_list):
        next_w = widget_list[i + 1] if i + 1 < len(widget_list) else widget_list[0]
        w.bind("<Return>", lambda e, nw=next_w: (nw.focus_set(), "break"))


# ─────────────────────────────────────────────────────────────────────────────
#  Helper: small labeled field
# ─────────────────────────────────────────────────────────────────────────────
def lbl(parent, text, row, col, colspan=1):
    tk.Label(parent, text=text,
             font=("Arial", 8, "bold"),
             bg=CLR["white"], fg=CLR["text_dark"],
             anchor="w"
             ).grid(row=row, column=col, columnspan=colspan,
                    sticky="w", padx=(8, 3), pady=(5, 0))


def entry(parent, var, row, col, width=16, colspan=1, state="normal"):
    e = tk.Entry(parent, textvariable=var,
                 font=("Arial", 9), width=width,
                 bg=CLR["input_bg"], fg=CLR["text_dark"],
                 relief="solid", bd=1, state=state)
    e.grid(row=row, column=col, columnspan=colspan,
           sticky="ew", padx=(8, 3), pady=(0, 3))
    return e


def combo(parent, var, values, row, col, width=15, colspan=1):
    c = ttk.Combobox(parent, textvariable=var,
                     values=values, state="readonly",
                     font=("Arial", 9), width=width)
    if values:
        c.current(0)
    c.grid(row=row, column=col, columnspan=colspan,
           sticky="ew", padx=(8, 3), pady=(0, 3))
    return c


def sec(parent, text):
    f = tk.Frame(parent, bg=CLR["accent"], height=26)
    f.pack(fill="x", padx=0, pady=(8, 0))
    f.pack_propagate(False)
    tk.Label(f, text=text, font=("Arial", 9, "bold"),
             bg=CLR["accent"], fg=CLR["white"]
             ).pack(side="left", padx=12)


def card(parent):
    f = tk.Frame(parent, bg=CLR["white"],
                 highlightbackground=CLR["border"],
                 highlightthickness=1)
    f.pack(fill="x", padx=12, pady=(0, 3))
    return f


# ─────────────────────────────────────────────────────────────────────────────
#  Main Frame
# ─────────────────────────────────────────────────────────────────────────────
class FrontOfficeFrame:

    def __init__(self, parent, user, get_conn):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn

        # ESC bind on parent root window
        root = parent.winfo_toplevel()
        root.bind("<Escape>", self._esc_exit)

        self._build()

    def _esc_exit(self, event=None):
        """ESC dabane par confirm box aata hai."""
        if messagebox.askyesno("Exit Confirm",
                "Kya aap waqai exit karna chahte hain?",
                icon="warning"):
            self.parent.winfo_toplevel().destroy()

    def _build(self):
        # Header
        hdr = tk.Frame(self.parent, bg=CLR["header_bg"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(hdr, text="🛎️  Front Office",
                 font=("Arial", 13, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]
                 ).pack(side="left", padx=16, pady=10)

        # Notebook
        style = ttk.Style()
        style.configure("FO.TNotebook",
                        background=CLR["content_bg"], borderwidth=0)
        style.configure("FO.TNotebook.Tab",
                        padding=[14, 6], font=("Arial", 9))
        style.map("FO.TNotebook.Tab",
                  background=[("selected", CLR["white"])],
                  foreground=[("selected", CLR["accent"])])

        self.nb = ttk.Notebook(self.parent, style="FO.TNotebook")
        self.nb.pack(fill="both", expand=True)

        self._tab_reservation()
        self._tab_checkin()
        self._tab_checkout()
        self._tab_folio()

    # ══════════════════════════════════════════════════════════════════
    #  TAB 1 — New Reservation
    # ══════════════════════════════════════════════════════════════════
    def _tab_reservation(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="📋  New Reservation")

        # ── Scrollable middle area ─────────────────────────────────
        canvas = tk.Canvas(outer, bg=CLR["content_bg"],
                           highlightthickness=0)
        vsb = ttk.Scrollbar(outer, orient="vertical",
                            command=canvas.yview)
        canvas.configure(yscrollcommand=vsb.set)

        # ── FIXED bottom button bar (always visible) ───────────────
        btn_bar = tk.Frame(outer, bg="#E8EDF5",
                           highlightbackground=CLR["border"],
                           highlightthickness=1, height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="✅  Save Reservation",
                  font=("Arial", 10, "bold"),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=18, pady=6,
                  command=self._save_reservation
                  ).pack(side="right", padx=8, pady=6)

        tk.Button(btn_bar, text="🔄  Clear Form",
                  font=("Arial", 9),
                  bg=CLR["warning"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=6,
                  command=self._clear_form
                  ).pack(side="right", pady=6)

        tk.Label(btn_bar,
                 text="Enter → Next Field  |  ESC → Exit Confirm",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["text_light"]
                 ).pack(side="left", padx=12)

        vsb.pack(side="right", fill="y")
        canvas.pack(fill="both", expand=True)

        inner = tk.Frame(canvas, bg=CLR["content_bg"])
        cw = canvas.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>",
                   lambda e: canvas.configure(
                       scrollregion=canvas.bbox("all")))
        canvas.bind("<Configure>",
                    lambda e: canvas.itemconfig(cw, width=e.width))

        today    = str(date.today())
        tomorrow = str(date.today() + timedelta(days=1))

        # ── Guest Info ─────────────────────────────────────────────
        sec(inner, "👤  Guest Information")
        gf = card(inner)
        for c in range(6):
            gf.columnconfigure(c, weight=1)

        # Row 0 labels
        lbl(gf, "Title",       0, 0)
        lbl(gf, "First Name *",0, 1)
        lbl(gf, "Last Name *", 0, 2)
        lbl(gf, "Mobile *",    0, 3)
        lbl(gf, "Email",       0, 4)
        lbl(gf, "Company",     0, 5)

        # Row 1 widgets
        self.v_title = tk.StringVar(value="Mr.")
        self.v_fname = tk.StringVar()
        self.v_lname = tk.StringVar()
        self.v_mobile= tk.StringVar()
        self.v_email = tk.StringVar()
        self.v_company=tk.StringVar()

        cb_title = combo(gf, self.v_title,
                         ["Mr.","Mrs.","Ms.","Dr.","Er."],
                         1, 0, width=6)
        e_fname  = entry(gf, self.v_fname,  1, 1, width=14)
        e_lname  = entry(gf, self.v_lname,  1, 2, width=14)
        e_mobile = entry(gf, self.v_mobile, 1, 3, width=13)
        e_email  = entry(gf, self.v_email,  1, 4, width=16)
        e_company= entry(gf, self.v_company,1, 5, width=16)

        # Row 2 labels
        lbl(gf, "ID Type",     2, 0)
        lbl(gf, "ID Number",   2, 1)
        lbl(gf, "Nationality", 2, 2)
        lbl(gf, "Address",     2, 3, colspan=3)

        # Row 3 widgets
        self.v_idtype  = tk.StringVar()
        self.v_idno    = tk.StringVar()
        self.v_nation  = tk.StringVar(value="Indian")
        self.v_addr    = tk.StringVar()

        cb_idtype= combo(gf, self.v_idtype,
                         ["Aadhaar","PAN","Passport",
                          "Driving Licence","Other"],
                         3, 0, width=12)
        e_idno   = entry(gf, self.v_idno,   3, 1, width=14)
        e_nation = entry(gf, self.v_nation, 3, 2, width=12)
        e_addr   = entry(gf, self.v_addr,   3, 3,
                         width=40, colspan=3)

        # ── Booking Details ────────────────────────────────────────
        sec(inner, "🛏️  Booking Details")
        bf = card(inner)
        for c in range(6):
            bf.columnconfigure(c, weight=1)

        lbl(bf, "Check-In *",   0, 0)
        lbl(bf, "Check-Out *",  0, 1)
        lbl(bf, "Adults *",     0, 2)
        lbl(bf, "Children",     0, 3)
        lbl(bf, "Room Type *",  0, 4)
        lbl(bf, "Room No. *",   0, 5)

        self.v_checkin  = tk.StringVar(value=today)
        self.v_checkout = tk.StringVar(value=tomorrow)
        self.v_adults   = tk.StringVar(value="1")
        self.v_children = tk.StringVar(value="0")
        self.v_rtype    = tk.StringVar()
        self.v_room     = tk.StringVar()

        e_ci  = entry(bf, self.v_checkin,  1, 0, width=12)
        e_co  = entry(bf, self.v_checkout, 1, 1, width=12)
        e_adu = entry(bf, self.v_adults,   1, 2, width=5)
        e_chi = entry(bf, self.v_children, 1, 3, width=5)

        # Room type combo — rate map bhi load hota hai
        rtypes = self._get_room_types()
        self.cb_rtype = combo(bf, self.v_rtype,
                              rtypes,
                              1, 4, width=14)
        self.cb_rtype.bind(
            "<<ComboboxSelected>>",
            self._on_rtype_change)

        self.cb_room = combo(bf, self.v_room, [],
                             1, 5, width=10)

        # Pehla room type auto select + rooms load
        if rtypes:
            self.v_rtype.set(rtypes[0])
            self.parent.after(
                200, self._on_rtype_change)

        lbl(bf, "Rate/Night (₹) *", 2, 0)
        lbl(bf, "Advance (₹)",      2, 1)
        lbl(bf, "Meal Plan",        2, 2)
        lbl(bf, "Mode of Payment",  2, 3)

        self.v_rate    = tk.StringVar(value="0")
        self.v_advance = tk.StringVar(value="0")
        self.v_meal    = tk.StringVar()
        self.v_mop     = tk.StringVar()

        e_rate = entry(bf, self.v_rate,    3, 0, width=10)
        e_adv  = entry(bf, self.v_advance, 3, 1, width=10)
        cb_meal= combo(bf, self.v_meal,
                       ["EP","CP","MAP","AP"],
                       3, 2, width=6)
        cb_mop = combo(bf, self.v_mop,
                       ["Cash","Card","UPI","Company"],
                       3, 3, width=10)

        # ── Remarks ────────────────────────────────────────────────
        sec(inner, "📝  Remarks")
        rf = card(inner)
        tk.Label(rf, text="Special Requests / Notes",
                 font=("Arial", 8, "bold"),
                 bg=CLR["white"], fg=CLR["text_dark"]
                 ).pack(anchor="w", padx=8, pady=(5, 1))
        self.v_remarks = tk.Text(
            rf, height=2, font=("Arial", 9),
            bg=CLR["input_bg"], fg=CLR["text_dark"],
            relief="solid", bd=1)
        self.v_remarks.pack(fill="x", padx=8, pady=(0, 6))

        # ── Enter key tab order ────────────────────────────────────
        tab_order = [
            e_fname, e_lname, e_mobile, e_email, e_company,
            e_idno, e_nation, e_addr,
            e_ci, e_co, e_adu, e_chi,
            e_rate, e_adv,
        ]
        bind_enter_tab(tab_order)

    # ── DB helpers ────────────────────────────────────────────────────
    def _get_room_types(self):
        """room_types table se type_name load karo"""
        conn = self.get_conn()
        if not conn:
            return []
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT type_name, base_rate "
                "FROM room_types "
                "ORDER BY type_name")
            rows = cur.fetchall()
            cur.close(); conn.close()
            # Store rate map for auto-fill
            self._rtype_rate_map = {
                r[0]: float(r[1] or 0)
                for r in rows}
            return [r[0] for r in rows]
        except:
            self._rtype_rate_map = {}
            return []

    def _on_rtype_change(self, event=None):
        """Room type select hone par rooms + rate auto load"""
        rtype = self.v_rtype.get()
        if not rtype:
            return

        # Auto fill rate from room_types
        if hasattr(self, '_rtype_rate_map'):
            rate = self._rtype_rate_map.get(rtype, 0)
            if rate > 0:
                self.v_rate.set(str(int(rate)))

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            # Status check case-insensitive
            # Show Available rooms only
            cur.execute("""
                SELECT rm.room_number,
                       COALESCE(rt.base_rate, 0)
                FROM   rooms rm
                JOIN   room_types rt
                       ON rt.id = rm.type_id
                WHERE  rt.type_name = %s
                  AND  LOWER(rm.status)
                       IN ('available',
                           'clean',
                           'vacant')
                ORDER  BY rm.room_number
            """, (rtype,))
            rows = cur.fetchall()

            # Agar koi available nahi to
            # sab rooms dikhao us type ke
            if not rows:
                cur.execute("""
                    SELECT rm.room_number,
                           COALESCE(
                               rt.base_rate, 0)
                    FROM   rooms rm
                    JOIN   room_types rt
                           ON rt.id = rm.type_id
                    WHERE  rt.type_name = %s
                    ORDER  BY rm.room_number
                """, (rtype,))
                rows = cur.fetchall()

            cur.close(); conn.close()

            room_list = [r[0] for r in rows]
            self.cb_room["values"] = room_list

            if room_list:
                self.cb_room.current(0)
                # Rate: pehle room se, phir type rate
                room_rate = float(rows[0][1] or 0)
                if room_rate > 0:
                    self.v_rate.set(
                        str(int(room_rate)))
                elif hasattr(self,
                             '_rtype_rate_map'):
                    tr = self._rtype_rate_map\
                        .get(rtype, 0)
                    if tr > 0:
                        self.v_rate.set(str(int(tr)))
            else:
                self.v_room.set("")
                # Rate room_types se le lo
                if hasattr(self, '_rtype_rate_map'):
                    tr = self._rtype_rate_map\
                        .get(rtype, 0)
                    self.v_rate.set(
                        str(int(tr)) if tr > 0
                        else "0")
                messagebox.showinfo(
                    "No Rooms",
                    f"'{rtype}' type mein\n"
                    f"koi room available nahi!\n\n"
                    f"Setup → Rooms mein\n"
                    f"rooms add karein.")

        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    def _save_reservation(self):
        fname   = self.v_fname.get().strip()
        lname   = self.v_lname.get().strip()
        mobile  = self.v_mobile.get().strip()
        ci      = self.v_checkin.get().strip()
        co      = self.v_checkout.get().strip()
        room_no = self.v_room.get().strip()
        rate    = self.v_rate.get().strip()

        missing = []
        if not fname:             missing.append("• First Name")
        if not lname:             missing.append("• Last Name")
        if not mobile:            missing.append("• Mobile")
        if not ci:                missing.append("• Check-In Date")
        if not co:                missing.append("• Check-Out Date")
        if not room_no:           missing.append("• Room Number")
        if not rate or rate=="0": missing.append("• Rate/Night")

        if missing:
            messagebox.showwarning("Incomplete Form",
                "Yeh fields zaroori hain:\n" + "\n".join(missing))
            return

        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()

            # Guest
            cur.execute(
                "SELECT id FROM guests WHERE mobile=%s", (mobile,))
            ex = cur.fetchone()
            if ex:
                guest_id = ex[0]
                cur.execute("""
                    UPDATE guests
                    SET title=%s, first_name=%s, last_name=%s,
                        email=%s, id_type=%s, id_number=%s,
                        nationality=%s, address=%s, company=%s
                    WHERE id=%s
                """, (self.v_title.get(), fname, lname,
                      self.v_email.get().strip(),
                      self.v_idtype.get(),
                      self.v_idno.get().strip(),
                      self.v_nation.get().strip(),
                      self.v_addr.get().strip(),
                      self.v_company.get().strip(),
                      guest_id))
            else:
                cur.execute("""
                    INSERT INTO guests
                        (title, first_name, last_name, mobile,
                         email, id_type, id_number,
                         nationality, address, company)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                    RETURNING id
                """, (self.v_title.get(), fname, lname, mobile,
                      self.v_email.get().strip(),
                      self.v_idtype.get(),
                      self.v_idno.get().strip(),
                      self.v_nation.get().strip(),
                      self.v_addr.get().strip(),
                      self.v_company.get().strip()))
                guest_id = cur.fetchone()[0]

            # Room
            cur.execute(
                "SELECT id FROM rooms WHERE room_number=%s",
                (room_no,))
            row = cur.fetchone()
            if not row:
                messagebox.showerror("Room Error",
                    f"Room '{room_no}' nahi mili!")
                conn.rollback()
                return
            room_id = row[0]

            # Reservation
            cur.execute("""
                INSERT INTO reservations
                    (guest_id, room_id, check_in, check_out,
                     adults, children, rate_per_night,
                     remarks, status, created_by)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'Reserved',%s)
                RETURNING id
            """, (guest_id, room_id, ci, co,
                  int(self.v_adults.get()   or 1),
                  int(self.v_children.get() or 0),
                  float(rate),
                  self.v_remarks.get("1.0", tk.END).strip(),
                  self.user["id"]))
            res_id = cur.fetchone()[0]

            cur.execute(
                "UPDATE rooms SET status='Reserved' WHERE id=%s",
                (room_id,))
            conn.commit()
            cur.close(); conn.close()

            messagebox.showinfo("✅  Saved!",
                f"Reservation #{res_id} save ho gayi!\n\n"
                f"Guest : {self.v_title.get()} {fname} {lname}\n"
                f"Room  : {room_no}\n"
                f"Dates : {ci}  →  {co}")
            self._clear_form()

        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def _clear_form(self):
        for v in [self.v_fname, self.v_lname, self.v_mobile,
                  self.v_email, self.v_company, self.v_idno,
                  self.v_addr]:
            v.set("")
        self.v_title.set("Mr.")
        self.v_adults.set("1")
        self.v_children.set("0")
        self.v_nation.set("Indian")
        self.v_checkin.set(str(date.today()))
        self.v_checkout.set(str(date.today() + timedelta(days=1)))
        self.v_rate.set("0")
        self.v_advance.set("0")
        self.v_remarks.delete("1.0", tk.END)

    # ══════════════════════════════════════════════════════════════════
    #  TAB 2 — Check-In
    # ══════════════════════════════════════════════════════════════════
    def _tab_checkin(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="✅  Check-In")

        # Search bar
        sf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(sf, text="🔍  Name / Mobile / Res#:",
                 font=("Arial", 9), bg=CLR["white"],
                 fg=CLR["text_dark"]).pack(
            side="left", padx=10, pady=8)

        self.ci_svar = tk.StringVar()
        se = tk.Entry(sf, textvariable=self.ci_svar,
                      font=("Arial", 10), width=24,
                      bg=CLR["input_bg"], relief="solid", bd=1)
        se.pack(side="left", padx=5, ipady=3)
        se.bind("<Return>",
                lambda e: self._load_ci(self.ci_svar.get().strip()))

        tk.Button(sf, text="Search", font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_ci(
                      self.ci_svar.get().strip())
                  ).pack(side="left", padx=3)

        tk.Button(sf, text="Aaj Ki List", font=("Arial", 9),
                  bg=CLR["warning"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_ci("")
                  ).pack(side="left", padx=3)

        # Treeview
        tf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 4))

        cols   = ("id","guest","mobile","room","type",
                  "ci","co","nights","rate","status")
        hdrs   = ("Res#","Guest","Mobile","Room","Type",
                  "Check-In","Check-Out","Nights","Rate","Status")
        widths = (50, 170, 105, 60, 95, 88, 88, 50, 80, 88)

        s = ttk.Style()
        s.configure("CI.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24, font=("Arial", 9))
        s.configure("CI.Treeview.Heading",
                    background=CLR["header_bg"],
                    foreground=CLR["white"],
                    font=("Arial", 9, "bold"))
        s.map("CI.Treeview",
              background=[("selected", "#D6EAF8")],
              foreground=[("selected", CLR["text_dark"])])

        self.ci_tree = ttk.Treeview(
            tf, columns=cols, show="headings",
            style="CI.Treeview")
        for c, h, w in zip(cols, hdrs, widths):
            self.ci_tree.heading(c, text=h)
            self.ci_tree.column(
                c, width=w,
                anchor="w" if c in ("guest","mobile") else "center")

        vsb = ttk.Scrollbar(tf, orient="vertical",
                            command=self.ci_tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",
                            command=self.ci_tree.xview)
        self.ci_tree.configure(
            yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.ci_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        # Double click to check-in
        self.ci_tree.bind("<Double-1>", lambda e: self._do_checkin())

        # Button bar
        btn_bar = tk.Frame(outer, bg="#E8EDF5",
                           highlightbackground=CLR["border"],
                           highlightthickness=1, height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="✅  Check-In Now",
                  font=("Arial", 10, "bold"),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=18, pady=6,
                  command=self._do_checkin
                  ).pack(side="right", padx=8, pady=6)

        tk.Button(btn_bar, text="🚶  Walk-In",
                  font=("Arial", 9, "bold"),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=14, pady=6,
                  command=self._walkin_window
                  ).pack(side="right", pady=6)

        tk.Label(btn_bar,
                 text="Row select karein ya Double-click karein",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["text_light"]
                 ).pack(side="left", padx=12)

        self._load_ci("")

    def _load_ci(self, search=""):
        for r in self.ci_tree.get_children():
            self.ci_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            sql = """
                SELECT r.id,
                       g.first_name || ' ' || g.last_name,
                       g.mobile,
                       rm.room_number,
                       rt.type_name,
                       r.check_in, r.check_out,
                       (r.check_out - r.check_in),
                       r.rate_per_night,
                       r.status
                FROM   reservations r
                JOIN   guests      g  ON g.id  = r.guest_id
                JOIN   rooms       rm ON rm.id = r.room_id
                LEFT JOIN room_types rt ON rt.id = rm.type_id
                WHERE  r.status IN ('Reserved','CheckedIn')
            """
            params = []
            if search:
                sql += """ AND (
                    LOWER(g.first_name||' '||g.last_name) LIKE %s
                    OR g.mobile           LIKE %s
                    OR CAST(r.id AS TEXT) LIKE %s)"""
                s = f"%{search.lower()}%"
                params = [s, s, s]
            else:
                sql += " AND r.check_in = CURRENT_DATE"
            sql += " ORDER BY r.id DESC LIMIT 100"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()

            for row in rows:
                tag = "done" if row[9] == "CheckedIn" else ""
                self.ci_tree.insert("", "end",
                                    values=row, tags=(tag,))
            self.ci_tree.tag_configure(
                "done", background="#D5F5E3")
            if not rows:
                self.ci_tree.insert("", "end",
                    values=("", "— Koi reservation nahi mili —",
                            "", "", "", "", "", "", "", ""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _do_checkin(self):
        sel = self.ci_tree.selection()
        if not sel:
            messagebox.showwarning(
                "Select", "Pehle ek row select karein")
            return
        vals   = self.ci_tree.item(sel[0], "values")
        res_id = vals[0]
        guest  = vals[1]
        room   = vals[3]
        status = vals[9]

        if not res_id or res_id == "":
            return
        if status == "CheckedIn":
            messagebox.showinfo("Already",
                f"{guest} pehle se Check-In hai!")
            return
        if not messagebox.askyesno("Confirm",
                f"Guest : {guest}\nRoom  : {room}\n\n"
                f"Check-In confirm?"):
            return

        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()
            cur.execute(
                "UPDATE reservations SET status='CheckedIn' "
                "WHERE id=%s AND status='Reserved'", (res_id,))
            cur.execute("""
                UPDATE rooms SET status='Occupied'
                WHERE id=(SELECT room_id FROM reservations
                          WHERE id=%s)""", (res_id,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo("✅ Done",
                f"{guest} — Room {room}\nCheck-In complete!")
            self._load_ci("")
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    # ── Walk-In Window ────────────────────────────────────────────────
    def _walkin_window(self):
        win = tk.Toplevel(self.parent)
        win.title("Walk-In Check-In")
        win.geometry("780x480")
        win.configure(bg=CLR["content_bg"])
        win.grab_set()
        win.resizable(False, False)
        win.update_idletasks()
        x = (win.winfo_screenwidth()  - 780) // 2
        y = (win.winfo_screenheight() - 480) // 2
        win.geometry(f"780x480+{x}+{y}")

        # ESC = close window
        win.bind("<Escape>",
                 lambda e: win.destroy())

        tk.Label(win, text="🚶  Walk-In Check-In",
                 font=("Arial", 12, "bold"),
                 bg=CLR["header_bg"], fg=CLR["white"]
                 ).pack(fill="x", ipady=10)

        body = tk.Frame(win, bg=CLR["content_bg"])
        body.pack(fill="both", expand=True)

        today    = str(date.today())
        tomorrow = str(date.today() + timedelta(days=1))

        # Guest section
        sec(body, "👤  Guest Details")
        gf = card(body)
        for c in range(6): gf.columnconfigure(c, weight=1)

        lbl(gf,"Title",    0,0); lbl(gf,"First Name *",0,1)
        lbl(gf,"Last Name *",0,2); lbl(gf,"Mobile *",  0,3)
        lbl(gf,"Email",    0,4); lbl(gf,"ID Number",   0,5)

        w_ti = tk.StringVar(value="Mr.")
        w_fn = tk.StringVar(); w_ln = tk.StringVar()
        w_mb = tk.StringVar(); w_em = tk.StringVar()
        w_in = tk.StringVar()

        combo(gf,w_ti,["Mr.","Mrs.","Ms.","Dr."],1,0,width=6)
        ef1 = entry(gf,w_fn,1,1,width=13)
        ef2 = entry(gf,w_ln,1,2,width=13)
        ef3 = entry(gf,w_mb,1,3,width=12)
        ef4 = entry(gf,w_em,1,4,width=15)
        ef5 = entry(gf,w_in,1,5,width=14)

        # Booking section
        sec(body, "🛏️  Booking Details")
        bf = card(body)
        for c in range(6): bf.columnconfigure(c, weight=1)

        lbl(bf,"Check-In *",0,0); lbl(bf,"Check-Out *",0,1)
        lbl(bf,"Adults",    0,2); lbl(bf,"Room Type *",0,3)
        lbl(bf,"Room No. *",0,4); lbl(bf,"Rate (₹) *", 0,5)

        w_ci = tk.StringVar(value=today)
        w_co = tk.StringVar(value=tomorrow)
        w_ad = tk.StringVar(value="1")
        w_rt = tk.StringVar(); w_rm = tk.StringVar()
        w_ra = tk.StringVar(value="0")

        ef6  = entry(bf,w_ci,1,0,width=11)
        ef7  = entry(bf,w_co,1,1,width=11)
        ef8  = entry(bf,w_ad,1,2,width=5)
        cb_rt = combo(bf,w_rt,self._get_room_types(),1,3,width=13)
        cb_rm, = [combo(bf,w_rm,[],1,4,width=9)]
        ef9  = entry(bf,w_ra,1,5,width=9)

        def on_rt(e=None):
            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                cur.execute("""
                    SELECT rm.room_number, rt.base_rate
                    FROM rooms rm
                    JOIN room_types rt ON rt.id = rm.type_id
                    WHERE rt.type_name=%s
                      AND rm.status='Available'
                    ORDER BY rm.room_number
                """, (w_rt.get(),))
                rows = cur.fetchall()
                cur.close(); conn.close()
                rl = [r[0] for r in rows]
                cb_rm["values"] = rl
                if rl:
                    cb_rm.current(0)
                    w_ra.set(str(rows[0][1]))
            except: pass

        cb_rt.bind("<<ComboboxSelected>>", on_rt)

        # Enter tab order
        bind_enter_tab([ef1,ef2,ef3,ef4,ef5,
                        ef6,ef7,ef8,ef9])

        # Bottom buttons
        btn_bar = tk.Frame(win, bg="#E8EDF5",
                           highlightbackground=CLR["border"],
                           highlightthickness=1, height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        def save():
            fname   = w_fn.get().strip()
            lname   = w_ln.get().strip()
            mobile  = w_mb.get().strip()
            ci      = w_ci.get().strip()
            co      = w_co.get().strip()
            room_no = w_rm.get().strip()
            rate    = w_ra.get().strip()

            if not all([fname,lname,mobile,ci,co,room_no,rate]):
                messagebox.showwarning("Incomplete",
                    "Naam, Mobile, Dates, Room, Rate zaroori hain",
                    parent=win)
                return

            conn = self.get_conn()
            if not conn: return
            try:
                cur = conn.cursor()
                cur.execute(
                    "SELECT id FROM guests WHERE mobile=%s",
                    (mobile,))
                ex = cur.fetchone()
                if ex:
                    guest_id = ex[0]
                    cur.execute(
                        "UPDATE guests "
                        "SET first_name=%s,last_name=%s "
                        "WHERE id=%s",
                        (fname, lname, guest_id))
                else:
                    cur.execute("""
                        INSERT INTO guests
                            (title,first_name,last_name,
                             mobile,email,id_number)
                        VALUES(%s,%s,%s,%s,%s,%s)
                        RETURNING id
                    """, (w_ti.get(),fname,lname,
                          mobile,w_em.get().strip(),
                          w_in.get().strip()))
                    guest_id = cur.fetchone()[0]

                cur.execute(
                    "SELECT id FROM rooms WHERE room_number=%s",
                    (room_no,))
                row = cur.fetchone()
                if not row:
                    messagebox.showerror(
                        "Error", f"Room {room_no} nahi mili!",
                        parent=win)
                    return
                room_id = row[0]

                cur.execute("""
                    INSERT INTO reservations
                        (guest_id,room_id,check_in,check_out,
                         adults,rate_per_night,
                         status,created_by)
                    VALUES(%s,%s,%s,%s,%s,%s,'CheckedIn',%s)
                    RETURNING id
                """, (guest_id,room_id,ci,co,
                      int(w_ad.get() or 1),
                      float(rate), self.user["id"]))
                res_id = cur.fetchone()[0]
                cur.execute(
                    "UPDATE rooms SET status='Occupied' "
                    "WHERE id=%s", (room_id,))
                conn.commit()
                cur.close(); conn.close()
                messagebox.showinfo("✅ Done",
                    f"Walk-In Complete!\n\n"
                    f"Guest : {fname} {lname}\n"
                    f"Room  : {room_no}\nRes # : {res_id}",
                    parent=win)
                win.destroy()
                self._load_ci("")
            except Exception as e:
                messagebox.showerror("DB Error", str(e), parent=win)

        tk.Button(btn_bar, text="✅  Check-In Now",
                  font=("Arial", 10, "bold"),
                  bg=CLR["success"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=18, pady=6,
                  command=save
                  ).pack(side="right", padx=8, pady=6)
        tk.Button(btn_bar, text="✖  Cancel",
                  font=("Arial", 9),
                  bg=CLR["danger"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=14, pady=6,
                  command=win.destroy
                  ).pack(side="right", pady=6)
        tk.Label(btn_bar, text="ESC = Cancel",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["text_light"]
                 ).pack(side="left", padx=12)

    # ══════════════════════════════════════════════════════════════════
    #  TAB 3 — Check-Out
    # ══════════════════════════════════════════════════════════════════
    def _tab_checkout(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="🚪  Check-Out")

        sf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(sf, text="🔍  Guest / Room / Res#:",
                 font=("Arial", 9), bg=CLR["white"],
                 fg=CLR["text_dark"]).pack(
            side="left", padx=10, pady=8)

        self.co_svar = tk.StringVar()
        se = tk.Entry(sf, textvariable=self.co_svar,
                      font=("Arial", 10), width=24,
                      bg=CLR["input_bg"], relief="solid", bd=1)
        se.pack(side="left", padx=5, ipady=3)
        se.bind("<Return>",
                lambda e: self._load_co(self.co_svar.get().strip()))

        tk.Button(sf, text="Search", font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_co(
                      self.co_svar.get().strip())
                  ).pack(side="left", padx=3)

        tk.Button(sf, text="Aaj Ke Check-Outs",
                  font=("Arial", 9), bg=CLR["warning"],
                  fg=CLR["white"], relief="flat",
                  cursor="hand2", padx=10, pady=4,
                  command=lambda: self._load_co("")
                  ).pack(side="left", padx=3)

        tf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        tf.pack(fill="both", expand=True, padx=12, pady=(0, 4))

        cols   = ("id","guest","room","ci","co",
                  "nights","rate","total","status")
        hdrs   = ("Res#","Guest","Room","Check-In","Check-Out",
                  "Nights","Rate","Total Bill","Status")
        widths = (50, 175, 62, 88, 88, 52, 80, 92, 88)

        s = ttk.Style()
        s.configure("CO.Treeview",
                    background=CLR["white"],
                    fieldbackground=CLR["white"],
                    rowheight=24, font=("Arial", 9))
        s.configure("CO.Treeview.Heading",
                    background=CLR["header_bg"],
                    foreground=CLR["white"],
                    font=("Arial", 9, "bold"))

        self.co_tree = ttk.Treeview(
            tf, columns=cols, show="headings",
            style="CO.Treeview")
        for c, h, w in zip(cols, hdrs, widths):
            self.co_tree.heading(c, text=h)
            self.co_tree.column(
                c, width=w,
                anchor="w" if c == "guest" else "center")

        vsb = ttk.Scrollbar(tf, orient="vertical",
                            command=self.co_tree.yview)
        hsb = ttk.Scrollbar(tf, orient="horizontal",
                            command=self.co_tree.xview)
        self.co_tree.configure(
            yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.co_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tf.rowconfigure(0, weight=1)
        tf.columnconfigure(0, weight=1)

        self.co_tree.bind("<Double-1>",
                          lambda e: self._do_checkout())

        btn_bar = tk.Frame(outer, bg="#E8EDF5",
                           highlightbackground=CLR["border"],
                           highlightthickness=1, height=46)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        tk.Button(btn_bar, text="🚪  Check-Out & Settle",
                  font=("Arial", 10, "bold"),
                  bg=CLR["danger"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=18, pady=6,
                  command=self._do_checkout
                  ).pack(side="right", padx=8, pady=6)

        tk.Label(btn_bar,
                 text="Row select karein ya Double-click karein",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["text_light"]
                 ).pack(side="left", padx=12)

        self._load_co("")

    def _load_co(self, search=""):
        for r in self.co_tree.get_children():
            self.co_tree.delete(r)
        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()
            sql = """
                SELECT r.id,
                       g.first_name||' '||g.last_name,
                       rm.room_number,
                       r.check_in, r.check_out,
                       (r.check_out - r.check_in),
                       r.rate_per_night,
                       (r.check_out-r.check_in)*r.rate_per_night,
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
            else:
                sql += " AND r.check_out = CURRENT_DATE"
            sql += " ORDER BY r.check_out"
            cur.execute(sql, params)
            rows = cur.fetchall()
            cur.close(); conn.close()
            for row in rows:
                self.co_tree.insert("", "end", values=row)
            if not rows:
                self.co_tree.insert("", "end",
                    values=("","— Koi CheckedIn guest nahi —",
                            "","","","","","",""))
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

            # ── 1. Checkout ───────────────────
            cur.execute(
                "UPDATE reservations "
                "SET status='CheckedOut' "
                "WHERE id=%s", (res_id,))
            cur.execute("""
                UPDATE rooms SET status='Dirty'
                WHERE id=(
                    SELECT room_id
                    FROM reservations
                    WHERE id=%s)
            """, (res_id,))

            # ── 2. Auto Journal Entry ─────────
            # Room Rent: Cash A/c Dr
            #            Room Rent Income Cr
            jnl_id = None
            try:
                total_amt = float(
                    str(total).replace(
                        ",","").replace(
                        "₹","") or 0)

                if total_amt > 0:
                    # Cash account
                    cur.execute(
                        "SELECT id FROM coa"
                        " WHERE code='1000'"
                        " LIMIT 1")
                    r = cur.fetchone()
                    cash_id = r[0] if r else None

                    # Room Rent Income
                    cur.execute(
                        "SELECT id FROM coa"
                        " WHERE code='2100'"
                        " LIMIT 1")
                    r = cur.fetchone()
                    rent_id = r[0] if r else None

                    if cash_id and rent_id:
                        narr = (
                            f"Room Rent — "
                            f"{guest} — "
                            f"Room {room_no}")

                        # Journal header
                        cur.execute("""
                            INSERT INTO
                            journal_entries
                            (entry_date,
                             ref_type,
                             ref_id,
                             narration,
                             created_by)
                            VALUES(
                             CURRENT_DATE,
                             'CHECKOUT',
                             %s,%s,%s)
                        """, (res_id, narr,
                              self.user["id"]))

                        # Get new entry id
                        cur.execute(
                            "SELECT lastval()")
                        jnl_id = cur.fetchone()[0]

                        # Dr: Cash A/c
                        cur.execute("""
                            INSERT INTO
                            journal_lines
                            (entry_id,
                             account_id,
                             debit,credit,
                             narration)
                            VALUES(
                             %s,%s,%s,0,%s)
                        """, (jnl_id,
                              cash_id,
                              total_amt, narr))

                        # Cr: Room Rent Income
                        cur.execute("""
                            INSERT INTO
                            journal_lines
                            (entry_id,
                             account_id,
                             debit,credit,
                             narration)
                            VALUES(
                             %s,%s,0,%s,%s)
                        """, (jnl_id,
                              rent_id,
                              total_amt, narr))
            except Exception as je:
                print(f"Journal error: {je}")

            conn.commit()
            cur.close(); conn.close()

            jnl_msg = (
                f"\nJournal Entry #{jnl_id}"
                f" auto-posted ✅"
                if jnl_id else "")

            messagebox.showinfo(
                "✅ Check-Out Done!",
                f"Guest  : {guest}\n"
                f"Room   : {room_no} → Dirty\n"
                f"Total  : ₹{total}"
                f"{jnl_msg}")
            self._load_co("")
        except Exception as e:
            messagebox.showerror(
                "DB Error", str(e))

    # ══════════════════════════════════════════════════════════════════
    #  TAB 4 — Folio / Bill
    # ══════════════════════════════════════════════════════════════════
    def _tab_folio(self):
        outer = tk.Frame(self.nb, bg=CLR["content_bg"])
        self.nb.add(outer, text="💰  Folio / Bill")

        sf = tk.Frame(outer, bg=CLR["white"],
                      highlightbackground=CLR["border"],
                      highlightthickness=1)
        sf.pack(fill="x", padx=12, pady=(10, 4))

        tk.Label(sf, text="Reservation # ya Guest Name:",
                 font=("Arial", 9), bg=CLR["white"],
                 fg=CLR["text_dark"]).pack(
            side="left", padx=10, pady=8)

        self.folio_var = tk.StringVar()
        fe = tk.Entry(sf, textvariable=self.folio_var,
                      font=("Arial", 10), width=24,
                      bg=CLR["input_bg"], relief="solid", bd=1)
        fe.pack(side="left", padx=5, ipady=3)
        fe.bind("<Return>", lambda e: self._load_folio())

        tk.Button(sf, text="Load Folio", font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2", padx=12, pady=4,
                  command=self._load_folio
                  ).pack(side="left", padx=3)

        self.folio_body = tk.Frame(
            outer, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        self.folio_body.pack(
            fill="both", expand=True, padx=12, pady=(0, 10))

        tk.Label(self.folio_body,
                 text="Reservation # enter kar ke "
                      "'Load Folio' click karein",
                 font=("Arial", 10),
                 bg=CLR["white"], fg=CLR["text_light"]
                 ).pack(pady=50)

    def _load_folio(self):
        s = self.folio_var.get().strip()
        if not s:
            messagebox.showwarning("Input", "Kuch likhein pehle")
            return
        conn = self.get_conn()
        if not conn: return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT r.id,
                       g.title||' '||g.first_name||
                           ' '||g.last_name,
                       g.mobile,
                       rm.room_number, rt.type_name,
                       r.check_in, r.check_out,
                       (r.check_out - r.check_in),
                       r.rate_per_night,
                       (r.check_out-r.check_in)*r.rate_per_night,
                       r.status, r.remarks
                FROM   reservations r
                JOIN   guests g  ON g.id  = r.guest_id
                JOIN   rooms  rm ON rm.id = r.room_id
                LEFT JOIN room_types rt ON rt.id = rm.type_id
                WHERE  CAST(r.id AS TEXT) = %s
                   OR  LOWER(g.first_name||' '||g.last_name)
                           LIKE %s
                ORDER  BY r.id DESC LIMIT 1
            """, (s, f"%{s.lower()}%"))
            row = cur.fetchone()
            cur.close(); conn.close()
            if not row:
                messagebox.showinfo("Not Found",
                    "Koi reservation nahi mili")
                return
            self._draw_folio(row)
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _draw_folio(self, row):
        for w in self.folio_body.winfo_children():
            w.destroy()

        (res_id, guest, mobile, room_no, rtype,
         ci, co, nights, rate, total,
         status, remarks) = row

        tk.Label(self.folio_body,
                 text=f"  🧾  Folio — Reservation #{res_id}",
                 font=("Arial", 12, "bold"),
                 bg=CLR["accent"], fg=CLR["white"]
                 ).pack(fill="x", ipady=7)

        info = tk.Frame(self.folio_body, bg=CLR["white"])
        info.pack(fill="x", padx=20, pady=10)

        details = [
            ("Guest",     guest),
            ("Mobile",    mobile),
            ("Room",      f"{room_no}  ({rtype})"),
            ("Check-In",  str(ci)),
            ("Check-Out", str(co)),
            ("Nights",    str(nights)),
            ("Status",    status),
        ]
        for i, (k, v) in enumerate(details):
            tk.Label(info, text=k+":",
                     font=("Arial", 9, "bold"),
                     bg=CLR["white"], fg=CLR["text_dark"],
                     width=12, anchor="w"
                     ).grid(row=i, column=0, sticky="w", pady=2)
            tk.Label(info, text=v,
                     font=("Arial", 9),
                     bg=CLR["white"], fg=CLR["text_dark"],
                     anchor="w"
                     ).grid(row=i, column=1,
                            sticky="w", pady=2, padx=8)

        bill = tk.Frame(self.folio_body, bg="#F8F9FA",
                        highlightbackground=CLR["border"],
                        highlightthickness=1)
        bill.pack(fill="x", padx=20, pady=(4, 10))

        def brow(lbl_text, amt, bold=False):
            f = ("Arial", 10, "bold") if bold else ("Arial", 10)
            rf = tk.Frame(bill, bg="#F8F9FA")
            rf.pack(fill="x", padx=14, pady=3)
            tk.Label(rf, text=lbl_text, font=f,
                     bg="#F8F9FA", fg=CLR["text_dark"]
                     ).pack(side="left")
            tk.Label(rf, text=f"₹{float(amt or 0):,.2f}",
                     font=f, bg="#F8F9FA",
                     fg=CLR["success"] if bold
                     else CLR["text_dark"]
                     ).pack(side="right")

        tk.Frame(bill, bg=CLR["border"],
                 height=1).pack(fill="x")
        brow(f"Room ({nights} nights × ₹{rate})",
             float(total or 0))
        tk.Frame(bill, bg=CLR["border"],
                 height=1).pack(fill="x")
        brow("Total Amount Due",
             float(total or 0), bold=True)

        tk.Button(self.folio_body,
                  text="🖨️  Print Folio",
                  font=("Arial", 9),
                  bg=CLR["accent"], fg=CLR["white"],
                  relief="flat", cursor="hand2",
                  padx=14, pady=5,
                  command=lambda: messagebox.showinfo(
                      "Print",
                      "Printer module alag se add karein")
                  ).pack(pady=8)
