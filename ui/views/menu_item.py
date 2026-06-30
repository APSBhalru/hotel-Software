"""Menu Item Master Module - Structural Update."""
import tkinter as tk
from tkinter import ttk, messagebox
from ui.styles import CLR
from database.fb_db import get_food_groups, init_fb_db

def show(parent, current_user, get_conn):
    for w in parent.winfo_children(): w.destroy()
    FoodItemMasterFrame(parent, current_user, get_conn)

class FoodItemMasterFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.get_conn = get_conn
        self._cur_id = None
        init_fb_db()  # Ensure tables exist
        self._build()
        self._load_groups()
        self._generate_code()

    def _build(self):
        ACCENT_MINT = "#E8F5E9"
        BTN_STYLE = {"relief": "raised", "bd": 3, "font": ("Arial", 9, "bold")}

        hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        tk.Label(hdr, text="🍔 Menu Item Master", font=("Arial", 13, "bold"), bg=CLR["hdr"], fg="white").pack(side="left", padx=16)

        main = tk.Frame(self.parent, bg=CLR["bg"], padx=20, pady=10)
        main.pack(fill="both", expand=True)

        # Form Card
        f = tk.LabelFrame(main, text=" Item Details ", bg="white", padx=15, pady=15, font=("Arial", 10, "bold"), fg=CLR["accent"])
        f.pack(fill="x", pady=5)

        tk.Label(f, text="Item Code:", bg="white").grid(row=0, column=0, sticky="w")
        self.ent_code = tk.Entry(f, width=20, state="readonly", readonlybackground=ACCENT_MINT)
        self.ent_code.grid(row=0, column=1, sticky="w", padx=10)

        tk.Label(f, text="Item Name:", bg="white").grid(row=0, column=2, sticky="w")
        self.ent_name = tk.Entry(f, width=30); self.ent_name.grid(row=0, column=3, padx=10, pady=5)

        tk.Label(f, text="Group:", bg="white").grid(row=1, column=0, sticky="w")
        self.cb_group = ttk.Combobox(f, state="readonly", width=25)
        self.cb_group.grid(row=1, column=1, padx=10)
        self.cb_group.bind("<<ComboboxSelected>>", self._on_group_select)

        tk.Label(f, text="Rest. Rate:", bg="white").grid(row=1, column=2, sticky="w")
        self.ent_rate = tk.Entry(f, width=15); self.ent_rate.grid(row=1, column=3, padx=10, pady=5, sticky="w")

        tk.Label(f, text="Room Svc Rate:", bg="white").grid(row=2, column=0, sticky="w")
        self.ent_rs_rate = tk.Entry(f, width=15); self.ent_rs_rate.grid(row=2, column=1, padx=10, pady=5, sticky="w")

        tk.Label(f, text="Tax %:", bg="white").grid(row=2, column=2, sticky="w")
        self.ent_tax = tk.Entry(f, width=15, state="readonly", readonlybackground=ACCENT_MINT)
        self.ent_tax.grid(row=2, column=3, padx=10, sticky="w")

        # Buttons
        btn_f = tk.Frame(main, bg=CLR["bg"], pady=10)
        btn_f.pack(fill="x")
        
        btns = [
            ("Add", self._clear, "#D5F5E3"),
            ("Save", self._save, "#EAFAF1"),
            ("Delete", self._delete, "#FDEDEC"),
            ("Find", self._open_find, "#E8F8F5"),
            ("Close", lambda: None, "#F2F3F4")
        ]
        self.btn_widgets = {}
        for txt, cmd, clr in btns:
            b = tk.Button(btn_f, text=txt, command=cmd, bg=clr, width=10, **BTN_STYLE)
            b.pack(side="left", padx=4)
            self.btn_widgets[txt] = b

        # Keyboard Navigation
        self.ent_name.bind("<Return>", lambda e: self.cb_group.focus())
        self.cb_group.bind("<Return>", lambda e: self.ent_rate.focus())
        self.ent_rate.bind("<Return>", lambda e: self.ent_rs_rate.focus())
        self.ent_rs_rate.bind("<Return>", lambda e: self.ent_tax.focus())
        self.ent_tax.bind("<Return>", lambda e: self.btn_widgets["Save"].focus())
        self.btn_widgets["Save"].bind("<Return>", lambda e: self._save())

    def _load_groups(self):
        groups = get_food_groups()
        self.group_map = {g[1]: {"id": g[0], "tax": g[2]} for g in groups}
        self.cb_group["values"] = list(self.group_map.keys())

    def _on_group_select(self, e):
        grp = self.group_map.get(self.cb_group.get())
        if grp:
            self.ent_tax.config(state="normal")
            self.ent_tax.delete(0, tk.END); self.ent_tax.insert(0, f"{grp['tax']:.2f}")
            self.ent_tax.config(state="readonly")

    def _generate_code(self):
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("SELECT MAX(id) FROM menu_items")
        max_id = cur.fetchone()[0] or 0
        self.ent_code.config(state="normal")
        self.ent_code.delete(0, tk.END); self.ent_code.insert(0, f"ITM-{max_id + 1:04d}")
        self.ent_code.config(state="readonly")

    def _clear(self):
        self._cur_id = None
        self.ent_name.delete(0, tk.END); self.cb_group.set(""); self._generate_code()
        self.ent_rate.delete(0, tk.END); self.ent_rs_rate.delete(0, tk.END)
        self.ent_tax.config(state="normal"); self.ent_tax.delete(0, tk.END); self.ent_tax.config(state="readonly")
        self.ent_name.focus_set()

    def _save(self):
        name = self.ent_name.get().strip()
        grp = self.group_map.get(self.cb_group.get())
        if not name or not grp: return messagebox.showwarning("Warning", "Name and Group are required")
        
        code = self.ent_code.get()

        conn = self.get_conn(); cur = conn.cursor()
        try:
            # 1. Validation Logic: Check for duplicates manually for clear error reporting
            if self._cur_id:
                cur.execute("SELECT id FROM menu_items WHERE item_name=? AND group_id=? AND id!=?", (name, grp['id'], self._cur_id))
            else:
                cur.execute("SELECT id FROM menu_items WHERE item_name=? AND group_id=?", (name, grp['id']))
            
            if cur.fetchone():
                return messagebox.showerror("Duplicate Error", f"Item '{name}' already exists in group '{self.cb_group.get()}'.")

            # 2. Save Logic
            vals = (code, name, grp['id'], float(self.ent_rate.get() or 0), float(self.ent_rs_rate.get() or 0), float(self.ent_tax.get() or 0))
            if self._cur_id:
                cur.execute("UPDATE menu_items SET item_code=?, item_name=?, group_id=?, restaurant_rate=?, room_service_rate=?, tax_percent=? WHERE id=?", vals + (self._cur_id,))
            else:
                # Final check for item_code clash
                cur.execute("SELECT id FROM menu_items WHERE item_code=?", (code,))
                if cur.fetchone():
                    self._generate_code() # Regenerate and update vals if clashed
                    vals = (self.ent_code.get(),) + vals[1:]
                
                cur.execute("INSERT INTO menu_items (item_code, item_name, group_id, restaurant_rate, room_service_rate, tax_percent) VALUES (?,?,?,?,?,?)", vals)
            
            conn.commit(); self._clear()
            messagebox.showinfo("Success", "Item saved successfully")
        except Exception as e:
            messagebox.showerror("Database Error", f"Failed to save item: {e}")
        finally: cur.close()

    def _delete(self):
        if not self._cur_id: return
        if messagebox.askyesno("Confirm", "Delete this item?"):
            conn = self.get_conn(); cur = conn.cursor()
            cur.execute("DELETE FROM menu_items WHERE id=?", (self._cur_id,))
            conn.commit(); self._clear()

    def _open_find(self):
        FindItemWindow(self.parent, self.get_conn, self._on_find_select)

    def _on_find_select(self, data):
        # data: (id, code, name, group_name, rate, tax)
        self._cur_id = data[0]
        self.ent_code.config(state="normal")
        self.ent_code.delete(0, tk.END); self.ent_code.insert(0, data[1])
        self.ent_code.config(state="readonly")
        self.ent_name.delete(0, tk.END); self.ent_name.insert(0, data[2])
        self.cb_group.set(data[3])
        self.ent_rate.delete(0, tk.END); self.ent_rate.insert(0, data[4])
        self.ent_tax.config(state="normal")
        self.ent_tax.delete(0, tk.END); self.ent_tax.insert(0, data[5])
        self.ent_tax.config(state="readonly")

