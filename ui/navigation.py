"""Module registry and navigation labels for the main menu."""

MODULES = {
    "dashboard": ("ui.views.dashboard", "show"),
    "front_office": ("ui.views.front_office", "show"),
    "setup": ("ui.views.setup", "show"),
    "menu_setup": ("ui.views.menu_setup", "show"),
    "fb": ("ui.views.fb", "show"),
    "billing": ("ui.views.billing", "show"),
    "housekeeping": ("ui.views.housekeeping", "show"),
    "kot": ("ui.views.kot", "show"),
    "journal": ("ui.views.journal", "show"),
    "trial_balance": ("ui.views.trial_balance", "show"),
    "profit_loss": ("ui.views.profit_loss", "show"),
    "balance_sheet": ("ui.views.balance_sheet", "show"),
    "reports": ("ui.views.reports", "show"),
    "tax_report": ("ui.views.tax_report", "show"),
    "guest_history": ("ui.views.guest_history", "show"),
}

BREADCRUMBS = {
    "dashboard": "Dashboard",
    "front_office": "Front Office",
    "setup": "Setup",
    "fb": "F & B",
    "billing": "Billing",
    "housekeeping": "House Keeping",
    "guest_history": "Guest History",
    "reports": "Reports",
    "tax_report": "Tax Report",
    "menu_setup": "Menu Setup",
    "kot": "KOT / Food Bill",
    "journal": "Journal Entries",
    "trial_balance": "Trial Balance",
    "profit_loss": "Profit & Loss",
    "balance_sheet": "Balance Sheet",
}

MENUS = [
    (" Dashboard", [("Dashboard", "dashboard", "")]),
    ("Front Office", [
        ("New Reservation", "front_office", ""),
        ("Check-In", "front_office", ""),
        ("Check-Out", "front_office", ""),
        ("Folio / Bill", "front_office", ""),
        ("Tax Report", "tax_report", ""),
    ]),
    ("Setup", [
        ("Hotel Info", "setup", ""),
        ("Room Types", "setup", ""),
        ("Rooms", "setup", ""),
        ("Users", "setup", ""),
    ]),
    (" F & B", [
        ("Menu Setup", "menu_setup", ""),
        ("Menu Items", "fb", ""),
        ("New Order", "fb", ""),
        ("Orders List", "fb", ""),
    ]),
    ("Billing", [
        ("Food Bill & KOT", "billing", ""),
        ("Transfer to Room", "billing", ""),
        ("Check-Out Bill", "billing", ""),
    ]),
    (" House Keeping", [
        ("HK Tasks", "housekeeping", ""),
        ("Laundry", "housekeeping", ""),
    ]),
    (" Guest History", [
        ("Search Guests", "guest_history", ""),
        ("All Guests", "guest_history", ""),
    ]),
    ("Reports", [
        ("Reservation Report", "reports", ""),
        ("Room Rent Report", "reports", ""),
        ("Food Bill Report", "reports", ""),
        ("GST / Tax Report", "reports", ""),
        ("Occupancy Report", "reports", ""),
        ("Pending KOT", "reports", ""),
    ]),
    ("  Accounts", [
        ("KOT / Food Bill", "kot", ""),
        ("Journal Entries", "journal", ""),
        ("Trial Balance", "trial_balance", ""),
        ("Profit & Loss", "profit_loss", ""),
        ("Balance Sheet", "balance_sheet", ""),
    ]),
]


def load_module(key: str):
    import importlib
    if key not in MODULES:
        return None
    mod_path, attr = MODULES[key]
    mod = importlib.import_module(mod_path)
    return getattr(mod, attr, None)
