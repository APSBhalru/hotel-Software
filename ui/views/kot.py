"""
KOT & Food Bill Module
Workflow: KOT entry → consolidate bill → collect payment → day close.
"""

import sqlite3
import logging
import tempfile
import platform
import subprocess
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import date
from config.settings import Settings

from database.fb_db import init_fb_db
from ui.styles import CLR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("HMS_KOT")


def show(parent, current_user, get_conn, load_id=None):
    for w in parent.winfo_children():
        w.destroy()
    KOTFrame(parent, current_user, get_conn, load_id)


def get_hotel_info(get_conn):
    info = {"hotel_name": "My Hotel", "address": "", "phone": "", "gstin": ""}
    conn = get_conn()
    if not conn:
        return info
    try:
        cur = conn.cursor()
        cur.execute("SELECT key, value FROM hotel_info")
        for r in cur.fetchall():
            info[r[0]] = r[1]
    except Exception:
        pass
    finally:
        try:
            cur.close()
            conn.close()
        except Exception:
            pass
    return info


def ensure_fb_workflow_tables(get_conn):
    init_fb_db()
    conn = get_conn()
    if not conn:
        return
    try:
        cur = conn.cursor()

        for ddl in (
            """
            CREATE TABLE IF NOT EXISTS coa (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                code TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                type TEXT NOT NULL,
                parent_id INTEGER REFERENCES coa(id),
                is_active INTEGER DEFAULT 1
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS journal_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_date TEXT NOT NULL,
                ref_type TEXT,
                ref_id INTEGER,
                narration TEXT,
                created_by INTEGER,
                created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS journal_lines (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                entry_id INTEGER NOT NULL REFERENCES journal_entries(id),
                account_id INTEGER NOT NULL REFERENCES coa(id),
                debit REAL DEFAULT 0,
                credit REAL DEFAULT 0,
                narration TEXT
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS day_close (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                close_date TEXT UNIQUE NOT NULL,
                closed_by INTEGER,
                closed_at TEXT DEFAULT (CURRENT_TIMESTAMP),
                remarks TEXT
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS fb_bill_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bill_id INTEGER NOT NULL REFERENCES fb_bills(id),
                item_name TEXT NOT NULL,
                qty REAL DEFAULT 1,
                rate REAL DEFAULT 0,
                amount REAL DEFAULT 0
            )
            """,
        ):
            cur.execute(ddl)

        try:
            cur.execute("SELECT bill_id FROM fb_collections LIMIT 1")
        except sqlite3.OperationalError:
            cur.execute(
                "ALTER TABLE fb_collections ADD COLUMN bill_id INTEGER REFERENCES fb_bills(id)"
            )

        conn.commit()
        cur.execute("SELECT COUNT(*) FROM coa")
        if cur.fetchone()[0] == 0:
            accounts = [
                ("1000", "Cash Account", "Asset"),
                ("1100", "Debtors Control", "Asset"),
                ("1200", "Room Debtors", "Asset"),
                ("2000", "Food & Bev Income", "Income"),
                ("2100", "Room Rent Income", "Income"),
                ("3000", "Creditors", "Liability"),
                ("4000", "Salaries Expense", "Expense"),
                ("4100", "Utilities Expense", "Expense"),
            ]
            cur.executemany("INSERT INTO coa (code, name, type) VALUES (?,?,?)", accounts)
        conn.commit()
    except Exception as e:
        logger.error("Error initializing FB workflow tables: %s", e)
    finally:
        try:
            cur.close()
            conn.close()
        except Exception:
            pass


