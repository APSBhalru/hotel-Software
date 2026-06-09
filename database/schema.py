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
        company TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reservations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        guest_id INTEGER NOT NULL REFERENCES guests(id),
        room_id INTEGER NOT NULL REFERENCES rooms(id),
        check_in TEXT NOT NULL,
        check_out TEXT NOT NULL,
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
        category_id INTEGER REFERENCES menu_categories(id),
        menu_code TEXT,
        item_name TEXT NOT NULL,
        item_type TEXT DEFAULT 'Veg',
        r_rate REAL DEFAULT 0,
        rs_rate REAL DEFAULT 0,
        k_rate REAL DEFAULT 0,
        tax_pct REAL DEFAULT 0,
        discount_allowed INTEGER DEFAULT 1,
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
        status TEXT DEFAULT 'Pending',
        total_amount REAL DEFAULT 0,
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

DEFAULT_MENU_CATEGORIES = [
    "Starters", "Main Course", "Rice", "Breads", "Beverages",
    "Desserts", "Egg Item", "Non-Veg", "Chinese", "South Indian",
    "Soups", "Salads",
]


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

        return True
    except Exception as exc:
        print(f"Database init error: {exc}")
        return False
