"""Shared print preview window for bills and reports."""

import platform
import subprocess
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox

from ui.styles import CLR


def show_print_window(text: str, title: str, parent) -> None:
    win = tk.Toplevel(parent)
    win.title(f"Print — {title}")
    win.geometry("540x640")
    win.configure(bg=CLR["white"])
    win.grab_set()
    win.update_idletasks()
    x = (win.winfo_screenwidth() - 540) // 2
    y = (win.winfo_screenheight() - 640) // 2
    win.geometry(f"540x640+{x}+{y}")
    win.bind("<Escape>", lambda e: win.destroy())

    tk.Label(
        win,
        text=title,
        font=("Segoe UI", 11, "bold"),
        bg=CLR["header_bg"],
        fg=CLR["white"],
    ).pack(fill="x", ipady=8)

    txt = tk.Text(win, font=("Courier New", 9), bg="#FFFFF0", fg="#111", relief="flat", padx=10, pady=8)
    txt.pack(fill="both", expand=True, padx=8, pady=8)
    txt.insert("1.0", text)
    txt.config(state="disabled")

    btn_f = tk.Frame(win, bg="#E8EDF5", height=46)
    btn_f.pack(fill="x", side="bottom")
    btn_f.pack_propagate(False)

    def do_print():
        try:
            tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
            tmp.write(text)
            path = tmp.name
            tmp.close()
            if platform.system() == "Windows":
                subprocess.run(["notepad.exe", "/p", path], timeout=10)
            else:
                subprocess.run(["lpr", path], check=True)
            messagebox.showinfo("Print", "Sent to printer.", parent=win)
        except Exception:
            try:
                subprocess.Popen(["notepad.exe", path])
                messagebox.showinfo("Print", "Opened in Notepad — use Ctrl+P to print.", parent=win)
            except Exception:
                messagebox.showwarning("Print", "Could not print automatically. Use Save File.", parent=win)

    def save_file():
        path = filedialog.asksaveasfilename(
            parent=win,
            defaultextension=".txt",
            filetypes=[("Text", "*.txt"), ("All", "*.*")],
            initialfile=f"{title}.txt",
        )
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
            messagebox.showinfo("Saved", f"File saved:\n{path}", parent=win)

    tk.Button(
        btn_f, text="Print", font=("Segoe UI", 10, "bold"),
        bg=CLR["success"], fg=CLR["white"], relief="flat", cursor="hand2",
        padx=16, pady=6, command=do_print,
    ).pack(side="right", padx=8, pady=6)
    tk.Button(
        btn_f, text="Save File", font=("Segoe UI", 9),
        bg=CLR["accent"], fg=CLR["white"], relief="flat", cursor="hand2",
        padx=12, pady=6, command=save_file,
    ).pack(side="right", pady=6)
    tk.Button(
        btn_f, text="Close", font=("Segoe UI", 9),
        bg=CLR["danger"], fg=CLR["white"], relief="flat", cursor="hand2",
        padx=12, pady=6, command=win.destroy,
    ).pack(side="right", padx=4, pady=6)

    win.bind("<Control-p>", lambda e: do_print())
    win.bind("<Control-P>", lambda e: do_print())