# ══════════════════════════════════════════════
#  Add Item Dialog (dropdown + auto rate/qty)
# ══════════════════════════════════════════════
class AddItemDialog(tk.Toplevel):
    """Select item from dropdown; rate/tax auto-fill; add-more or go to Save."""

    def __init__(self, parent, get_conn, on_add, save_button, is_room_service=False):
        super().__init__(parent)
        self.get_conn = get_conn
        self.on_add = on_add
        self.save_button = save_button
        self.is_room_service = is_room_service
        self._items = {}
        self._labels = []

        self.title("Add KOT Item")
        self.geometry("480x340")
        self.configure(bg=CLR["bg"])
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.update_idletasks()
        x = (self.winfo_screenwidth() - 480) // 2
        y = (self.winfo_screenheight() - 340) // 2
        self.geometry(f"480x340+{x}+{y}")

        self._build()
        self._load_items()
        self.bind("<Escape>", lambda e: self._close_go_save())
        self.protocol("WM_DELETE_WINDOW", self._close_go_save)

    def _build(self):
        hdr = tk.Frame(self, bg=CLR["hdr"], height=42)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="➕ Add Item to KOT",
            font=("Arial", 11, "bold"), bg=CLR["hdr"], fg="white"
        ).pack(side="left", padx=12, pady=8)

        body = tk.Frame(self, bg=CLR["white"], padx=20, pady=16)
        body.pack(fill="both", expand=True, padx=12, pady=12)

        tk.Label(body, text="Select Item:", bg=CLR["white"],
                 font=("Arial", 9, "bold")).grid(row=0, column=0, sticky="w", pady=6)
        self.v_item = tk.StringVar()
        self.cb_item = ttk.Combobox(
            body, textvariable=self.v_item, state="readonly",
            font=("Arial", 10), width=38
        )
        self.cb_item.grid(row=0, column=1, sticky="ew", pady=6)
        self.cb_item.bind("<<ComboboxSelected>>", self._on_item_select)

        fields = [
            ("Quantity:", "v_qty", "1"),
            ("Rate (Rs.):", "v_rate", "0.00"),
            ("Tax %:", "v_tax", "0"),
            ("Amount (Rs.):", "v_amt", "0.00"),
        ]
        self.v_qty = tk.StringVar(value="1")
        self.v_rate = tk.StringVar(value="0.00")
        self.v_tax = tk.StringVar(value="0")
        self.v_amt = tk.StringVar(value="0.00")

        row = 1
        for label, attr, _ in fields:
            tk.Label(body, text=label, bg=CLR["white"],
                     font=("Arial", 9, "bold")).grid(row=row, column=0, sticky="w", pady=5)
            readonly = attr in ("v_rate", "v_tax", "v_amt")
            ent = tk.Entry(
                body, textvariable=getattr(self, attr), width=18,
                font=("Arial", 10, "bold"),
                state="readonly" if readonly else "normal",
                readonlybackground=CLR["input"] if readonly else CLR["white"],
            )
            ent.grid(row=row, column=1, sticky="w", pady=5)
            if attr == "v_qty":
                self.ent_qty = ent
                ent.bind("<KeyRelease>", lambda e: self._update_amount())
                ent.bind("<Return>", lambda e: self._confirm_add())
            row += 1

        body.columnconfigure(1, weight=1)

        bf = tk.Frame(self, bg="#E8EDF5", height=52)
        bf.pack(fill="x", side="bottom")
        bf.pack_propagate(False)

        tk.Button(
            bf, text="✔ Add Item", command=self._confirm_add,
            bg=CLR["success"], fg="white", font=("Arial", 10, "bold"),
            width=12, relief="flat"
        ).pack(side="right", padx=10, pady=10)

        tk.Button(
            bf, text="✖ Done (Save KOT)", command=self._close_go_save,
            bg=CLR["accent"], fg="white", font=("Arial", 10, "bold"),
            width=14, relief="flat"
        ).pack(side="right", padx=5, pady=10)

    def _load_items(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT fi.id, fi.item_code, fi.item_name,
                       COALESCE(fi.restaurant_rate, 0),
                       COALESCE(fi.room_service_rate, fi.restaurant_rate, 0),
                       COALESCE(fi.tax_percent, 0)
                FROM menu_items fi
                WHERE COALESCE(fi.is_active, 1) = 1
                ORDER BY fi.item_name
            """)
            self._items.clear()
            self._labels = []
            for row in cur.fetchall():
                iid, code, name, rest_rate, rs_rate, tax = row
                label = f"{name} ({code or iid})"
                self._labels.append(label)
                self._items[label] = {
                    "id": iid, "name": name, "code": code,
                    "rest_rate": float(rest_rate), "rs_rate": float(rs_rate),
                    "tax_pct": float(tax),
                }
            self.cb_item["values"] = self._labels
            if self._labels:
                self.cb_item.current(0)
                self._on_item_select()
        except Exception as e:
            conn.rollback()
            import traceback
            logger.error("Error loading items for AddItemDialog: %s", e)
            traceback.print_exc()
            # Do not re-raise here; show a user-friendly error and allow dialog to continue
            try:
                messagebox.showerror("Error", f"Could not load items: {e}", parent=self)
            except Exception:
                pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _on_item_select(self, event=None):
        item = self._items.get(self.v_item.get())
        if not item:
            return
        rate = item["rs_rate"] if self.is_room_service else item["rest_rate"]
        self.v_rate.set(f"{rate:.2f}")
        self.v_tax.set(f"{item['tax_pct']:.1f}")
        self.v_qty.set("1")
        self._update_amount()
        self.ent_qty.focus_set()
        self.ent_qty.select_range(0, tk.END)

    def _update_amount(self):
        try:
            qty = float(self.v_qty.get() or 0)
            rate = float(self.v_rate.get() or 0)
            self.v_amt.set(f"{qty * rate:.2f}")
        except ValueError:
            self.v_amt.set("0.00")

    def _confirm_add(self):
        item = self._items.get(self.v_item.get())
        if not item:
            messagebox.showwarning("Select Item", "Please select an item.", parent=self)
            return
        try:
            qty = float(self.v_qty.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showwarning("Quantity", "Enter a valid quantity.", parent=self)
            self.ent_qty.focus_set()
            return

        rate = float(self.v_rate.get() or 0)
        self.on_add({
            "id": item["id"],
            "name": item["name"],
            "qty": qty,
            "rate": rate,
            "tax_pct": item["tax_pct"],
        })
        self._reset_form()
        if messagebox.askyesno("Add More?", "Add another item?", parent=self):
            self.cb_item.focus_set()
        else:
            self._close_go_save()

    def _reset_form(self):
        if self._labels:
            self.cb_item.current(0)
            self._on_item_select()

    def _close_go_save(self):
        self.destroy()
        if self.save_button and self.save_button.winfo_exists():
            self.save_button.focus_set()
            try:
                # Auto-invoke the Save KOT button so the KOT is persisted
                # and appears immediately in the Food Bill pending list.
                self.save_button.invoke()
            except Exception:
                pass


# ══════════════════════════════════════════════
#  Main KOT Frame
# ══════════════════════════════════════════════
class KOTFrame:

    def __init__(self, parent, user, get_conn, load_id=None):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self.hotel = get_hotel_info(get_conn)
        ensure_fb_workflow_tables(get_conn)
        self._build()

        # If caller requested a specific bill or order, try to load it.
        # Many ledger drill-downs pass a fb_bills.id; try to resolve to order_id.
        try:
            if load_id:
                conn = self.get_conn()
                if conn:
                    cur = conn.cursor()
                    cur.execute("SELECT order_id FROM fb_bills WHERE id = ?", (load_id,))
                    r = cur.fetchone()
                    if r and r[0]:
                        order_id = r[0]
                        self._load_kot_into_grid(int(order_id))
                    else:
                        # Fallback: treat load_id as an order id
                        try:
                            self._load_kot_into_grid(int(load_id))
                        except Exception:
                            pass
                    cur.close()
                    conn.close()
        except Exception:
            pass

    def _effective_table_no(self):
        table = self.vars["table"].get().strip()
        room = self.vars["room"].get().strip()
        if table:
            return table
        if room:
            return f"Room {room}"
        return ""

    def _is_room_service(self):
        return bool(self.vars["room"].get().strip()) and not self.vars["table"].get().strip()

    def _build(self):
        hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Label(
            hdr, text="🍽️  KOT — Kitchen Order Ticket",
            font=("Arial", 13, "bold"), bg=CLR["hdr"], fg="white"
        ).pack(side="left", padx=16, pady=10)

        style = ttk.Style()
        style.configure("KOT.TNotebook", background=CLR["bg"], borderwidth=0)
        style.configure("KOT.TNotebook.Tab", padding=[14, 7], font=("Arial", 9, "bold"))
        style.map(
            "KOT.TNotebook.Tab",
            background=[("selected", CLR["white"])],
            foreground=[("selected", CLR["accent"])],
        )

        self.nb = ttk.Notebook(self.parent, style="KOT.TNotebook")
        self.nb.pack(fill="both", expand=True)

        self._tab_kot()
        self._tab_food_bill()
        self._tab_collection()
        self._tab_day_close()

    def _new_kot_no(self):
        conn = self.get_conn()
        try:
            cur = conn.cursor()
            cur.execute("SELECT MAX(id) FROM fb_orders")
            res = cur.fetchone()
            self.vars["kot_no"].set(f"K-{(res[0] or 0) + 1:04d}")
        except Exception:
            self.vars["kot_no"].set("K-0001")
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _tab_kot(self):
        outer = tk.Frame(self.nb, bg=CLR["bg"])
        self.nb.add(outer, text="🍽️  New KOT")

        hf = tk.Frame(outer, bg=CLR["white"], padx=15, pady=10, relief="solid", bd=1)
        hf.pack(fill="x", padx=10, pady=10)

        self.vars = {k: tk.StringVar() for k in ["kot_no", "date", "room", "guest", "table", "waiter"]}
        self.vars["date"].set(str(date.today()))

        rows = [
            ("KOT No:", "kot_no", 0, 0), ("Date:", "date", 0, 2),
            ("Room No:", "room", 1, 0), ("Guest Name:", "guest", 1, 2),
            ("Table No:", "table", 2, 0), ("Waiter Name:", "waiter", 2, 2),
        ]
        ordered_ents = []
        for lbl, var, r, c in rows:
            tk.Label(hf, text=lbl, bg=CLR["white"], font=("Arial", 9, "bold")
                     ).grid(row=r, column=c, sticky="w", padx=5, pady=2)
            ent = tk.Entry(hf, textvariable=self.vars[var], width=20)
            ent.grid(row=r, column=c + 1, sticky="w", padx=5)
            if var == "kot_no":
                ent.config(state="readonly")
            else:
                ordered_ents.append(ent)

        mf = tk.Frame(outer, bg=CLR["bg"])
        mf.pack(fill="x", padx=10)
        self.btn_add_item = tk.Button(
            mf, text="➕ Add Item", command=self._open_add_item_dialog,
            bg=CLR["success"], fg="white", font=("Arial", 9, "bold")
        )
        self.btn_add_item.pack(side="right", padx=10)
        ordered_ents.append(self.btn_add_item)

        self.kot_tree = ttk.Treeview(
            outer, columns=("item", "qty", "rate", "tax_pct", "amt"),
            show="headings", height=12
        )
        for c, h, w in zip(
            self.kot_tree["columns"],
            ["Item Name", "Qty", "Rate", "Tax%", "Amount"],
            [250, 70, 90, 80, 100],
        ):
            self.kot_tree.heading(c, text=h)
            self.kot_tree.column(c, width=w, anchor="center")
        self.kot_tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.kot_tree.bind("<Double-1>", self._edit_qty)

        rh = tk.Frame(outer, bg=CLR["bg"])
        rh.pack(fill="x", padx=12)
        tk.Label(rh, text="Recent KOTs", font=("Arial", 9, "bold"),
                 bg=CLR["bg"], fg=CLR["dark"]).pack(side="left")
        tk.Label(rh, text="  Find (KOT # / Table / Room):", font=("Arial", 9),
                 bg=CLR["bg"], fg=CLR["dark"]).pack(side="left", padx=(15, 4))
        self.v_find_kot = tk.StringVar()
        ent_find = tk.Entry(rh, textvariable=self.v_find_kot, width=16)
        ent_find.pack(side="left")
        ent_find.bind("<Return>", lambda e: self._find_kot())
        tk.Button(rh, text="🔍 Find", command=self._find_kot,
                  bg=CLR["accent"], fg="white", font=("Arial", 8, "bold")
                  ).pack(side="left", padx=4)
        tk.Button(rh, text="❌ Clear", command=self._clear_find_kot,
                  bg=CLR["dark"], fg="white", font=("Arial", 8, "bold")
                  ).pack(side="left")
        tk.Button(rh, text="⬅ Prev", command=self._prev_kot,
                  bg=CLR["hdr"], fg="white", font=("Arial", 8, "bold")
                  ).pack(side="right", padx=2)
        tk.Button(rh, text="Next ➡", command=self._next_kot,
                  bg=CLR["hdr"], fg="white", font=("Arial", 8, "bold")
                  ).pack(side="right", padx=2)
        self.history_tree = ttk.Treeview(
            outer, columns=("id", "date", "table", "guest", "amount", "status"),
            show="headings", height=5
        )
        for c, h, w in zip(
            self.history_tree["columns"],
            ("KOT #", "Date", "Table", "Guest", "Amount", "Status"),
            (70, 135, 90, 160, 100, 90),
        ):
            self.history_tree.heading(c, text=h)
            self.history_tree.column(c, width=w, anchor="w" if c == "guest" else "center")
        self.history_tree.pack(fill="x", padx=10, pady=(0, 5))
        self.history_tree.bind("<Double-1>", self._load_selected_history_kot)

        tf = tk.Frame(outer, bg=CLR["white"], pady=10)
        tf.pack(fill="x", padx=10, pady=5)
        self.lbl_tot = tk.Label(
            tf, text="Total: ₹0.00 | Tax: ₹0.00 | Grand Total: ₹0.00",
            font=("Arial", 11, "bold"), bg=CLR["white"], fg=CLR["accent"]
        )
        self.lbl_tot.pack(side="right", padx=20)

        ab = tk.Frame(outer, bg="#E8EDF5", height=50)
        ab.pack(fill="x", side="bottom")
        ab.pack_propagate(False)
        self.btn_save_kot = tk.Button(
            ab, text="💾 Save KOT", command=self._on_save_click,
            bg=CLR["success"], fg="white", font=("Arial", 10, "bold"), width=15
        )
        self.btn_save_kot.pack(side="right", padx=10, pady=10)
        tk.Button(
            ab, text="🖨️ Save & Print", command=self._save_and_print,
            bg=CLR["accent"], fg="white", font=("Arial", 10, "bold"), width=15
        ).pack(side="right", padx=5)
        tk.Button(
            ab, text="🖨️ Print KOT", command=self._print_loaded_kot,
            bg=CLR["dark"], fg="white", font=("Arial", 10, "bold"), width=14
        ).pack(side="right", padx=5)
        tk.Button(
            ab, text="🗑️ Remove Item", command=self._remove_item,
            bg=CLR["danger"], fg="white"
        ).pack(side="left", padx=10)

        self._kot_items = []
        self._current_totals = (0.0, 0.0, 0.0)
        self._loaded_kot_id = None
        self._new_kot_no()
        self._load_kot_history()

        for i in range(len(ordered_ents) - 1):
            ordered_ents[i].bind("<Return>", lambda e, n=ordered_ents[i + 1]: n.focus_set())
        self.btn_add_item.bind("<Return>", lambda e: self._open_add_item_dialog())
        self.btn_save_kot.bind("<Return>", lambda e: self._on_save_click())

    def _on_save_click(self):
        try:
            # print("Save button clicked")
            pass
        except Exception:
            pass
        # Ensure UI shows debug info and then call save
        try:
            logp = Settings.data_dir / 'kot_debug.log'
            with open(logp, 'a', encoding='utf-8') as f:
                f.write(f"SAVE_CLICK {date.today().isoformat()} table={self.vars.get('table').get()} room={self.vars.get('room').get()}\n")
        except Exception:
            pass
        # print("Calling _save_kot from wrapper")
        return self._save_kot()

    def _open_add_item_dialog(self):
        if not self._effective_table_no():
            messagebox.showwarning("Required", "Please enter Table No or Room No first.")
            return
        AddItemDialog(
            self.parent, self.get_conn, self._add_item_to_grid,
            self.btn_save_kot, is_room_service=self._is_room_service()
        )

    def _add_item_to_grid(self, item):
        for existing in self._kot_items:
            if existing["id"] == item["id"] and abs(existing["rate"] - item["rate"]) < 0.001:
                existing["qty"] += item["qty"]
                self._refresh_grid()
                self.btn_save_kot.lift()
                self.btn_save_kot.focus_set()
                return
        self._kot_items.append(item)
        self._refresh_grid()
        self.btn_save_kot.lift()
        self.btn_save_kot.focus_set()

    def _refresh_grid(self):
        for r in self.kot_tree.get_children():
            self.kot_tree.delete(r)
        total_amt = total_tax = 0.0
        for i in self._kot_items:
            amt = i["qty"] * i["rate"]
            tax = amt * (i["tax_pct"] / 100)
            total_amt += amt
            total_tax += tax
            self.kot_tree.insert(
                "", "end",
                values=(i["name"], i["qty"], f"{i['rate']:.2f}",
                        f"{i['tax_pct']:.1f}%", f"{amt:.2f}")
            )
        self.lbl_tot.config(
            text=f"Total: ₹{total_amt:.2f} | Tax: ₹{total_tax:.2f} | Grand Total: ₹{total_amt + total_tax:.2f}"
        )
        self._current_totals = (total_amt, total_tax, total_amt + total_tax)

    def _clear_kot(self):
        for k, v in self.vars.items():
            if k not in ("date", "kot_no"):
                v.set("")
        self.vars["date"].set(str(date.today()))
        self._kot_items = []
        for r in self.kot_tree.get_children():
            self.kot_tree.delete(r)
        self.lbl_tot.config(text="Total: ₹0.00 | Tax: ₹0.00 | Grand Total: ₹0.00")
        self._current_totals = (0.0, 0.0, 0.0)
        self._loaded_kot_id = None
        self._new_kot_no()

    def _edit_qty(self, e=None, index=None):
        import tkinter.simpledialog as sd
        if index is not None:
            idx = index
        else:
            sel = self.kot_tree.selection()
            if not sel:
                return
            idx = self.kot_tree.index(sel[0])

        new_qty = sd.askfloat(
            "Quantity", "Enter quantity:",
            initialvalue=self._kot_items[idx]["qty"], minvalue=0.1, parent=self.parent
        )
        if new_qty is not None:
            self._kot_items[idx]["qty"] = float(new_qty)
            self._refresh_grid()

    def _remove_item(self):
        sel = self.kot_tree.selection()
        if not sel:
            messagebox.showwarning("Select Item", "Please select an item in the list to remove.")
            return
        idx = self.kot_tree.index(sel[0])
        self._kot_items.pop(idx)
        self._refresh_grid()

    def _kot_snapshot(self):
        return {
            "items": [dict(i) for i in self._kot_items],
            "date": self.vars["date"].get(),
            "table": self.vars["table"].get(),
            "room": self.vars["room"].get(),
            "guest": self.vars["guest"].get(),
            "waiter": self.vars["waiter"].get(),
            "table_key": self._effective_table_no(),
        }

    def _save_kot(self, silent=False):
        # print("_save_kot() called | items:", len(self._kot_items),
        #       "| table:", self.vars["table"].get(), "| room:", self.vars["room"].get())
        # print("Saving KOT...")
        try:
            logp = Settings.data_dir / 'kot_debug.log'
            with open(logp, 'a', encoding='utf-8') as f:
                f.write(f"SAVE_START {date.today().isoformat()} items={len(self._kot_items)} table={self.vars.get('table').get()} room={self.vars.get('room').get()}\n")
        except Exception:
            pass

        if not self._kot_items:
            messagebox.showwarning("Empty", "Please add at least one item.")
            return None

        table_key = self._effective_table_no()
        if not table_key:
            messagebox.showwarning("Required", "Please enter Table No or Room No.")
            return None

        conn = self.get_conn()
        # print("get_conn() returned:", conn)
        if not conn:
            messagebox.showerror(
                "Database Error",
                "Could not get a database connection. KOT was NOT saved.\n"
                "Please check your database connection and try again."
            )
            return None
        cur = conn.cursor()
        try:
            cur.execute("""
                INSERT INTO fb_orders
                    (order_date, table_no, guest_name, waiter_name, order_type,
                     total_amount, total_tax, grand_total, status, taken_by)
                VALUES (?,?,?,?,?,?,?,?,'Pending',?)
            """, (
                self.vars["date"].get(),
                table_key,
                self.vars["guest"].get(),
                self.vars["waiter"].get(),
                "Room Service" if self._is_room_service() else "Restaurant",
                self._current_totals[0],
                self._current_totals[1],
                self._current_totals[2],
                self.user["id"],
            ))
            kid = cur.lastrowid
            for i in self._kot_items:
                cur.execute("""
                    INSERT INTO fb_order_items (order_id, item_id, quantity, rate, amount)
                    VALUES (?,?,?,?,?)
                """, (kid, i["id"], int(round(i["qty"])), i["rate"], i["qty"] * i["rate"]))
            conn.commit()

            # --- DEBUG: verify what was actually written to fb_orders ---
            # print("KOT Saved:", kid)
            # print("KOT ID:", kid)
            # print("Order Status:", "Pending")
            # print("Table No:", table_key)
            # print("Order Date:", self.vars["date"].get())
            # print("Grand Total:", self._current_totals[2])
            # ---------------------------------------------------------------

            if not silent:
                messagebox.showinfo("Success", f"KOT #{kid} saved successfully.")
            try:
                logp = Settings.data_dir / 'kot_debug.log'
                with open(logp, 'a', encoding='utf-8') as f:
                    f.write(f"SAVE_DONE {date.today().isoformat()} kid={kid} table={table_key}\n")
            except Exception:
                pass
            self._clear_kot()
            # Schedule a short delayed refresh so the UI queries the DB after commit
            try:
                self.parent.after(150, lambda: self._load_active_tables(select_table=table_key))
                if hasattr(self, "food_bill_tab"):
                    self.parent.after(160, lambda: self.nb.select(self.food_bill_tab))
            except Exception:
                # Fallback to immediate refresh if scheduling fails
                self._load_active_tables(select_table=table_key)
                if hasattr(self, "food_bill_tab"):
                    self.nb.select(self.food_bill_tab)
            self._load_kot_history()
            return kid
        except Exception as e:
            conn.rollback()
            # print("SAVE KOT ERROR:", e)
            messagebox.showerror("Error", str(e))
            return None
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _save_and_print(self):
        snap = self._kot_snapshot()
        kid = self._save_kot(silent=True)
        if kid:
            self._print_professional_kot(kid, snap)

    def _print_professional_kot(self, kid, snap):
        W = 32
        lines = [
            "=" * W, "KITCHEN ORDER TICKET".center(W), "=" * W,
            f"KOT No: {kid:04d}", f"Date: {snap['date']}",
            f"Table: {snap['table']}", f"Room: {snap['room']}",
            f"Guest: {snap['guest']}", f"Waiter: {snap['waiter']}", "-" * W,
            f"{'Item':<22} {'Qty':>8}", "-" * W,
        ]
        for i in snap["items"]:
            lines.append(f"{i['name'][:21]:<22} {i['qty']:>8.1f}")
        lines += ["-" * W, "Please process immediately.".center(W), "=" * W]
        _print_text("\n".join(lines), f"KOT_{kid}", self.parent)

    def _tab_food_bill(self):
        outer = tk.Frame(self.nb, bg=CLR["bg"])
        self.food_bill_tab = outer
        self.nb.add(outer, text="🧾  Food Bill")

        paned = tk.PanedWindow(outer, orient="horizontal", bg=CLR["bg"])
        paned.pack(fill="both", expand=True, padx=10, pady=10)

        left = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(left, width=250)
        tk.Label(left, text="Active Tables / Rooms", font=("Arial", 10, "bold"),
                 bg=CLR["hdr"], fg="white").pack(fill="x")
        # Show individual Pending KOTs: KOT#, Table/Room, Guest, Amount
        self.table_tree = ttk.Treeview(left, columns=("kot_id", "table", "guest", "amount"), show="headings")
        self.table_tree.heading("kot_id", text="KOT #")
        self.table_tree.heading("table", text="Table/Room")
        self.table_tree.heading("guest", text="Guest")
        self.table_tree.heading("amount", text="Amount")
        self.table_tree.column("kot_id", width=60, anchor="center")
        self.table_tree.column("table", width=120)
        self.table_tree.column("guest", width=140)
        self.table_tree.column("amount", width=80, anchor="e")
        self.table_tree.pack(fill="both", expand=True)
        self.table_tree.bind("<<TreeviewSelect>>", self._on_table_select)

        right = tk.Frame(paned, bg="white", relief="solid", bd=1)
        paned.add(right)
        tk.Label(right, text="Bill Details", font=("Arial", 10, "bold"),
                 bg=CLR["hdr"], fg="white").pack(fill="x")
        self.bill_tree = ttk.Treeview(
            right, columns=("item", "qty", "rate", "amt"),
            show="headings"
        )
        for c, h in [("item", "Item"), ("qty", "Qty"), ("rate", "Rate"), ("amt", "Amount")]:
            self.bill_tree.heading(c, text=h)
            self.bill_tree.column(c, width=100)
        self.bill_tree.pack(fill="both", expand=True, padx=5, pady=5)

        self.lbl_bill_tot = tk.Label(
            right, text="Bill Total: ₹0.00",
            font=("Arial", 12, "bold"), bg="white", fg=CLR["success"]
        )
        self.lbl_bill_tot.pack(side="right", padx=10, pady=10)
        tk.Button(
            right, text="💰 Generate Bill", command=self._open_collection_from_bill,
            bg=CLR["accent"], fg="white", font=("Arial", 10, "bold")
        ).pack(side="left", padx=10, pady=10)

        self._pending_kot_ids = []
        self._current_bill_sub = 0.0
        self._current_bill_tax = 0.0
        self._current_bill_total = 0.0
        self._current_bill_table = ""
        self._load_active_tables()
        self._debug_dump_state()

    def _load_active_tables(self, select_table=None):
        if not hasattr(self, "table_tree"):
            return
        for r in self.table_tree.get_children():
            self.table_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            # print("Pending Query Result: [] (get_conn() returned None)")
            return
        cur = conn.cursor()
        selected_item = None
        selected_table = None
        try:
            # List individual pending KOTs (most recent first)
            cur.execute("""
                SELECT id, table_no, guest_name, grand_total
                FROM fb_orders
                WHERE status='Pending'
                ORDER BY id DESC
            """)
            rows = cur.fetchall()
            # print("Pending KOT Rows:", [dict(r) for r in rows])
            # print("Tree Rows Count:", len(rows))
            for row in rows:
                # print("Inserting Row:", dict(row))
                item_id = self.table_tree.insert("", "end", values=(row["id"], row["table_no"], row["guest_name"], f"{row['grand_total']:.2f}"))
                # if caller asked to select by table, pick the first KOT for that table
                if select_table and row["table_no"] == select_table and selected_item is None:
                    selected_item = item_id
                    selected_table = row["table_no"]
                elif selected_item is None and len(rows) == 1:
                    selected_item = item_id
                    selected_table = row["table_no"]

            if selected_item:
                self.table_tree.selection_set(selected_item)
                self.table_tree.see(selected_item)
                self._load_combined_bill(selected_table)
            elif rows:
                self.table_tree.focus_set()
        except Exception as e:
            # print("ERROR loading pending tables:", e)
            pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _on_table_select(self, e):
        sel = self.table_tree.selection()
        if not sel:
            return
        vals = self.table_tree.item(sel[0], "values")
        # vals = (kot_id, table_no, guest, amount)
        table_no = vals[1]
        self._load_combined_bill(table_no)

    def _load_combined_bill(self, table_no):
        for r in self.bill_tree.get_children():
            self.bill_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        cur = None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT mi.item_name, SUM(oi.quantity), oi.rate, SUM(oi.amount),
                       SUM(oi.amount * COALESCE(mi.tax_percent, 0) / 100.0)
                FROM fb_order_items oi
                JOIN fb_orders o ON o.id = oi.order_id
                JOIN menu_items mi ON mi.id = oi.item_id
                WHERE o.table_no = ? AND o.status = 'Pending'
                GROUP BY mi.item_name, oi.rate
            """, (table_no,))
            sub = tax = 0.0
            for row in cur.fetchall():
                self.bill_tree.insert("", "end", values=(row[0], row[1], f"{row[2]:.2f}", f"{row[3]:.2f}"))
                sub += row[3]
                tax += row[4]
            cur.execute(
                "SELECT id FROM fb_orders WHERE table_no = ? AND status = 'Pending'",
                (table_no,)
            )
            self._pending_kot_ids = [r[0] for r in cur.fetchall()]
            # print("Table No:", table_no, "| Pending KOT IDs:", self._pending_kot_ids)
            grand = sub + tax
            self._current_bill_sub = sub
            self._current_bill_tax = tax
            self._current_bill_total = grand
            self._current_bill_table = table_no
            self.lbl_bill_tot.config(
                text=f"Sub: ₹{sub:.2f} | Tax: ₹{tax:.2f} | Total: ₹{grand:.2f}"
            )
        except Exception as e:
            # print("ERROR loading combined bill:", e)
            messagebox.showerror("Error", f"Could not load bill: {e}")
            pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _open_collection_from_bill(self):
        if not self._current_bill_total or self._current_bill_total <= 0:
            messagebox.showwarning("No Bill", "Select a table with pending KOTs first.")
            return
        if not self._pending_kot_ids:
            messagebox.showwarning("No Bill", "No pending KOTs found.")
            return

        conn = self.get_conn()
        if not conn:
            messagebox.showerror("Error", "Database connection unavailable.")
            return
        cur = conn.cursor()
        bill_id = None
        try:
            cur.execute("BEGIN TRANSACTION")
            cur.execute("""
                INSERT INTO fb_bills
                    (order_id, bill_date, table_no, sub_total, tax_amt, grand_total, status, created_by)
                VALUES (?, ?, ?, ?, ?, ?, 'Open', ?)
            """, (
                self._pending_kot_ids[0],
                date.today().isoformat(),
                self._current_bill_table,
                self._current_bill_sub,
                self._current_bill_tax,
                self._current_bill_total,
                self.user["id"],
            ))
            bill_id = cur.lastrowid

            for kid in self._pending_kot_ids:
                cur.execute(
                    "UPDATE fb_orders SET bill_id=?, status='Billed' WHERE id=?",
                    (bill_id, kid)
                )

            cur.execute("""
                INSERT INTO fb_bill_items (bill_id, item_name, qty, rate, amount)
                SELECT ?, mi.item_name, SUM(oi.quantity), oi.rate, SUM(oi.amount)
                FROM fb_order_items oi
                JOIN menu_items mi ON mi.id = oi.item_id
                WHERE oi.order_id IN (
                    SELECT id FROM fb_orders WHERE bill_id = ?
                )
                GROUP BY mi.item_name, oi.rate
            """, (bill_id, bill_id))

            conn.commit()

            # Debug logs
            # print("Bill Created:", bill_id)
            # print("Pending KOT IDs:", self._pending_kot_ids)
            for kid in self._pending_kot_ids:
                # print("Status Updated:", kid, "-> Billed")
                pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        self._load_active_tables()
        self._load_kot_history()
        self._load_pending_bills()

        CollectionWindow(
            self.parent, self.user, self.get_conn, self.hotel,
            bill_id, self._current_bill_table,
            self._current_bill_total, self._after_collection
        )

    def _after_collection(self):
        # print("_after_collection() called")
        self._load_active_tables()
        self._load_collections()
        self._load_pending_bills()
        self._notify_accounting_refresh()
        for r in self.bill_tree.get_children():
            self.bill_tree.delete(r)
        self.lbl_bill_tot.config(text="Bill Total: ₹0.00")
        self._current_bill_sub = 0.0
        self._current_bill_tax = 0.0
        self._current_bill_total = 0.0

    def _tab_collection(self):
        outer = tk.Frame(self.nb, bg=CLR["bg"])
        self.nb.add(outer, text="📜  Collections")

        tk.Label(outer, text="Pending Bills (Unpaid)", font=("Arial", 10, "bold"),
                 bg=CLR["hdr"], fg="white").pack(fill="x", padx=10, pady=(10, 0))
        self.pending_bills_tree = ttk.Treeview(
            outer, columns=("bill_id", "bill_date", "table_no", "grand_total", "status"),
            show="headings", height=6
        )
        for c, h in [("bill_id", "Bill ID"), ("bill_date", "Date"),
                     ("table_no", "Table/Room"), ("grand_total", "Amount"), ("status", "Status")]:
            self.pending_bills_tree.heading(c, text=h)
            self.pending_bills_tree.column(c, width=110, anchor="center")
        self.pending_bills_tree.pack(fill="both", expand=False, padx=10, pady=5)
        self.pending_bills_tree.bind("<Double-1>", self._open_pending_bill)
        tk.Button(
            outer, text="🔄 Refresh Pending", command=self._load_pending_bills,
            bg=CLR["accent"], fg="white"
        ).pack(pady=2)

        tk.Label(outer, text="Collection History (Paid)", font=("Arial", 10, "bold"),
                 bg=CLR["hdr"], fg="white").pack(fill="x", padx=10, pady=(10, 0))
        self.coll_tree = ttk.Treeview(
            outer, columns=("bill_id", "coll_date", "coll_type", "amount"),
            show="headings"
        )
        for c, h in [("bill_id", "Bill ID"), ("coll_date", "Date"),
                     ("coll_type", "Mode"), ("amount", "Amount")]:
            self.coll_tree.heading(c, text=h)
            self.coll_tree.column(c, width=120, anchor="center")
        self.coll_tree.pack(fill="both", expand=True, padx=10, pady=10)
        tk.Button(
            outer, text="🔄 Refresh", command=self._load_collections,
            bg=CLR["hdr"], fg="white"
        ).pack(pady=5)
        self._load_pending_bills()
        self._load_collections()

    def _load_pending_bills(self):
        if not hasattr(self, "pending_bills_tree"):
            return
        for r in self.pending_bills_tree.get_children():
            self.pending_bills_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            # print("Pending Bills Query Result: [] (get_conn() returned None)")
            return
        cur = None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, bill_date, table_no, grand_total, status
                FROM fb_bills
                WHERE status IN ('Open','Billed')
                ORDER BY id DESC
            """)
            rows = cur.fetchall()
            # print("Pending Bills Rows:", [dict(r) for r in rows])
            # print("Tree Rows Count:", len(rows))
            for row in rows:
                # print("Inserting Row:", dict(row))
                self.pending_bills_tree.insert("", "end", values=tuple(row))
        except Exception as e:
            # print("ERROR loading pending bills:", e)
            pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _open_pending_bill(self, event):
        sel = self.pending_bills_tree.selection()
        if not sel:
            return
        vals = self.pending_bills_tree.item(sel[0], "values")
        bill_id, _bdate, table_no, grand_total, _status = vals
        CollectionWindow(
            self.parent, self.user, self.get_conn, self.hotel,
            int(bill_id), table_no, float(grand_total), self._after_collection
        )

    def _load_collections(self):
        for r in self.coll_tree.get_children():
            self.coll_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            # print("Collections Rows: [] (get_conn() returned None)")
            return
        cur = None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT bill_id, coll_date, coll_type, amount
                FROM fb_collections
                ORDER BY id DESC LIMIT 50
            """)
            rows = cur.fetchall()
            # print("Collections Rows:", [dict(r) for r in rows])
            # print("Tree Rows Count:", len(rows))
            for row in rows:
                # print("Inserting Row:", dict(row))
                self.coll_tree.insert("", "end", values=tuple(row))
        except Exception as e:
            # print("ERROR loading collections:", e)
            pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _tab_day_close(self):
        outer = tk.Frame(self.nb, bg=CLR["bg"])
        self.nb.add(outer, text="🏁  Day Close")
        f = tk.Frame(outer, bg="white", padx=20, pady=20, relief="solid", bd=1)
        f.pack(pady=20)
        tk.Label(f, text="F&B Day End Summary", font=("Arial", 12, "bold"), bg="white").pack(pady=10)
        self.lbl_day_summary = tk.Label(
            f, text="Press 'Calculate' to see totals",
            font=("Arial", 10), bg="white", justify="left"
        )
        self.lbl_day_summary.pack(pady=10)
        tk.Button(
            f, text="📊 Calculate Totals", command=self._calc_day_totals,
            bg=CLR["accent"], fg="white"
        ).pack(side="left", padx=5)
        tk.Button(
            f, text="🔒 Close Day", command=self._perform_day_close,
            bg=CLR["danger"], fg="white"
        ).pack(side="left", padx=5)

    def _calc_day_totals(self):
        conn = self.get_conn()
        try:
            cur = conn.cursor()
            t_date = date.today().isoformat()
            cur.execute("""
                SELECT coll_type, SUM(amount)
                FROM fb_collections
                WHERE coll_date = ?
                GROUP BY coll_type
            """, (t_date,))
            rows = cur.fetchall()
            summary = f"Date: {t_date}\n\n"
            grand = 0.0
            for r in rows:
                summary += f"{r[0]}: ₹{r[1]:.2f}\n"
                grand += r[1]
            summary += f"\nGrand Total: ₹{grand:.2f}"
            self.lbl_day_summary.config(text=summary)
            self._day_grand = grand
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _perform_day_close(self):
        if not messagebox.askyesno("Confirm", "Are you sure you want to close the day?"):
            return
        conn = self.get_conn()
        try:
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO day_close (close_date, closed_by, remarks) VALUES (?,?,?)",
                (date.today().isoformat(), self.user["id"], "F&B Close")
            )
            conn.commit()
            messagebox.showinfo("Success", "Day closed successfully.")
        except Exception:
            messagebox.showerror("Error", "Day already closed or database error.")
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _load_kot_history(self, search=None):
        if not hasattr(self, "history_tree"):
            return
        for r in self.history_tree.get_children():
            self.history_tree.delete(r)
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            if search:
                like = f"%{search}%"
                cur.execute("""
                    SELECT id, order_date, table_no, guest_name, grand_total, status
                    FROM fb_orders
                    WHERE CAST(id AS TEXT) LIKE ? OR table_no LIKE ?
                    ORDER BY id DESC LIMIT 100
                """, (like, like))
            else:
                cur.execute("""
                    SELECT id, order_date, table_no, guest_name, grand_total, status
                    FROM fb_orders
                    WHERE status = 'Pending'
                    ORDER BY id DESC LIMIT 100
                """)
            for row in cur.fetchall():
                self.history_tree.insert("", "end", values=tuple(row))
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _find_kot(self):
        term = self.v_find_kot.get().strip()
        if not term:
            messagebox.showinfo("Find KOT", "Enter a KOT number, table, or room to search.")
            return
        self._load_kot_history(search=term)

    def _clear_find_kot(self):
        self.v_find_kot.set("")
        self._load_kot_history()

    def _load_selected_history_kot(self, event=None):
        sel = self.history_tree.selection()
        if not sel:
            return
        kid = self.history_tree.item(sel[0], "values")[0]
        self._load_kot_into_grid(int(kid))

    def _load_kot_into_grid(self, kot_id):
        conn = self.get_conn()
        if not conn:
            return
        cur = None
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, order_date, table_no, guest_name, waiter_name
                FROM fb_orders WHERE id = ?
            """, (kot_id,))
            row = cur.fetchone()
            if not row:
                messagebox.showwarning("Not Found", f"KOT #{kot_id} not found.")
                return
            cur.execute("""
                SELECT oi.item_id, mi.item_name, oi.quantity, oi.rate,
                       COALESCE(mi.tax_percent, 0)
                FROM fb_order_items oi
                JOIN menu_items mi ON mi.id = oi.item_id
                WHERE oi.order_id = ?
            """, (kot_id,))
            items = cur.fetchall()
        except Exception as e:
            messagebox.showerror("Error", f"Could not load KOT #{kot_id}: {e}")
            return
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

        self.vars["kot_no"].set(f"K-{row[0]:04d}")
        self.vars["date"].set(row[1] or str(date.today()))
        self.vars["table"].set(row[2] or "")
        self.vars["room"].set("")
        self.vars["guest"].set(row[3] or "")
        self.vars["waiter"].set(row[4] or "")
        self._kot_items = [
            {"id": it[0], "name": it[1], "qty": it[2], "rate": it[3], "tax_pct": it[4]}
            for it in items
        ]
        self._refresh_grid()
        self._loaded_kot_id = kot_id

    def _step_kot(self, direction):
        children = self.history_tree.get_children()
        if not children:
            messagebox.showinfo("Navigate", "No KOTs in the current list.")
            return
        sel = self.history_tree.selection()
        if sel and sel[0] in children:
            idx = children.index(sel[0])
        else:
            idx = -1 if direction > 0 else len(children)
        new_idx = idx + direction
        if new_idx < 0 or new_idx >= len(children):
            messagebox.showinfo("Navigate", "No more KOTs in that direction.")
            return
        target = children[new_idx]
        self.history_tree.selection_set(target)
        self.history_tree.see(target)
        kid = self.history_tree.item(target, "values")[0]
        self._load_kot_into_grid(int(kid))

    def _next_kot(self):
        self._step_kot(1)

    def _prev_kot(self):
        self._step_kot(-1)

    def _print_loaded_kot(self):
        if not self._loaded_kot_id:
            messagebox.showwarning(
                "No KOT Selected",
                "Please save the current KOT or select one from Recent KOTs to print."
            )
            return
        if not self._kot_items:
            messagebox.showwarning("Empty", "This KOT has no items to print.")
            return
        snap = self._kot_snapshot()
        self._print_professional_kot(self._loaded_kot_id, snap)

    def _notify_accounting_refresh(self):
        root = self.parent.winfo_toplevel()
        try:
            root.event_generate("<<HMSJournalUpdated>>", when="tail")
        except Exception:
            pass

    def _debug_dump_state(self):
        conn = self.get_conn()
        if not conn:
            return
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, table_no, status, bill_id FROM fb_orders ORDER BY id DESC LIMIT 20")
            # print("fb_orders:", [dict(r) for r in cur.fetchall()])
            cur.execute("SELECT id, order_id, status FROM fb_bills ORDER BY id DESC LIMIT 20")
            # print("fb_bills:", [dict(r) for r in cur.fetchall()])
            cur.execute("SELECT * FROM fb_collections ORDER BY id DESC LIMIT 20")
            # print("fb_collections:", [dict(r) for r in cur.fetchall()])
        except Exception as e:
            # print("ERROR dumping debug state:", e)
            pass
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass


def _print_text(text, title, parent):
    win = tk.Toplevel(parent)
    win.title(f"🖨️  {title}")
    win.geometry("480x600")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth() - 480) // 2
    y = (win.winfo_screenheight() - 600) // 2
    win.geometry(f"480x600+{x}+{y}")
    win.bind("<Escape>", lambda e: win.destroy())

    tk.Label(win, text=f"🖨️  {title}", font=("Arial", 11, "bold"),
             bg=CLR["hdr"], fg="white").pack(fill="x", ipady=8)

    txt = tk.Text(win, font=("Courier New", 9), bg="#FFFFF0", fg="#111",
                  relief="flat", padx=10, pady=8)
    txt.pack(fill="both", expand=True, padx=6, pady=6)
    txt.insert("1.0", text)
    txt.config(state="disabled")

    bf = tk.Frame(win, bg="#E8EDF5", height=46)
    bf.pack(fill="x", side="bottom")
    bf.pack_propagate(False)

    def do_print():
        path = None
        try:
            tmp = tempfile.NamedTemporaryFile(
                mode="w", suffix=".txt", delete=False, encoding="utf-8"
            )
            tmp.write(text)
            path = tmp.name
            tmp.close()
            if platform.system() == "Windows":
                subprocess.run(["notepad.exe", "/p", path], timeout=10)
            else:
                subprocess.run(["lpr", path])
            messagebox.showinfo("Print", "Sent to printer.", parent=win)
        except Exception:
            try:
                if path:
                    subprocess.Popen(["notepad.exe", path])
                messagebox.showinfo("Print", "Opened in Notepad.\nPress Ctrl+P to print.", parent=win)
            except Exception:
                messagebox.showinfo("Print", "Please print manually.", parent=win)

    tk.Button(
        bf, text="🖨️  Print", font=("Arial", 10, "bold"),
        bg=CLR["success"], fg="white", relief="flat", cursor="hand2",
        padx=16, pady=6, command=do_print
    ).pack(side="right", padx=8, pady=6)
    tk.Button(
        bf, text="✖  Close", font=("Arial", 9),
        bg=CLR["danger"], fg="white", relief="flat", cursor="hand2",
        padx=12, pady=6, command=win.destroy
    ).pack(side="right", pady=6)
    tk.Label(
        bf, text="ESC = Close  | Ctrl+P = Print",
        font=("Arial", 8, "italic"), bg="#E8EDF5", fg=CLR["muted"]
    ).pack(side="left", padx=10)
    win.bind("<Control-p>", lambda e: do_print())


class CollectionWindow:
    """Food Bill Collection Window"""

    def __init__(self, parent, user, get_conn, hotel, bill_id, table, total, on_done):
        self.parent = parent
        self.user = user
        self.get_conn = get_conn
        self.hotel = hotel
        self.bill_id = bill_id
        self.table = table
        self.total = float(total or 0)
        self.on_done = on_done
        self._map = {}
        self._res_map = {}
        self._build()

    def _build(self):
        win = tk.Toplevel(self.parent)
        win.title("Bill Collection")
        win.geometry("500x520")
        win.configure(bg=CLR["bg"])
        win.grab_set()
        win.resizable(False, False)
        win.update_idletasks()
        x = (win.winfo_screenwidth() - 500) // 2
        y = (win.winfo_screenheight() - 520) // 2
        win.geometry(f"500x520+{x}+{y}")
        win.bind("<Escape>", lambda e: win.destroy())
        self.win = win

        tk.Label(
            win, text=f"Collection — {self.table}",
            font=("Arial", 12, "bold"), bg=CLR["hdr"], fg="white"
        ).pack(fill="x", ipady=8)

        body = tk.Frame(win, bg=CLR["bg"])
        body.pack(fill="both", expand=True, padx=14, pady=8)

        info = tk.Frame(body, bg=CLR["white"],
                        highlightbackground=CLR["border"], highlightthickness=1)
        info.pack(fill="x", pady=(0, 8))
        for r, (l, v) in enumerate([
            ("Bill No", f"B-{self.bill_id:04d}"),
            ("Table/Room", self.table),
            ("Total Amount", f"Rs.{self.total:,.2f}"),
        ]):
            tk.Label(info, text=l + ":", font=("Arial", 9, "bold"),
                     bg=CLR["white"], fg=CLR["dark"], width=10, anchor="w"
                     ).grid(row=r, column=0, padx=10, pady=3, sticky="w")
            tk.Label(info, text=str(v), font=("Arial", 10, "bold"),
                     bg=CLR["white"], fg=CLR["accent"], anchor="w"
                     ).grid(row=r, column=1, sticky="w", pady=3)

        mode_f = tk.LabelFrame(body, text="  Payment Mode",
                               font=("Arial", 9, "bold"),
                               bg=CLR["white"], fg=CLR["accent"])
        mode_f.pack(fill="x", pady=(0, 6))
        self.v_mode = tk.StringVar(value="Cash")
        for val, txt in [("Cash", "💵 Cash"), ("Bank", "🏦 Bank"),
                         ("Party", "🏢 Party Ledger"), ("Room", "🏨 Room Transfer")]:
            tk.Radiobutton(
                mode_f, text=txt, variable=self.v_mode, value=val,
                font=("Arial", 10, "bold"), bg=CLR["white"],
                activebackground=CLR["white"], cursor="hand2",
                command=self._load_dropdown
            ).pack(anchor="w", padx=12, pady=2)

        dr = tk.Frame(body, bg=CLR["bg"])
        dr.pack(fill="x", pady=(0, 6))
        self.v_lbl = tk.StringVar(value="Select:")
        tk.Label(dr, textvariable=self.v_lbl, font=("Arial", 10, "bold"),
                 bg=CLR["bg"], fg=CLR["dark"], width=14, anchor="w").pack(side="left")
        self.v_sel = tk.StringVar()
        self.cb = ttk.Combobox(dr, textvariable=self.v_sel,
                               state="readonly", font=("Arial", 10), width=30)
        self.cb.pack(side="left", padx=4)

        self.v_guest = tk.StringVar()
        tk.Label(body, textvariable=self.v_guest, font=("Arial", 9),
                 bg=CLR["bg"], fg=CLR["success"]).pack(anchor="w", pady=(0, 4))

        amt_f = tk.Frame(body, bg=CLR["bg"])
        amt_f.pack(fill="x", pady=(0, 6))
        tk.Label(amt_f, text="Amount Rs.:", font=("Arial", 10, "bold"),
                 bg=CLR["bg"], fg=CLR["dark"]).pack(side="left", padx=(0, 8))
        self.v_amt = tk.StringVar(value=f"{self.total:.2f}")
        ent_amt = tk.Entry(
            amt_f, textvariable=self.v_amt, font=("Arial", 11, "bold"),
            bg=CLR["input"], relief="solid", bd=2, width=14, state="readonly",
            readonlybackground=CLR["input"]
        )
        ent_amt.pack(side="left", ipady=4)

        self.v_jnl = tk.StringVar(value="")
        tk.Label(body, textvariable=self.v_jnl, font=("Courier New", 9),
                 bg="#FFFFF0", fg="#111", justify="left", anchor="w",
                 relief="solid", bd=1, padx=6, pady=4).pack(fill="x")

        bf = tk.Frame(win, bg="#E8EDF5", height=46)
        bf.pack(fill="x", side="bottom")
        bf.pack_propagate(False)
        tk.Button(
            bf, text="Collect & Post", font=("Arial", 10, "bold"),
            bg=CLR["success"], fg="white", relief="flat", cursor="hand2",
            padx=16, pady=6, command=self._collect
        ).pack(side="right", padx=8, pady=7)
        tk.Button(
            bf, text="Cancel", font=("Arial", 9),
            bg=CLR["danger"], fg="white", relief="flat", cursor="hand2",
            padx=12, pady=6, command=win.destroy
        ).pack(side="right", pady=7)

        self._load_dropdown()

    def _load_dropdown(self):
        mode = self.v_mode.get()
        self._map = {}
        self._res_map = {}
        self.v_guest.set("")
        conn = self.get_conn()
        if not conn:
            self.cb["values"] = []
            return
        try:
            cur = conn.cursor()
            if mode == "Cash":
                self.v_lbl.set("Cash Ledger:")
                cur.execute("""
                    SELECT id, code||' - '||name FROM coa
                    WHERE is_active=1 AND COALESCE(is_group,0)=0
                      AND (COALESCE(is_cash_ledger,0)=1 OR LOWER(name) LIKE '%cash%')
                    ORDER BY code
                """)
            elif mode == "Bank":
                self.v_lbl.set("Bank Account:")
                cur.execute("""
                    SELECT id, code||' - '||name FROM coa
                    WHERE is_active=1 AND COALESCE(is_group,0)=0
                      AND (COALESCE(is_bank_ledger,0)=1 OR LOWER(name) LIKE '%bank%')
                    ORDER BY code
                """)
            elif mode == "Party":
                self.v_lbl.set("Party Ledger:")
                cur.execute("""
                    SELECT id, code||' - '||name FROM coa
                    WHERE is_active=1 AND COALESCE(is_group,0)=0
                      AND (COALESCE(is_party_ledger,0)=1 OR type IN ('Asset', 'Liability'))
                    ORDER BY type, code
                """)
            elif mode == "Room":
                self.v_lbl.set("Select Room:")
                cur.execute("""
                    SELECT r.id, rm.room_number||' - '||g.first_name||' '||g.last_name
                    FROM reservations r
                    JOIN rooms rm ON rm.id = r.room_id
                    JOIN guests g ON g.id = r.guest_id
                    WHERE r.status = 'CheckedIn'
                    ORDER BY rm.room_number
                """)
                rows = cur.fetchall()
                self._res_map = {r[1]: r[0] for r in rows}
                vals = list(self._res_map.keys())
                self.cb["values"] = vals
                if vals:
                    self.cb.current(0)
                    self.v_guest.set("CheckedIn: " + vals[0])
                else:
                    self.v_guest.set("No checked-in guest found.")
                self._update_jnl()
                return

            rows = cur.fetchall()
            self._map = {r[1]: r[0] for r in rows}
            vals = list(self._map.keys())
            self.cb["values"] = vals
            if vals:
                default = next(
                    (v for v in vals
                     if (mode == "Cash" and "cash" in v.lower())
                     or (mode == "Bank" and "bank" in v.lower())),
                    None,
                )
                if default:
                    self.v_sel.set(default)
                else:
                    self.cb.current(0)
            self._update_jnl()
        except Exception as e:
            messagebox.showerror("Load Error", str(e), parent=self.win)
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass

    def _update_jnl(self):
        mode = self.v_mode.get()
        sel = self.v_sel.get()
        amt = self.total
        if mode == "Room":
            txt = (
                f"Room Transfer:\n  {sel}\n"
                f"  {self.table}  Rs.{amt:,.2f}\n"
                f"  Will post to checkout folio"
            )
        else:
            acc = sel[:30] if sel else "?"
            txt = (
                f"Journal:\n  Dr: {acc}\n      Rs.{amt:,.2f}\n"
                f"  Cr: F&B Income\n      Rs.{amt:,.2f}"
            )
        self.v_jnl.set(txt)

    def _collect(self):
        mode = self.v_mode.get()
        sel = self.v_sel.get()

        if not sel:
            messagebox.showwarning("Select", "Please select an account.", parent=self.win)
            return

        if mode == "Room" and not self._res_map.get(sel):
            messagebox.showwarning(
                "Room Required", "Please select a valid checked-in room.", parent=self.win
            )
            return

        amt = self.total

        if not messagebox.askyesno(
            "Confirm",
            f"Bill B-{self.bill_id:04d}\n{self.table}\nRs.{amt:,.2f}\nCollect?",
            parent=self.win,
        ):
            return

        conn = self.get_conn()
        if not conn:
            return

        try:
            cur = conn.cursor()
            cur.execute("BEGIN TRANSACTION")
            cur.execute("SELECT order_id FROM fb_bills WHERE id=?", (self.bill_id,))
            row = cur.fetchone()
            if not row:
                raise Exception(f"Bill ID {self.bill_id} not found.")
            order_id = row[0]

            if mode == "Room":
                res_id = self._res_map[sel]
                desc = f"Food Bill {self.table} | {date.today()} | Rs.{amt:,.2f}"
                cur.execute("""
                    INSERT INTO folio_charges
                        (reservation_id, charge_date, description, amount, charge_type, added_by)
                    VALUES (?, DATE('now'), ?, ?, 'F&B', ?)
                """, (res_id, desc, amt, self.user["id"]))
                folio_id = cur.lastrowid

                # Create journal entry for room folio transfer
                narr = f"Food Bill {self.table} transferred to Room (Bill: {self.bill_id}) - Room Folio"
                cur.execute("""
                    INSERT INTO journal_entries
                        (entry_date, ref_type, ref_id, narration, created_by, created_at,
                         source_module, source_table, source_id, voucher_type, voucher_no, folio_id)
                    VALUES (date('now'), 'FOLIO_CHARGE', ?, ?, ?, datetime('now','localtime'),
                            'ROOM_FOLIO', 'folio_charges', ?, 'FOLIO_CHARGE', ?, ?)
                """, (folio_id, narr, self.user["id"], folio_id, f'FC-{folio_id:04d}', folio_id))
                jid = cur.lastrowid

                # Link journal entry to folio charge
                cur.execute("""
                    UPDATE folio_charges SET journal_id = ? WHERE id = ?
                """, (jid, folio_id))

                cur.execute("""
                    INSERT INTO fb_collections
                        (bill_id, order_id, coll_date, coll_type, amount, created_by)
                    VALUES (?, ?, date('now'), ?, ?, ?)
                """, (self.bill_id, order_id, mode, amt, self.user["id"]))
                cur.execute("UPDATE fb_bills SET status='Paid' WHERE id=?", (self.bill_id,))
                conn.commit()
                try:
                    coll_id = cur.lastrowid
                    # print("Collection Posted:", coll_id)
                    # print("Bill Marked Paid:", self.bill_id)
                except Exception:
                    pass
                messagebox.showinfo(
                    "Done", "Transferred to room folio.", parent=self.win
                )
            else:
                acc_id = self._map.get(sel)
                cur.execute("SELECT id FROM coa WHERE code='2000' OR name LIKE '%Food%' LIMIT 1")
                r = cur.fetchone()
                fb_id = r[0] if r else None
                narr = f"Food Sales {self.table} (Bill: {self.bill_id}) - {mode}"

                cur.execute("""
                    INSERT INTO journal_entries
                        (entry_date, ref_type, ref_id, narration, created_by, created_at,
                         source_module, source_table, source_id, voucher_type, voucher_no)
                    VALUES (date('now'), 'FB_BILL', ?, ?, ?, datetime('now','localtime'),
                            'FOOD_BILL', 'fb_bills', ?, 'BILL', ?)
                """, (self.bill_id, narr, self.user["id"], self.bill_id, f'B-{self.bill_id:04d}'))
                jid = cur.lastrowid

                if acc_id:
                    cur.execute("""
                        INSERT INTO journal_lines (entry_id, account_id, debit, credit, narration)
                        VALUES (?,?,?,0,?)
                    """, (jid, acc_id, amt, narr))
                if fb_id:
                    cur.execute("""
                        INSERT INTO journal_lines (entry_id, account_id, debit, credit, narration)
                        VALUES (?,?,0,?,?)
                    """, (jid, fb_id, amt, narr))

                cur.execute("""
                    INSERT INTO fb_collections
                        (bill_id, order_id, coll_date, coll_type, amount, created_by, journal_id)
                    VALUES (?, ?, date('now'), ?, ?, ?, ?)
                """, (self.bill_id, order_id, mode, amt, self.user["id"], jid))
                cur.execute("UPDATE fb_bills SET status='Paid' WHERE id=?", (self.bill_id,))
                conn.commit()
                try:
                    coll_id = cur.lastrowid
                    # print("Collection Posted:", coll_id)
                    # print("Bill Marked Paid:", self.bill_id)
                except Exception:
                    pass
                messagebox.showinfo(
                    "Done",
                    f"Rs.{amt:,.2f} collected.\nMode: {mode}\nJournal #{jid}",
                    parent=self.win,
                )

            self.win.destroy()
            self.on_done()

        except Exception as e:
            try:
                conn.rollback()
            except Exception:
                pass
            messagebox.showerror("Error", f"Settlement failed: {e}", parent=self.win)
        finally:
            try:
                cur.close()
                conn.close()
            except Exception:
                pass
