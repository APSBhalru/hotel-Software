"""One-time script: port old_hms_files to ui/views with SQLite-compatible imports."""

from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
OLD = ROOT / "old_hms_files"
NEW = ROOT / "ui" / "views"

MAPPING = {
    "front_office.py": "front_office.py",
    "housekeeping.py": "housekeeping.py",
    "fb.py": "fb.py",
    "menu_setup.py": "menu_setup.py",
    "billing.py": "billing.py",
    "kot.py": "kot.py",
    "journal.py": "journal.py",
    "trial_balance.py": "trial_balance.py",
    "profit_loss.py": "profit_loss.py",
    "balance_sheet.py": "balance_sheet.py",
    "reports.py": "reports.py",
    "tax_report.py": "tax_report.py",
}

HEADER = '''"""Ported HMS module — adapted for modular SQLite HMS."""
from database import get_conn
from ui.styles import CLR
'''

CLR_BLOCK = re.compile(
    r"\nCLR\s*=\s*\{.*?\}\n",
    re.DOTALL,
)

PRINT_FUNCS = [
    ("def _show_print_window", "from utils.print_utils import show_print_window as _show_print_window\ndef _show_print_window_unused"),
    ("def _print_text", "from utils.print_utils import show_print_window as _print_text_unused\ndef _print_text"),
    ("def print_text", "from utils.print_utils import show_print_window as print_text"),
]


def port_file(name: str, dest: str) -> None:
    src = OLD / name
    text = src.read_text(encoding="utf-8")
    text = CLR_BLOCK.sub("\n", text, count=1)
    if "from database import get_conn" not in text:
        text = HEADER + text
    text = text.replace("BASE_DIR = os.path.dirname", "# BASE_DIR = os.path.dirname")
    # Fix kot cgst bug
    if name == "kot.py":
        text = text.replace(
            "sgst = round(sub * 0.025, 2)\n        total = round(sub + cgst + sgst, 2)",
            "cgst = round(sub * 0.025, 2)\n        sgst = round(sub * 0.025, 2)\n        total = round(sub + cgst + sgst, 2)",
            1,
        )
    (NEW / dest).write_text(text, encoding="utf-8")
    print(f"Ported {name} -> {dest}")


if __name__ == "__main__":
    for src, dest in MAPPING.items():
        port_file(src, dest)
