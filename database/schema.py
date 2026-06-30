"""Database schema definitions, seed data, and initialization."""

from database.connection import DatabaseConnection

SCHEMA_VERSION = 2

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS schema_version (
        version INTEGER NOT NULL PRIMARY KEY,
        applied_at TEXT NOT NULL DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        role TEXT NOT NULL DEFAULT 'staff',
        full_name TEXT NOT NULL,
        active INTEGER NOT NULL DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hotel_info (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS room_types (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        type_name TEXT UNIQUE NOT NULL,
        base_rate REAL NOT NULL DEFAULT 0,
        description TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS rooms (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        room_number TEXT UNIQUE NOT NULL,
        type_id INTEGER REFERENCES room_types(id),
        floor TEXT,
        status TEXT NOT NULL DEFAULT 'Available'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS guests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        first_name TEXT NOT NULL,
        last_name TEXT NOT NULL,
        mobile TEXT,
        email TEXT,
        id_type TEXT,
        id_number TEXT,
        nationality TEXT,
        address TEXT,
        company TEXT,
        gst_number TEXT,
        state_name TEXT,
        company_address TEXT,
        passport_number TEXT,
        passport_issue_date TEXT,
        passport_expiry_date TEXT,
        passport_place TEXT,
        visa_number TEXT,
        visa_issue_date TEXT,
        visa_expiry_date TEXT,
        visa_place TEXT,
        accompanying_person TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guest_id INTEGER NOT NULL REFERENCES guests(id),
        room_id INTEGER NOT NULL REFERENCES rooms(id),
        check_in TEXT NOT NULL,
        check_out TEXT NOT NULL,
        actual_check_in TEXT,
        actual_check_out TEXT,
        adults INTEGER DEFAULT 1,
        children INTEGER DEFAULT 0,
        rate_per_night REAL NOT NULL DEFAULT 0,
        remarks TEXT,
        status TEXT NOT NULL DEFAULT 'Reserved',
        folio_no TEXT,
        created_by INTEGER REFERENCES users(id),
        created_at TEXT DEFAULT (datetime('now'))
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS folio_charges (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER NOT NULL REFERENCES reservations(id),
        charge_date TEXT NOT NULL DEFAULT (date('now')),
        description TEXT,
        amount REAL NOT NULL DEFAULT 0,
        charge_type TEXT DEFAULT 'F&B',
        added_by INTEGER REFERENCES users(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS menu_categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        description TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS menu_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        group_id INTEGER REFERENCES menu_groups(id),
        item_code TEXT UNIQUE,
        item_name TEXT NOT NULL,
        item_type TEXT DEFAULT 'Veg',
        restaurant_rate REAL DEFAULT 0,
        room_service_rate REAL DEFAULT 0,
        tax_percent REAL DEFAULT 0,
        available INTEGER DEFAULT 1,
        price REAL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fb_orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER REFERENCES reservations(id),
        room_id INTEGER REFERENCES rooms(id),
        order_type TEXT,
        order_date TEXT DEFAULT (datetime('now')),
        table_no TEXT,
        guest_name TEXT,
        waiter_name TEXT,
        status TEXT DEFAULT 'Pending',
        total_amount REAL DEFAULT 0,
        total_tax REAL DEFAULT 0,
        grand_total REAL DEFAULT 0,
        posted_to_folio INTEGER DEFAULT 0,
        taken_by INTEGER REFERENCES users(id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fb_order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL REFERENCES fb_orders(id),
        item_id INTEGER NOT NULL REFERENCES menu_items(id),
        quantity INTEGER NOT NULL DEFAULT 1,
        rate REAL NOT NULL DEFAULT 0,
        amount REAL NOT NULL DEFAULT 0
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS hk_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        room_id INTEGER NOT NULL REFERENCES rooms(id),
        task_date TEXT DEFAULT (date('now')),
        task_type TEXT,
        status TEXT DEFAULT 'Pending',
        assigned_to TEXT,
        remarks TEXT,
        completed_at TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS laundry (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        reservation_id INTEGER NOT NULL REFERENCES reservations(id),
        item_name TEXT NOT NULL,
        quantity INTEGER DEFAULT 1,
        rate REAL DEFAULT 0,
        amount REAL DEFAULT 0,
        date TEXT DEFAULT (date('now')),
        status TEXT DEFAULT 'Pending'
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS coa (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        code TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        type TEXT NOT NULL,
        parent_id INTEGER REFERENCES coa(id),
        description TEXT,
        opening_balance REAL NOT NULL DEFAULT 0,
        opening_balance_type TEXT NOT NULL DEFAULT 'Dr',
        address TEXT,
        mobile TEXT,
        gst_no TEXT,
        pan_no TEXT,
        email TEXT,
        is_group INTEGER NOT NULL DEFAULT 0,
        is_cash_ledger INTEGER NOT NULL DEFAULT 0,
        is_bank_ledger INTEGER NOT NULL DEFAULT 0,
        is_party_ledger INTEGER NOT NULL DEFAULT 0,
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
        created_by INTEGER REFERENCES users(id),
        created_at TEXT DEFAULT (datetime('now', 'localtime'))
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
    CREATE TABLE IF NOT EXISTS debtors (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE NOT NULL,
        contact TEXT,
        email TEXT,
        address TEXT,
        gstin TEXT,
        credit_limit REAL DEFAULT 0,
        is_active INTEGER DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS day_close (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        close_date TEXT UNIQUE NOT NULL,
        closed_by INTEGER REFERENCES users(id),
        closed_at TEXT DEFAULT (datetime('now')),
        remarks TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS fb_collections (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL REFERENCES fb_orders(id),
        bill_id INTEGER REFERENCES fb_bills(id),
        coll_date TEXT DEFAULT (date('now')),
        coll_type TEXT NOT NULL,
        amount REAL NOT NULL,
        debtor_id INTEGER REFERENCES debtors(id),
        room_id INTEGER REFERENCES rooms(id),
        journal_id INTEGER REFERENCES journal_entries(id),
        created_by INTEGER REFERENCES users(id),
        created_at TEXT DEFAULT (datetime('now'))
    )
    """,
]

DEFAULT_HOTEL_INFO = [
    ("hotel_name", "My Hotel"),
    ("address", "123, Main Road"),
    ("phone", "+91 99999 99999"),
    ("email", "info@hotel.com"),
    ("gstin", ""),
    ("check_out_time", "11:00"),
]

DEFAULT_ROOM_TYPES = [
    ("Standard", 1500.0),
    ("Deluxe", 2500.0),
    ("Suite", 4500.0),
]

DEFAULT_COA = [
    ("1000", "Cash Account", "Asset"),
    ("1001", "Bank Account", "Asset"),
    ("1100", "Debtors Control", "Asset"),
    ("1200", "Room Debtors", "Asset"),
    ("1300", "Advance from Guests", "Liability"),
    ("2000", "Food & Bev Income", "Income"),
    ("2100", "Room Rent Income", "Income"),
    ("2200", "Laundry Income", "Income"),
    ("2300", "Other Income", "Income"),
    ("3000", "Creditors", "Liability"),
    ("3100", "GST Payable", "Liability"),
    ("4000", "Salaries Expense", "Expense"),
    ("4100", "Utilities Expense", "Expense"),
    ("4200", "Food & Bev Cost", "Expense"),
    ("4300", "Maintenance Expense", "Expense"),
    ("4400", "Other Expense", "Expense"),
    ("5000", "Capital Account", "Equity"),
]

DEFAULT_LEDGER_GROUPS = [
    ("Capital Account", None, "Liability"),
    ("Current Assets", None, "Asset"),
    ("Current Liabilities", None, "Liability"),
    ("Sundry Debtors", "Current Assets", "Asset"),
    ("Sundry Creditors", "Current Liabilities", "Liability"),
    ("Direct Income", None, "Income"),
    ("Indirect Income", None, "Income"),
    ("Direct Expenses", None, "Expense"),
    ("Indirect Expenses", None, "Expense"),
    ("Cash-in-Hand", "Current Assets", "Asset"),
    ("Bank Accounts", "Current Assets", "Asset"),
    ("Duties & Taxes", "Current Liabilities", "Liability"),
    ("Fixed Assets", None, "Asset"),
    ("Loans & Advances", "Current Assets", "Asset"),
]

DEFAULT_LEDGERS = [
    ("Cash in Hand", "Cash-in-Hand", "Asset", 1, 0, 0),
    ("Main Cash", "Cash-in-Hand", "Asset", 1, 0, 0),
    ("Hotel Sales", "Direct Income", "Income", 0, 0, 0),
    ("Room Rent Income", "Direct Income", "Income", 0, 0, 0),
    ("Food Sales", "Direct Income", "Income", 0, 0, 0),
    ("GST Output", "Duties & Taxes", "Liability", 0, 0, 0),
    ("GST Input", "Duties & Taxes", "Asset", 0, 0, 0),
    ("SBI Bank", "Bank Accounts", "Asset", 0, 1, 0),
    ("HDFC Bank", "Bank Accounts", "Asset", 0, 1, 0),
    ("ICICI Bank", "Bank Accounts", "Asset", 0, 1, 0),
    ("Petty Cash", "Cash-in-Hand", "Asset", 1, 0, 0),
]

DEFAULT_MENU_CATEGORIES = [
    "Starters", "Main Course", "Rice", "Breads", "Beverages",
    "Desserts", "Egg Item", "Non-Veg", "Chinese", "South Indian",
    "Soups", "Salads",
]


def _column_exists(conn, table: str, column: str) -> bool:
    return any(row[1] == column for row in conn.execute(f"PRAGMA table_info({table})").fetchall())


def _ensure_column(conn, table: str, column: str, definition: str) -> None:
    if not _column_exists(conn, table, column):
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def _find_coa_id(conn, name: str, is_group: int | None = None):
    if is_group is None:
        row = conn.execute(
            "SELECT id FROM coa WHERE LOWER(name)=LOWER(?) ORDER BY id LIMIT 1",
            (name,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT id FROM coa WHERE LOWER(name)=LOWER(?) AND COALESCE(is_group,0)=? ORDER BY id LIMIT 1",
            (name, is_group),
        ).fetchone()
    return row[0] if row else None


def _next_coa_code(conn, prefix: str) -> str:
    row = conn.execute(
        "SELECT code FROM coa WHERE code LIKE ? ORDER BY code DESC LIMIT 1",
        (f"{prefix}%",),
    ).fetchone()
    if not row:
        return f"{prefix}001"
    try:
        return f"{prefix}{int(str(row[0])[len(prefix):]) + 1:03d}"
    except Exception:
        return f"{prefix}001"


def ensure_accounts_master_defaults(conn) -> None:
    """Add ledger-master columns and seed default groups/ledgers idempotently."""
    columns = [
        ("description", "TEXT"),
        ("opening_balance", "REAL NOT NULL DEFAULT 0"),
        ("opening_balance_type", "TEXT NOT NULL DEFAULT 'Dr'"),
        ("address", "TEXT"),
        ("mobile", "TEXT"),
        ("gst_no", "TEXT"),
        ("pan_no", "TEXT"),
        ("email", "TEXT"),
        ("is_group", "INTEGER NOT NULL DEFAULT 0"),
        ("is_cash_ledger", "INTEGER NOT NULL DEFAULT 0"),
        ("is_bank_ledger", "INTEGER NOT NULL DEFAULT 0"),
        ("is_party_ledger", "INTEGER NOT NULL DEFAULT 0"),
    ]
    for column, definition in columns:
        _ensure_column(conn, "coa", column, definition)

    group_ids = {}
    for name, parent_name, nature in DEFAULT_LEDGER_GROUPS:
        parent_id = group_ids.get(parent_name) or (_find_coa_id(conn, parent_name, 1) if parent_name else None)
        group_id = _find_coa_id(conn, name, 1)
        if group_id:
            conn.execute("UPDATE coa SET type=?, parent_id=?, is_group=1 WHERE id=?", (nature, parent_id, group_id))
        else:
            cur = conn.execute(
                "INSERT INTO coa (code, name, type, parent_id, is_group, is_active) VALUES (?,?,?,?,1,0)",
                (_next_coa_code(conn, "G"), name, nature, parent_id),
            )
            group_id = cur.lastrowid
        group_ids[name] = group_id

    for name, group_name, nature, is_cash, is_bank, is_party in DEFAULT_LEDGERS:
        ledger_id = _find_coa_id(conn, name, 0)
        parent_id = group_ids.get(group_name) or _find_coa_id(conn, group_name, 1)
        if ledger_id:
            conn.execute(
                "UPDATE coa SET parent_id=COALESCE(parent_id, ?), "
                "is_cash_ledger=CASE WHEN ?=1 THEN 1 ELSE is_cash_ledger END, "
                "is_bank_ledger=CASE WHEN ?=1 THEN 1 ELSE is_bank_ledger END, "
                "is_party_ledger=CASE WHEN ?=1 THEN 1 ELSE is_party_ledger END WHERE id=?",
                (parent_id, is_cash, is_bank, is_party, ledger_id),
            )
        else:
            conn.execute(
                "INSERT INTO coa (code, name, type, parent_id, is_group, is_active, "
                "is_cash_ledger, is_bank_ledger, is_party_ledger) VALUES (?,?,?,?,0,1,?,?,?)",
                (_next_coa_code(conn, "L"), name, nature, parent_id, is_cash, is_bank, is_party),
            )


def post_opening_balances(conn) -> None:
    """Rebuild generated opening-balance entries without touching normal journals."""
    rows = conn.execute(
        "SELECT id, opening_balance, opening_balance_type FROM coa "
        "WHERE COALESCE(is_group,0)=0 AND COALESCE(is_active,1)=1 AND COALESCE(opening_balance,0)<>0"
    ).fetchall()

    entry_ids = [row[0] for row in conn.execute(
        "SELECT id FROM journal_entries WHERE ref_type='OPENING_BALANCE'"
    ).fetchall()]
    if entry_ids:
        placeholders = ",".join("?" for _ in entry_ids)
        conn.execute(f"DELETE FROM journal_lines WHERE entry_id IN ({placeholders})", entry_ids)
        conn.execute(f"DELETE FROM journal_entries WHERE id IN ({placeholders})", entry_ids)

    if not rows:
        return

    offset_id = _find_coa_id(conn, "Capital Account", 0) or _find_coa_id(conn, "Opening Balance Equity", 0)
    if offset_id is None:
        cur = conn.execute(
            "INSERT INTO coa (code, name, type, is_group, is_active) VALUES (?,?,?,?,?)",
            (_next_coa_code(conn, "L"), "Opening Balance Equity", "Liability", 0, 1),
        )
        offset_id = cur.lastrowid

    for ledger_id, amount, balance_type in rows:
        amount = abs(float(amount or 0))
        if amount <= 0:
            continue
        entry_id = conn.execute(
            "INSERT INTO journal_entries (entry_date, ref_type, ref_id, narration) "
            "VALUES (date('now'), 'OPENING_BALANCE', ?, 'Opening balance')",
            (ledger_id,),
        ).lastrowid
        if str(balance_type or "Dr").lower() == "cr":
            lines = [
                (entry_id, offset_id, amount, 0, "Opening balance offset"),
                (entry_id, ledger_id, 0, amount, "Opening balance"),
            ]
        else:
            lines = [
                (entry_id, ledger_id, amount, 0, "Opening balance"),
                (entry_id, offset_id, 0, amount, "Opening balance offset"),
            ]
        conn.executemany(
            "INSERT INTO journal_lines (entry_id, account_id, debit, credit, narration) VALUES (?,?,?,?,?)",
            lines,
        )


def initialize_database(db: DatabaseConnection | None = None) -> bool:
    """Create tables and seed defaults. Returns True on success."""
    db = db or DatabaseConnection()
    try:
        with db.session() as conn:
            for ddl in DDL_STATEMENTS:
                conn.execute(ddl)

            conn.execute(
                "INSERT OR IGNORE INTO schema_version (version) VALUES (?)",
                (SCHEMA_VERSION,),
            )

            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM users")
            if cur.fetchone()[0] == 0:
                conn.execute(
                    "INSERT INTO users (username, password, role, full_name) VALUES (?,?,?,?)",
                    ("admin", "admin123", "admin", "Administrator"),
                )

            cur.execute("SELECT COUNT(*) FROM hotel_info")
            if cur.fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO hotel_info (key, value) VALUES (?,?)",
                    DEFAULT_HOTEL_INFO,
                )

            cur.execute("SELECT COUNT(*) FROM room_types")
            if cur.fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO room_types (type_name, base_rate) VALUES (?,?)",
                    DEFAULT_ROOM_TYPES,
                )
                cur.execute("SELECT id, type_name FROM room_types")
                type_map = {r[1]: r[0] for r in cur.fetchall()}
                sample_rooms = []
                for i in range(1, 11):
                    rtype = "Standard" if i <= 5 else "Deluxe" if i <= 8 else "Suite"
                    sample_rooms.append((f"{100 + i}", type_map.get(rtype), "Available"))
                conn.executemany(
                    "INSERT INTO rooms (room_number, type_id, status) VALUES (?,?,?)",
                    sample_rooms,
                )

            # Migrations for existing databases
            migrations = [
                ("guests", "gst_number", "TEXT"),
                ("guests", "state_name", "TEXT"),
                ("guests", "company_address", "TEXT"),
                ("guests", "passport_number", "TEXT"),
                ("guests", "passport_issue_date", "TEXT"),
                ("guests", "passport_expiry_date", "TEXT"),
                ("guests", "passport_place", "TEXT"),
                ("guests", "visa_number", "TEXT"),
                ("guests", "visa_issue_date", "TEXT"),
                ("guests", "visa_expiry_date", "TEXT"),
                ("guests", "visa_place", "TEXT"),
                ("guests", "accompanying_person", "TEXT"),
                ("reservations", "actual_check_in", "TEXT"),
                ("reservations", "actual_check_out", "TEXT"),
            ]
            for table, column, definition in migrations:
                try:
                    conn.execute(f"SELECT {column} FROM {table} LIMIT 1")
                except Exception:
                    try:
                        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
                    except Exception:
                        pass

            cur.execute("SELECT COUNT(*) FROM menu_categories")
            if cur.fetchone()[0] == 0:
                conn.executemany(
                    "INSERT OR IGNORE INTO menu_categories (name) VALUES (?)",
                    [(c,) for c in DEFAULT_MENU_CATEGORIES],
                )

            cur.execute("SELECT COUNT(*) FROM coa")
            if cur.fetchone()[0] == 0:
                conn.executemany(
                    "INSERT INTO coa (code, name, type) VALUES (?,?,?)",
                    DEFAULT_COA,
                )

            ensure_accounts_master_defaults(conn)
            post_opening_balances(conn)

        return True
    except Exception as exc:
        print(f"Database init error: {exc}")
        return False
