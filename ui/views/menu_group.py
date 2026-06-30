"""Menu Group Master Module."""
import tkinter as tk
from tkinter import ttk, messagebox
from ui.styles import CLR
from database.fb_db import init_fb_db

def show(parent, current_user, get_conn):
    for w in parent.winfo_children(): w.destroy()
    MenuGroupMasterFrame(parent, current_user, get_conn)

class MenuGroupMasterFrame:
    def __init__(self, parent, user, get_conn):
        self.parent = parent
        self.get_conn = get_conn
        self._cur_id = None
        init_fb_db()  # Ensure tables exist
        self._build()
        self._generate_code()

    def _build(self):
        # Mint Green Glass Style Accents
        ACCENT_MINT = "#E8F5E9"
        BTN_STYLE = {"relief": "raised", "bd": 3, "font": ("Arial", 9, "bold")}

        hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
        hdr.pack(fill="x")
        tk.Label(hdr, text="📁 Menu Group Master", font=("Arial", 13, "bold"), bg=CLR["hdr"], fg="white").pack(side="left", padx=16)

        main = tk.Frame(self.parent, bg=CLR["bg"], padx=30, pady=20)
        main.pack(fill="both", expand=True)

        # Form Container
        f = tk.LabelFrame(main, text=" Group Details ", bg="white", padx=20, pady=20, font=("Arial", 10, "bold"), fg=CLR["accent"])
        f.pack(fill="x")

        tk.Label(f, text="Group Code:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_code = tk.Entry(f, width=20, state="readonly", readonlybackground=ACCENT_MINT)
        self.ent_code.grid(row=0, column=1, sticky="w", padx=10)

        tk.Label(f, text="Group Name:", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_name = tk.Entry(f, width=40)
        self.ent_name.grid(row=1, column=1, sticky="w", padx=10)

        tk.Label(f, text="Tax %:", bg="white").grid(row=2, column=0, sticky="w", pady=5)
        self.ent_tax = tk.Entry(f, width=15)
        self.ent_tax.grid(row=2, column=1, sticky="w", padx=10)
        self.ent_tax.insert(0, "0.00")

        # 3D Style Button Bar
        btn_f = tk.Frame(main, bg=CLR["bg"], pady=20)
        btn_f.pack(fill="x")

        btns = [
            ("Add", self._clear, "#D5F5E3"),
            ("Edit", self._edit, "#EBF5FB"),
            ("Delete", self._delete, "#FDEDEC"),
            ("Save", self._save, "#EAFAF1"),
            ("Cancel", self._clear, "#FEF9E7"),
            ("Find", self._open_find, "#E8F8F5"),
            ("Print", lambda: None, "#F4ECF7"),
            ("Close", lambda: self.parent.winfo_children()[0].destroy() if self.parent.winfo_children() else None, "#F2F3F4")
        ]

        self.btn_widgets = {}
        for txt, cmd, clr in btns:
            b = tk.Button(btn_f, text=txt, command=cmd, bg=clr, width=10, **BTN_STYLE)
            b.pack(side="left", padx=4)
            self.btn_widgets[txt] = b

        # Keyboard Navigation
        self.ent_name.bind("<Return>", lambda e: self.ent_tax.focus())
        self.ent_tax.bind("<Return>", lambda e: self.btn_widgets["Save"].focus())
        self.btn_widgets["Save"].bind("<Return>", lambda e: self._save())

    def _generate_code(self):
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("SELECT MAX(id) FROM menu_groups")
        max_id = cur.fetchone()[0] or 0
        self.ent_code.config(state="normal")
        self.ent_code.delete(0, tk.END)
        self.ent_code.insert(0, f"GRP-{max_id + 1:03d}")
        self.ent_code.config(state="readonly")

    def _save(self):
        name = self.ent_name.get().strip()
        try:
            tax = float(self.ent_tax.get() or 0)
        except ValueError:
            return messagebox.showerror("Error", "Invalid Tax %")

        if not name: return messagebox.showwarning("Warning", "Group Name is required")

        conn = self.get_conn(); cur = conn.cursor()
        try:
            if self._cur_id:
                cur.execute("UPDATE menu_groups SET group_name=?, tax_percent=? WHERE id=?", (name, tax, self._cur_id))
            else:
                cur.execute("INSERT INTO menu_groups (group_code, group_name, tax_percent, is_active) VALUES (?,?,?,1)", 
                            (self.ent_code.get(), name, tax))
            conn.commit()
            messagebox.showinfo("Success", "Group saved successfully")
            self._clear()
        except Exception as e:
            messagebox.showerror("Error", f"Could not save group: {e}. Group Name must be unique.")
        finally: cur.close()

    def _edit(self):
        if not self._cur_id: return messagebox.showinfo("Info", "Use 'Find' to select a group to edit")

    def _delete(self):
        if not self._cur_id: return
        if not messagebox.askyesno("Confirm", "Delete this group?"): return
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("DELETE FROM menu_groups WHERE id=?", (self._cur_id,))
        conn.commit(); self._clear()

    def _clear(self):
        self._cur_id = None
        self.ent_name.delete(0, tk.END)
        self.ent_tax.delete(0, tk.END)
        self.ent_tax.insert(0, "0.00")
        self._generate_code()
        self.ent_name.focus_set()

    def _open_find(self):
        FindGroupWindow(self.parent, self.get_conn, self._on_find_select)

    def _on_find_select(self, data):
        # data: (id, name, tax, code)
        self._cur_id = data[0]
        self.ent_code.config(state="normal")
        self.ent_code.delete(0, tk.END); self.ent_code.insert(0, data[3])
        self.ent_code.config(state="readonly")
        self.ent_name.delete(0, tk.END); self.ent_name.insert(0, data[1])
        self.ent_tax.delete(0, tk.END); self.ent_tax.insert(0, data[2])

class FindGroupWindow(tk.Toplevel):
    def __init__(self, parent, get_conn, on_select):
        super().__init__(parent)
        self.get_conn = get_conn
        self.on_select = on_select
        self.title("Find Menu Group")
        self.geometry("500x400")
        self.grab_set()
        self._build()
        self._load_data()

    def _build(self):
        f = tk.Frame(self, bg="white", padx=10, pady=10)
        f.pack(fill="both", expand=True)

        tk.Label(f, text="Search Group Name:", bg="white", font=("Arial", 9, "bold")).pack(anchor="w")
        self.ent_search = tk.Entry(f)
        self.ent_search.pack(fill="x", pady=5)
        self.ent_search.bind("<KeyRelease>", lambda e: self._load_data())
        self.ent_search.focus_set()

        self.tree = ttk.Treeview(f, columns=("id", "name", "tax", "code"), show="headings")
        self.tree.heading("id", text="ID"); self.tree.column("id", width=40)
        self.tree.heading("code", text="Code"); self.tree.column("code", width=100)
        self.tree.heading("name", text="Group Name"); self.tree.column("name", width=200)
        self.tree.heading("tax", text="Tax %"); self.tree.column("tax", width=80)
        self.tree.pack(fill="both", expand=True)
        
        self.tree.bind("<Double-1>", self._choose)

    def _load_data(self):
        for r in self.tree.get_children(): self.tree.delete(r)
        q = f"%{self.ent_search.get()}%"
        conn = self.get_conn(); cur = conn.cursor()
        cur.execute("SELECT id, group_name, tax_percent, group_code FROM menu_groups WHERE group_name LIKE ?", (q,))
        for row in cur.fetchall(): self.tree.insert("", "end", values=tuple(row))
        cur.close()

    def _choose(self, e):
        sel = self.tree.selection()
        if sel:
            self.on_select(self.tree.item(sel[0], "values"))
            self.destroy()