class FindItemWindow(tk.Toplevel):
    def __init__(self, parent, get_conn, on_select):
        super().__init__(parent)
        self.get_conn = get_conn
        self.on_select = on_select
        self.title("Find Menu Item")
        self.geometry("700x450")
        self.grab_set()
        self._build()
        self._load_data()

    def _build(self):
        f = tk.Frame(self, bg="white", padx=10, pady=10)
        f.pack(fill="both", expand=True)

        tk.Label(f, text="Search Item Name or Code:", bg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        self.ent_search = tk.Entry(f)
        self.ent_search.pack(fill="x", pady=5)
        self.ent_search.bind("<KeyRelease>", lambda e: self._load_data())
        self.ent_search.focus_set()

        self.tree = ttk.Treeview(f, columns=("id", "code", "name", "group", "rate", "tax"), show="headings")
        self.tree.heading("id", text="ID"); self.tree.column("id", width=40)
        self.tree.heading("code", text="Code"); self.tree.column("code", width=90)
        self.tree.heading("name", text="Item Name"); self.tree.column("name", width=200)
        self.tree.heading("group", text="Group"); self.tree.column("group", width=120)
        self.tree.heading("rate", text="Rate"); self.tree.column("rate", width=80)
        self.tree.heading("tax", text="Tax %"); self.tree.column("tax", width=70)
        self.tree.pack(fill="both", expand=True)
        
        self.tree.bind("<Double-1>", self._choose)

    def _load_data(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        q = f"%{self.ent_search.get()}%"
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("""
            SELECT mi.id, mi.item_code, mi.item_name, mg.group_name, mi.restaurant_rate, mi.tax_percent
            FROM menu_items mi 
            LEFT JOIN menu_groups mg ON mi.group_id = mg.id
            WHERE mi.item_name LIKE ? OR mi.item_code LIKE ?
        """, (q, q))
        for row in cur.fetchall():
            self.tree.insert("", "end", values=tuple(row)) # Fix: tuple conversion
        cur.close()

    def _choose(self, e):
        sel = self.tree.selection()
        if sel:
            self.on_select(self.tree.item(sel[0], "values"))
            self.destroy()