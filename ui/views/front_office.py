"""Ported HMS module — adapted for modular SQLite HMS."""
from database import get_conn
from ui.styles import CLR
from ui.styles import CLR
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
from tkinter import ttk, messagebox, simpledialog
from datetime import date, datetime, timedelta


# ─────────────────────────────────────────────────────────────────────────────
#  Entry point
# ─────────────────────────────────────────────────────────────────────────────
def show(parent, current_user, get_conn, load_reservation_id=None):
    # Pehle se exist karta hai to destroy mat karo — sirf raise karo
    for child in parent.winfo_children():
        child.destroy()
    FrontOfficeFrame(parent, current_user, get_conn, load_reservation_id)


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
                    sticky="w", padx=(6, 3), pady=(4, 0))


def entry(parent, var, row, col, width=13, colspan=1, state="normal"):
    e = tk.Entry(parent, textvariable=var,
                 font=("Arial", 9), width=width,
                 bg=CLR["input_bg"], fg=CLR["text_dark"],
                 relief="solid", bd=1, state=state)
    e.grid(row=row, column=col, columnspan=colspan,
           sticky="ew", padx=(6, 3), pady=(0, 2))
    return e


def combo(parent, var, values, row, col, width=12, colspan=1):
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
    f.pack(fill="x", padx=10, pady=(0, 2))
    return f


