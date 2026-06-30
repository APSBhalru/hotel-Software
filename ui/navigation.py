"""Module registry and navigation labels for the main menu."""

MODULES = {
    "dashboard": ("ui.views.dashboard", "show"),
    "front_office": ("ui.views.front_office", "show"),
    "setup": ("ui.views.setup", "show"),
    "accounts_masters": ("ui.views.accounts_masters", "show"),
    "menu_group": ("ui.views.menu_group", "show"),
    "menu_item": ("ui.views.menu_item", "show"),
    "housekeeping": ("ui.views.housekeeping", "show"),
    "kot": ("ui.views.kot", "show"),
    "fb_billing": ("ui.views.bill_collection", "show"),
    "fb_reports": ("ui.views.fb_reports", "show"),
    "journal": ("ui.views.journal", "show"),
    "ledger": ("ui.views.ledger", "show"),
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
    "accounts_masters": "Setup / Accounts Masters",
    "fb": "F & B",
    "billing": "Billing",
    "housekeeping": "House Keeping",
    "guest_history": "Guest History",
    "reports": "Reports",
    "tax_report": "Tax Report",
    "menu_group": "Menu Group Master",
    "menu_item": "Menu Item Master",
    "fb_billing": "Restaurant Billing",
    "kot": "KOT / Food Bill",
    "journal": "Journal Entries",
    "ledger": "Ledger Inquiry",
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
        ("Accounts Masters", "accounts_masters", ""),
    ]),
    (" F & B", [
        ("Menu Group Master", "menu_group", ""),
        ("Menu Item Master", "menu_item", ""),
        ("KOT Entry", "kot", ""),
        ("F&B Billing", "fb_billing", ""),
        ("F&B Reports", "fb_reports", ""),
    ]),
    ("Billing", [
        ("F&B Billing", "fb_billing", ""),
        ("Transfer to Room", "front_office", ""),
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
        ("Ledger Inquiry", "ledger", ""),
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