# ─────────────────────────────────────────────────────────────────────────────
#  Main Frame
# ─────────────────────────────────────────────────────────────────────────────
class FrontOfficeFrame:

    def __init__(self, parent, user, get_conn, load_reservation_id=None):
        self.parent   = parent
        self.user     = user
        self.get_conn = get_conn

        # ESC bind on this module's parent — close module and return to Dashboard
        try:
            self.parent.bind("<Escape>", self._esc_exit)
        except Exception:
            pass

        self._build()

        self._loaded_reservation_id = None
        self._loaded_guest_id = None
        self._reservation_ids = []
        self._reservation_index = -1

        # If requested, auto-load the folio for the reservation id
        try:
            if load_reservation_id:
                self.folio_var.set(str(load_reservation_id))
                self._load_folio()
        except Exception:
            pass

    def _esc_exit(self, event=None):
        """Close this module and return to dashboard instead of exiting app."""
        if not messagebox.askyesno("Close View",
                "Close this view and return to Dashboard?",
                icon="question"):
            return
        try:
            # Clear module UI
            for ch in self.parent.winfo_children():
                ch.destroy()
            # Try to load dashboard
            from ui.navigation import load_module
            show_fn = load_module('dashboard')
            if show_fn:
                show_fn(self.parent, self.user, self.get_conn)
        except Exception:
            # As a fallback, do nothing (module closed)
            pass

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
        btn_bar = tk.Frame(outer, bg=CLR["alt"],
                           highlightbackground=CLR["border"],
                           highlightthickness=1, height=48)
        btn_bar.pack(side="bottom", fill="x")
        btn_bar.pack_propagate(False)

        button_frame = tk.Frame(btn_bar, bg=CLR["alt"])
        button_frame.pack(side="top", fill="x", padx=8, pady=(6, 4))

        buttons = [

            ("➕ New", self._clear_form, CLR["accent"]),
            ("💾 Save", self._save_reservation, CLR["success"]),
            ("✏️ Edit", self._edit_reservation, CLR["warning"]),
            ("🗑 Delete", self._delete_reservation, CLR["danger"]),
            ("🔎 Find", self._find_reservation, CLR["accent"]),
            ("⏮ Prev", self._prev_reservation, CLR["accent"]),
            ("⏭ Next", self._next_reservation, CLR["accent"]),
            ("🔄 Refresh", self._refresh_form, CLR["accent"]),
            ("🚪 Exit", self._esc_exit, CLR["danger"]),
        ]

        for index, (text, cmd, bg) in enumerate(buttons):
            #row = index // 5
            #col = index % 5
            row = 0
            col = index

            relief = "raised" if text.startswith("➕") else "flat"
            bd = 3 if text.startswith("➕") else 0
            btn = tk.Button(button_frame, text=text,
                            font=("Arial", 9, "bold"),
                            bg=bg, fg=CLR["white"],
                            relief=relief, bd=bd, cursor="hand2",
                            width=12,padx=4, pady=3,
                            command=cmd)
            btn.grid(row=row, column=col, padx=4, pady=3, sticky="ew")

        for col in range(5):
            button_frame.columnconfigure(col, weight=1)

        tk.Label(btn_bar,
                 text="Enter → Next Field  |  ESC → Close",
                 font=("Arial", 8, "italic"),
                 bg=CLR["alt"], fg=CLR["text_light"]
                 ).pack(side="bottom", fill="x", padx=10, pady=(0, 6))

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
        e_fname  = entry(gf, self.v_fname,  1, 1, width=11)
        e_lname  = entry(gf, self.v_lname,  1, 2, width=11)
        e_mobile = entry(gf, self.v_mobile, 1, 3, width=9)
        e_email  = entry(gf, self.v_email,  1, 4, width=12)
        e_company= entry(gf, self.v_company,1, 5, width=12)

        # Row 2 labels
        lbl(gf, "ID Type",        2, 0)
        lbl(gf, "ID Number",      2, 1)
        lbl(gf, "Nationality",    2, 2)
        lbl(gf, "GST Number",     2, 3)
        lbl(gf, "State Name",     2, 4)
        lbl(gf, "Company Addr",   2, 5)

        # Row 3 widgets
        self.v_idtype     = tk.StringVar()
        self.v_idno       = tk.StringVar()
        self.v_nation     = tk.StringVar(value="Indian")
        self.v_gst        = tk.StringVar()
        self.v_state      = tk.StringVar()
        self.v_company_addr = tk.StringVar()
        self.v_addr       = tk.StringVar()

        cb_idtype= combo(gf, self.v_idtype,
                         ["Aadhaar","PAN","Passport",
                          "Driving Licence","Other"],
                         3, 0, width=11)
        e_idno   = entry(gf, self.v_idno,   3, 1, width=12)
        cb_nation = combo(gf, self.v_nation,
                          ["Indian", "Foreign National"],
                          3, 2, width=12)
        e_gst    = entry(gf, self.v_gst,    3, 3, width=12)
        e_state  = entry(gf, self.v_state,  3, 4, width=10)
        e_comp_addr = entry(gf, self.v_company_addr, 3, 5, width=14)

        lbl(gf, "Address", 4, 0, colspan=1)
        e_addr = entry(gf, self.v_addr, 5, 0, width=28, colspan=6)

        self.foreign_frame = tk.Frame(gf, bg=CLR["white"])
        self.foreign_frame.grid(row=6, column=0, columnspan=6,
                                sticky="ew", padx=8, pady=(4, 3))
        self.foreign_frame.columnconfigure(0, weight=1)
        self.foreign_frame.columnconfigure(1, weight=1)
        self.foreign_frame.columnconfigure(2, weight=1)
        self.foreign_frame.columnconfigure(3, weight=1)
        self.foreign_frame.columnconfigure(4, weight=1)
        self.foreign_frame.columnconfigure(5, weight=1)

        lbl(self.foreign_frame, "Passport No",          0, 0)
        lbl(self.foreign_frame, "Issue Date",           0, 1)
        lbl(self.foreign_frame, "Expiry Date",          0, 2)
        lbl(self.foreign_frame, "Place of Issue",      0, 3)
        lbl(self.foreign_frame, "Visa No",              0, 4)
        lbl(self.foreign_frame, "Visa Issue",          0, 5)

        self.v_passport_no     = tk.StringVar()
        self.v_passport_issue  = tk.StringVar()
        self.v_passport_expiry = tk.StringVar()
        self.v_passport_place  = tk.StringVar()
        self.v_visa_no         = tk.StringVar()
        self.v_visa_issue      = tk.StringVar()
        self.v_visa_expiry     = tk.StringVar()
        self.v_visa_place      = tk.StringVar()
        self.v_accompany       = tk.StringVar()

        entry(self.foreign_frame, self.v_passport_no,     1, 0, width=13)
        entry(self.foreign_frame, self.v_passport_issue,  1, 1, width=9)
        entry(self.foreign_frame, self.v_passport_expiry, 1, 2, width=9)
        entry(self.foreign_frame, self.v_passport_place,  1, 3, width=11)
        entry(self.foreign_frame, self.v_visa_no,         1, 4, width=9)
        entry(self.foreign_frame, self.v_visa_issue,      1, 5, width=9)

        lbl(self.foreign_frame, "Visa Expiry", 2, 0)
        lbl(self.foreign_frame, "Visa Place",  2, 1)
        lbl(self.foreign_frame, "Accompanying",2, 2)
        entry(self.foreign_frame, self.v_visa_expiry,  3, 0, width=9)
        entry(self.foreign_frame, self.v_visa_place,   3, 1, width=10)
        entry(self.foreign_frame, self.v_accompany,    3, 2, width=14, colspan=4)

        self._toggle_foreign_fields()
        cb_nation.bind("<<ComboboxSelected>>",
                        lambda e: self._toggle_foreign_fields())

        # ── Booking Details ───────────────────────────────────────────────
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

        e_ci  = entry(bf, self.v_checkin,  1, 0, width=10)
        e_co  = entry(bf, self.v_checkout, 1, 1, width=10)
        e_adu = entry(bf, self.v_adults,   1, 2, width=5)
        e_chi = entry(bf, self.v_children, 1, 3, width=5)

        # Room type combo — rate map bhi load hota hai
        rtypes = self._get_room_types()
        self.cb_rtype = combo(bf, self.v_rtype,
                              rtypes,
                              1, 4, width=12)
        self.cb_rtype.bind(
            "<<ComboboxSelected>>",
            self._on_rtype_change)

        self.cb_room = combo(bf, self.v_room, [],
                             1, 5, width=8)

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

        e_rate = entry(bf, self.v_rate,    3, 0, width=7)
        e_adv  = entry(bf, self.v_advance, 3, 1, width=7)
        cb_meal= combo(bf, self.v_meal,
                       ["EP","CP","MAP","AP"],
                       3, 2, width=5)
        cb_mop = combo(bf, self.v_mop,
                       ["Cash","Card","UPI","Company"],
                       3, 3, width=7)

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
            e_idno, cb_nation, e_addr,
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

            if self._loaded_guest_id:
                guest_id = self._loaded_guest_id
                cur.execute("""
                    UPDATE guests
                    SET title=%s, first_name=%s, last_name=%s,
                        mobile=%s, email=%s, id_type=%s,
                        id_number=%s, nationality=%s,
                        address=%s, company=%s,
                        gst_number=%s, state_name=%s,
                        company_address=%s,
                        passport_number=%s,
                        passport_issue_date=%s,
                        passport_expiry_date=%s,
                        passport_place=%s,
                        visa_number=%s,
                        visa_issue_date=%s,
                        visa_expiry_date=%s,
                        visa_place=%s,
                        accompanying_person=%s
                    WHERE id=%s
                """, (
                    self.v_title.get(), fname, lname,
                    mobile,
                    self.v_email.get().strip(),
                    self.v_idtype.get(),
                    self.v_idno.get().strip(),
                    self.v_nation.get().strip(),
                    self.v_addr.get().strip(),
                    self.v_company.get().strip(),
                    self.v_gst.get().strip(),
                    self.v_state.get().strip(),
                    self.v_company_addr.get().strip(),
                    self.v_passport_no.get().strip(),
                    self.v_passport_issue.get().strip(),
                    self.v_passport_expiry.get().strip(),
                    self.v_passport_place.get().strip(),
                    self.v_visa_no.get().strip(),
                    self.v_visa_issue.get().strip(),
                    self.v_visa_expiry.get().strip(),
                    self.v_visa_place.get().strip(),
                    self.v_accompany.get().strip(),
                    self._loaded_guest_id))
            else:
                cur.execute(
                    "SELECT id FROM guests WHERE mobile=%s", (mobile,))
                ex = cur.fetchone()
                if ex:
                    guest_id = ex[0]
                    cur.execute("""
                        UPDATE guests
                        SET title=%s, first_name=%s, last_name=%s,
                            email=%s, id_type=%s, id_number=%s,
                            nationality=%s, address=%s, company=%s,
                            gst_number=%s, state_name=%s,
                            company_address=%s,
                            passport_number=%s,
                            passport_issue_date=%s,
                            passport_expiry_date=%s,
                            passport_place=%s,
                            visa_number=%s,
                            visa_issue_date=%s,
                            visa_expiry_date=%s,
                            visa_place=%s,
                            accompanying_person=%s
                        WHERE id=%s
                    """, (
                        self.v_title.get(), fname, lname,
                        self.v_email.get().strip(),
                        self.v_idtype.get(),
                        self.v_idno.get().strip(),
                        self.v_nation.get().strip(),
                        self.v_addr.get().strip(),
                        self.v_company.get().strip(),
                        self.v_gst.get().strip(),
                        self.v_state.get().strip(),
                        self.v_company_addr.get().strip(),
                        self.v_passport_no.get().strip(),
                        self.v_passport_issue.get().strip(),
                        self.v_passport_expiry.get().strip(),
                        self.v_passport_place.get().strip(),
                        self.v_visa_no.get().strip(),
                        self.v_visa_issue.get().strip(),
                        self.v_visa_expiry.get().strip(),
                        self.v_visa_place.get().strip(),
                        self.v_accompany.get().strip(),
                        guest_id))
                else:
                    cur.execute("""
                        INSERT INTO guests
                            (title, first_name, last_name, mobile,
                             email, id_type, id_number,
                             nationality, address, company,
                             gst_number, state_name, company_address,
                             passport_number, passport_issue_date,
                             passport_expiry_date, passport_place,
                             visa_number, visa_issue_date,
                             visa_expiry_date, visa_place,
                             accompanying_person)
                        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                        RETURNING id
                    """, (
                        self.v_title.get(), fname, lname, mobile,
                        self.v_email.get().strip(),
                        self.v_idtype.get(),
                        self.v_idno.get().strip(),
                        self.v_nation.get().strip(),
                        self.v_addr.get().strip(),
                        self.v_company.get().strip(),
                        self.v_gst.get().strip(),
                        self.v_state.get().strip(),
                        self.v_company_addr.get().strip(),
                        self.v_passport_no.get().strip(),
                        self.v_passport_issue.get().strip(),
                        self.v_passport_expiry.get().strip(),
                        self.v_passport_place.get().strip(),
                        self.v_visa_no.get().strip(),
                        self.v_visa_issue.get().strip(),
                        self.v_visa_expiry.get().strip(),
                        self.v_visa_place.get().strip(),
                        self.v_accompany.get().strip()))
                    guest_id = cur.fetchone()[0]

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

            if self._loaded_reservation_id:
                cur.execute(
                    "SELECT room_id FROM reservations WHERE id=%s",
                    (self._loaded_reservation_id,))
                prev_room = cur.fetchone()
                prev_room_id = prev_room[0] if prev_room else None

                cur.execute("""
                    UPDATE reservations
                    SET guest_id=%s, room_id=%s, check_in=%s,
                        check_out=%s, adults=%s, children=%s,
                        rate_per_night=%s, remarks=%s
                    WHERE id=%s
                """, (
                    guest_id, room_id, ci, co,
                    int(self.v_adults.get()   or 1),
                    int(self.v_children.get() or 0),
                    float(rate),
                    self.v_remarks.get("1.0", tk.END).strip(),
                    self._loaded_reservation_id))

                if prev_room_id and prev_room_id != room_id:
                    cur.execute(
                        "UPDATE rooms SET status='Available' WHERE id=%s",
                        (prev_room_id,))
                    cur.execute(
                        "UPDATE rooms SET status='Reserved' WHERE id=%s",
                        (room_id,))
                else:
                    cur.execute(
                        "UPDATE rooms SET status='Reserved' WHERE id=%s",
                        (room_id,))

                conn.commit()
                self._build_reservation_index()
                self._load_reservation_by_id(self._loaded_reservation_id)
                messagebox.showinfo("✅  Updated!",
                    f"Reservation #{self._loaded_reservation_id} update ho gayi!")
            else:
                cur.execute("""
                    INSERT INTO reservations
                        (guest_id, room_id, check_in, check_out,
                         actual_check_in, actual_check_out,
                         adults, children, rate_per_night,
                         remarks, status, created_by)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,'Reserved',%s)
                    RETURNING id
                """, (
                    guest_id, room_id, ci, co,
                    None, None,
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
                self._loaded_reservation_id = res_id
                self._loaded_guest_id = guest_id
                self._build_reservation_index()
                self._load_reservation_by_id(res_id)
                messagebox.showinfo("✅  Saved!",
                    f"Reservation #{res_id} save ho gayi!\n\n"
                    f"Guest : {self.v_title.get()} {fname} {lname}\n"
                    f"Room  : {room_no}\n"
                    f"Dates : {ci}  →  {co}")
                return

            self._loaded_guest_id = guest_id
            cur.close(); conn.close()

        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def _clear_form(self):
        for v in [self.v_fname, self.v_lname, self.v_mobile,
                  self.v_email, self.v_company, self.v_idno,
                  self.v_addr, self.v_gst, self.v_state,
                  self.v_company_addr, self.v_passport_no,
                  self.v_passport_issue, self.v_passport_expiry,
                  self.v_passport_place, self.v_visa_no,
                  self.v_visa_issue, self.v_visa_expiry,
                  self.v_visa_place, self.v_accompany]:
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
        self._loaded_reservation_id = None
        self._loaded_guest_id = None
        self._reservation_index = -1

    def _refresh_form(self):
        if self._loaded_reservation_id:
            self._load_reservation_by_id(self._loaded_reservation_id)
            return
        self._clear_form()
        if hasattr(self, 'cb_rtype') and self.cb_rtype['values']:
            self.v_rtype.set(self.cb_rtype['values'][0])
            self._on_rtype_change(None)

    def _edit_reservation(self):
        if self._loaded_reservation_id:
            messagebox.showinfo("Edit Reservation",
                                f"Reservation #{self._loaded_reservation_id} load ho gaya. Fields edit karein aur Save dabayein.")
            return
        self._find_reservation()

    def _delete_reservation(self):
        if not self._loaded_reservation_id:
            messagebox.showinfo("Delete Reservation",
                                "Koi Reservation select karo pehle.")
            return
        if not messagebox.askyesno("Confirm Delete",
                                   f"Reservation #{self._loaded_reservation_id} delete karna hai?"):
            return
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT room_id FROM reservations WHERE id=%s",
                        (self._loaded_reservation_id,))
            row = cur.fetchone()
            if row:
                cur.execute("UPDATE rooms SET status='Available' WHERE id=%s",
                            (row[0],))
            cur.execute("DELETE FROM reservations WHERE id=%s",
                        (self._loaded_reservation_id,))
            conn.commit()
            cur.close(); conn.close()
            messagebox.showinfo("Deleted",
                                f"Reservation #{self._loaded_reservation_id} delete ho gayi.")
            self._clear_form()
            self._build_reservation_index()
        except Exception as e:
            messagebox.showerror("Database Error", str(e))

    def _find_reservation(self):
        query = simpledialog.askstring("Find Reservation",
                                       "Enter Reservation #, Guest mobile, name, or company:")
        if not query:
            return
        result = self._search_reservations(query.strip())
        if not result:
            messagebox.showinfo("Find Reservation",
                                "Koi matching Reservation nahi mili.")
            return
        self._load_reservation_by_id(result[0])

    def _prev_reservation(self):
        if not self._reservation_ids:
            self._build_reservation_index()
        if not self._reservation_ids:
            messagebox.showinfo("Previous", "Koi Reservation record available nahi hai.")
            return
        if self._reservation_index < 0:
            self._reservation_index = 0
        elif self._reservation_index > 0:
            self._reservation_index -= 1
        else:
            messagebox.showinfo("Previous", "Yeh pehla record hai.")
            return
        self._load_reservation_by_id(self._reservation_ids[self._reservation_index])

    def _next_reservation(self):
        if not self._reservation_ids:
            self._build_reservation_index()
        if not self._reservation_ids:
            messagebox.showinfo("Next", "Koi Reservation record available nahi hai.")
            return
        if self._reservation_index < 0:
            self._reservation_index = 0
        elif self._reservation_index < len(self._reservation_ids) - 1:
            self._reservation_index += 1
        else:
            messagebox.showinfo("Next", "Yeh aakhri record hai.")
            return
        self._load_reservation_by_id(self._reservation_ids[self._reservation_index])

    def _build_reservation_index(self):
        conn = self.get_conn()
        if not conn:
            self._reservation_ids = []
            self._reservation_index = -1
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT id FROM reservations ORDER BY id")
            self._reservation_ids = [r[0] for r in cur.fetchall()]
            if self._loaded_reservation_id in self._reservation_ids:
                self._reservation_index = self._reservation_ids.index(self._loaded_reservation_id)
            elif self._reservation_ids:
                self._reservation_index = 0
            else:
                self._reservation_index = -1
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _search_reservations(self, term):
        conn = self.get_conn()
        if not conn:
            return []
        try:
            cur = conn.cursor()
            like = f"%{term}%"
            cur.execute("""
                SELECT r.id
                FROM reservations r
                JOIN guests g ON g.id = r.guest_id
                JOIN rooms rm ON rm.id = r.room_id
                WHERE CAST(r.id AS TEXT) LIKE ?
                   OR g.mobile LIKE ?
                   OR LOWER(g.first_name || ' ' || g.last_name) LIKE LOWER(?)
                   OR LOWER(g.first_name) LIKE LOWER(?)
                   OR LOWER(g.last_name) LIKE LOWER(?)
                   OR LOWER(g.company) LIKE LOWER(?)
                ORDER BY r.id
            """, (like, like, like, like, like, like))
            return [row[0] for row in cur.fetchall()]
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _load_reservation_by_id(self, reservation_id):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT r.id, r.guest_id, r.room_id,
                       r.check_in, r.check_out,
                       r.adults, r.children, r.rate_per_night,
                       r.remarks,
                       g.title, g.first_name, g.last_name,
                       g.mobile, g.email, g.company,
                       g.id_type, g.id_number, g.nationality,
                       g.address, g.gst_number, g.state_name,
                       g.company_address, g.passport_number,
                       g.passport_issue_date, g.passport_expiry_date,
                       g.passport_place, g.visa_number,
                       g.visa_issue_date, g.visa_expiry_date,
                       g.visa_place, g.accompanying_person,
                       rm.room_number, rt.type_name
                FROM reservations r
                JOIN guests g ON g.id = r.guest_id
                JOIN rooms rm ON rm.id = r.room_id
                LEFT JOIN room_types rt ON rt.id = rm.type_id
                WHERE r.id = ?
            """, (reservation_id,))
            row = cur.fetchone()
            if not row:
                messagebox.showwarning("Not Found",
                                       f"Reservation #{reservation_id} nahi mila.")
                return
            self._loaded_reservation_id = row[0]
            self._loaded_guest_id = row[1]
            self.v_checkin.set(row[3] or "")
            self.v_checkout.set(row[4] or "")
            self.v_adults.set(str(row[5] or 1))
            self.v_children.set(str(row[6] or 0))
            self.v_rate.set(str(row[7] or 0))
            self.v_remarks.delete("1.0", tk.END)
            self.v_remarks.insert("1.0", row[8] or "")
            self.v_title.set(row[9] or "Mr.")
            self.v_fname.set(row[10] or "")
            self.v_lname.set(row[11] or "")
            self.v_mobile.set(row[12] or "")
            self.v_email.set(row[13] or "")
            self.v_company.set(row[14] or "")
            self.v_idtype.set(row[15] or "")
            self.v_idno.set(row[16] or "")
            self.v_nation.set(row[17] or "Indian")
            self.v_addr.set(row[18] or "")
            self.v_gst.set(row[19] or "")
            self.v_state.set(row[20] or "")
            self.v_company_addr.set(row[21] or "")
            self.v_passport_no.set(row[22] or "")
            self.v_passport_issue.set(row[23] or "")
            self.v_passport_expiry.set(row[24] or "")
            self.v_passport_place.set(row[25] or "")
            self.v_visa_no.set(row[26] or "")
            self.v_visa_issue.set(row[27] or "")
            self.v_visa_expiry.set(row[28] or "")
            self.v_visa_place.set(row[29] or "")
            self.v_accompany.set(row[30] or "")
            room_number = row[31] or ""
            room_type = row[32] or ""
            if hasattr(self, 'cb_rtype') and room_type:
                if room_type in self.cb_rtype['values']:
                    self.v_rtype.set(room_type)
                    self._on_rtype_change(None)
                    if room_number in self.cb_room['values']:
                        self.v_room.set(room_number)
                    else:
                        self.v_room.set(room_number)
                else:
                    self.v_rtype.set(room_type)
                    self.cb_room['values'] = [room_number]
                    self.v_room.set(room_number)
            else:
                self.v_room.set(room_number)
            self._build_reservation_index()
            if self._loaded_reservation_id in self._reservation_ids:
                self._reservation_index = self._reservation_ids.index(self._loaded_reservation_id)
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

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
                  relief="flat", cursor="hand2",width=9, padx=8, pady=3,
                  command=self._walkin_window
                  ).pack(side="right", pady=6)

        tk.Label(btn_bar,
                 text="Row select karein ya Double-click karein",
                 font=("Arial", 8, "italic"),
                 bg="#E8EDF5", fg=CLR["text_light"]
                 ).pack(side="left", padx=12)

        self._load_ci("")

    def _toggle_foreign_fields(self):
        if self.v_nation.get() == "Foreign National":
            self.foreign_frame.grid()
        else:
            self.foreign_frame.grid_remove()

    def _load_ci(self, search=""):
        for r in self.ci_tree.get_children():
            self.ci_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            messagebox.showerror("DB Error", "Database connection failed")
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
                WHERE  r.status IN ('Reserved','CheckedIn','Checked-in')
            """
            params = []
            if search:
                sql += """ AND (
                    LOWER(g.first_name||' '||g.last_name) LIKE %s
                    OR LOWER(g.first_name) LIKE %s
                    OR LOWER(g.last_name) LIKE %s
                    OR g.mobile           LIKE %s
                    OR CAST(r.id AS TEXT) LIKE %s)"""
                s = f"%{search.lower()}%"
                params = [s, s, s, s, s]
            sql += " ORDER BY r.check_in ASC LIMIT 200"
            print(f"[DEBUG] Check-in SQL: {sql}")
            print(f"[DEBUG] Params: {params}")
            cur.execute(sql, params)
            rows = cur.fetchall()
            print(f"[DEBUG] Found {len(rows)} reservations")
            cur.close(); conn.close()

            if len(rows) == 0:
                print("[DEBUG] No reservations found - checking total count...")
                conn2 = self.get_conn()
                if conn2:
                    try:
                        cur2 = conn2.cursor()
                        cur2.execute("SELECT COUNT(*) FROM reservations")
                        total = cur2.fetchone()[0]
                        cur2.execute("SELECT COUNT(*) FROM reservations WHERE status IN ('Reserved','CheckedIn','Checked-in')")
                        active = cur2.fetchone()[0]
                        print(f"[DEBUG] Total reservations: {total}, Active (Reserved/CheckedIn): {active}")
                        messagebox.showwarning("Debug Info", 
                            f"No matching reservations found.\n\n"
                            f"Total in DB: {total}\n"
                            f"Active (Reserved/CheckedIn): {active}")
                        cur2.close(); conn2.close()
                    except Exception as e:
                        print(f"[DEBUG] Count query error: {e}")

            for row in rows:
                status = str(row[9] or "")
                tag = "done" if status.lower().replace('-', '') == "checkedin" else ""
                self.ci_tree.insert("", "end",
                                    values=list(row), tags=(tag,))
            self.ci_tree.tag_configure(
                "done", background="#D5F5E3")
            if not rows:
                self.ci_tree.insert("", "end",
                    values=("", "— Koi reservation nahi mili —",
                            "", "", "", "", "", "", "", ""))
        except Exception as e:
            print(f"[DEBUG] Exception in _load_ci: {e}")
            messagebox.showerror("DB Error", f"Check-in load error:\n{str(e)}")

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
        if status.lower().replace('-', '') == "checkedin":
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
                "UPDATE reservations SET status='CheckedIn', actual_check_in=datetime('now','localtime') "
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

        cols   = ("id","folio","guest","room","ci","co",
                  "nights","rate","total","status")
        hdrs   = ("Res#","Bill#","Guest","Room","Check-In","Check-Out",
                  "Nights","Rate","Total Bill","Status")
        widths = (50, 80, 150, 62, 88, 88, 52, 80, 92, 88)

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
        self.co_tree.bind("<<TreeviewSelect>>",
                          lambda e: self._show_co_details())

        self.co_detail_frame = tk.Frame(
            outer, bg=CLR["white"],
            highlightbackground=CLR["border"],
            highlightthickness=1)
        self.co_detail_frame.pack(fill="x", padx=12, pady=(0, 4))

        tk.Label(self.co_detail_frame,
                 text="Checkout Details",
                 font=("Arial", 10, "bold"),
                 bg=CLR["white"],
                 fg=CLR["accent"]
                 ).pack(anchor="w", padx=10, pady=(8, 0))

        detail_inner = tk.Frame(self.co_detail_frame, bg=CLR["white"])
        detail_inner.pack(fill="x", padx=10, pady=8)

        self.co_detail_labels = {}
        detail_keys = [
            ("Res#", "res_id"),
            ("Bill#", "folio"),
            ("Guest", "guest"),
            ("Room", "room"),
            ("Check-In", "ci"),
            ("Check-Out", "co"),
            ("Nights", "nights"),
            ("Rate", "rate"),
            ("Total", "total"),
            ("Status", "status"),
        ]
        for i, (label_text, key) in enumerate(detail_keys):
            tk.Label(detail_inner, text=label_text + ":",
                     font=("Arial", 9, "bold"),
                     bg=CLR["white"], fg=CLR["text_dark"]
                     ).grid(row=i, column=0,
                            sticky="w", pady=2)
            lbl = tk.Label(detail_inner, text="—",
                           font=("Arial", 9),
                           bg=CLR["white"], fg=CLR["text_dark"]
                           )
            lbl.grid(row=i, column=1,
                     sticky="w", pady=2, padx=(8, 0))
            self.co_detail_labels[key] = lbl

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
                       COALESCE(r.folio_no, 'F-'||CAST(r.id AS TEXT)),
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
            sql += " ORDER BY r.id ASC"
            # Replace CURRENT_DATE with SQLite equivalent before execution
            sql = sql.replace("CURRENT_DATE", "DATE('now', 'localtime')")
            print(f"[DEBUG] Check-out SQL: {sql}")
            print(f"[DEBUG] Params: {params}")
            cur.execute(sql, params)
            rows = cur.fetchall()
            print(f"[DEBUG] Found {len(rows)} checkout rows")
            cur.close(); conn.close()

            if len(rows) == 0:
                # show counts for debugging
                conn2 = self.get_conn()
                if conn2:
                    try:
                        cur2 = conn2.cursor()
                        cur2.execute("SELECT COUNT(*) FROM reservations WHERE status='CheckedIn'")
                        chk = cur2.fetchone()[0]
                        cur2.execute("SELECT COUNT(*) FROM reservations")
                        tot = cur2.fetchone()[0]
                        print(f"[DEBUG] CheckedIn count: {chk}, Total reservations: {tot}")
                        messagebox.showwarning("Debug Info",
                            f"No checked-in rows matched.\n\nCheckedIn count: {chk}\nTotal reservations: {tot}")
                        cur2.close(); conn2.close()
                    except Exception as ee:
                        print(f"[DEBUG] Count error: {ee}")

            for row in rows:
                self.co_tree.insert("", "end", values=list(row))
            if not rows:
                self.co_tree.insert("", "end",
                    values=("", "", "— Koi CheckedIn guest nahi —",
                            "", "", "", "", "", "", "", "", ""))
        except Exception as e:
            messagebox.showerror("DB Error", str(e))

    def _show_co_details(self):
        sel = self.co_tree.selection()
        if not sel:
            for lbl in self.co_detail_labels.values():
                lbl.config(text="—")
            return

        vals = self.co_tree.item(sel[0], "values")
        if not vals or len(vals) < 10:
            for lbl in self.co_detail_labels.values():
                lbl.config(text="—")
            return

        detail_map = {
            "res_id": vals[0],
            "folio": vals[1],
            "guest": vals[2],
            "room": vals[3],
            "ci": vals[4],
            "co": vals[5],
            "nights": vals[6],
            "rate": vals[7],
            "total": vals[8],
            "status": vals[9],
        }

        for key, lbl in self.co_detail_labels.items():
            value = detail_map.get(key, "—")
            lbl.config(text=str(value))

    def _do_checkout(self):
        sel = self.co_tree.selection()
        if not sel:
            messagebox.showwarning("Select", "Ek row select karein")
            return
        vals    = self.co_tree.item(sel[0], "values")
        res_id  = vals[0]; guest = vals[2]
        room_no = vals[3]; total = vals[8]
        if not res_id: return

        self._show_co_details()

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
                "SET status='CheckedOut', "
                "actual_check_out=datetime('now','localtime') "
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
                 ).pack(pady=15)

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
