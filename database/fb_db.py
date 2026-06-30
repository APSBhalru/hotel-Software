"""F&B Database helpers and schema initialization."""
import sqlite3
from database import get_conn

def init_fb_db():
    """Initialize all F&B related tables."""
    conn = get_conn()
    if not conn: return
    cur = conn.cursor()
    
    # 1. Menu Groups
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu_groups (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_code TEXT UNIQUE NOT NULL,
            group_name TEXT UNIQUE NOT NULL,
            tax_percent REAL DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
        )
    """)
    

    # Migration: Add group_code and is_active to menu_groups if missing
    for col, definition in [("group_code", "TEXT"), ("is_active", "INTEGER DEFAULT 1")]:
        try:
            cur.execute(f"SELECT {col} FROM menu_groups LIMIT 1")
        except sqlite3.OperationalError:
            cur.execute(f"ALTER TABLE menu_groups ADD COLUMN {col} {definition}")
            if col == "group_code":
                cur.execute("UPDATE menu_groups SET group_code = 'GRP-' || printf('%03d', id) WHERE group_code IS NULL")
            conn.commit()

    # 2. Menu Items
    cur.execute("""
        CREATE TABLE IF NOT EXISTS menu_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_code TEXT UNIQUE NOT NULL,
            item_name TEXT NOT NULL,
            group_id INTEGER REFERENCES menu_groups(id),
            restaurant_rate REAL DEFAULT 0,
            room_service_rate REAL DEFAULT 0,
            tax_percent REAL DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (CURRENT_TIMESTAMP),
            UNIQUE(group_id, item_name)
        )
    """)

    # Migration: Add item_code if it doesn't exist (for older databases)
    try:
        cur.execute("SELECT item_code FROM menu_items LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute("ALTER TABLE menu_items ADD COLUMN item_code TEXT")
        # Populate existing items with a generated code
        cur.execute("UPDATE menu_items SET item_code = 'ITM-' || printf('%04d', id) WHERE item_code IS NULL OR item_code = ''")
        conn.commit()

    # Migration: Add group_id and rate columns if they don't exist
    migrations = [
        ("group_id", "INTEGER REFERENCES menu_groups(id)", "category_id"),
        ("restaurant_rate", "REAL DEFAULT 0", "r_rate"),
        ("room_service_rate", "REAL DEFAULT 0", "rs_rate"),
        ("tax_percent", "REAL DEFAULT 0", "tax_pct"),
        ("is_active", "INTEGER DEFAULT 1", "available")
    ]
    
    for col_name, col_def, old_col in migrations:
        try:
            cur.execute(f"SELECT {col_name} FROM menu_items LIMIT 1")
        except sqlite3.OperationalError:
            try:
                cur.execute(f"ALTER TABLE menu_items ADD COLUMN {col_name} {col_def}")
                # Try to migrate data from old column name if it exists
                try:
                    cur.execute(f"UPDATE menu_items SET {col_name} = {old_col}")
                except sqlite3.OperationalError:
                    pass # Old column didn't exist either
                conn.commit()
            except Exception as e:
                print(f"Migration error for {col_name}: {e}")



    # 3. KOT Header
    cur.execute("""
        CREATE TABLE IF NOT EXISTS kot_header (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kot_date TEXT NOT NULL,
            room_no TEXT,
            guest_name TEXT,
            table_no TEXT,
            waiter_name TEXT,
            total_amount REAL DEFAULT 0,
            total_tax REAL DEFAULT 0,
            grand_total REAL DEFAULT 0,
            status TEXT DEFAULT 'Pending', -- Pending, Billed, Cancelled
            created_by INTEGER,
            created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
        )
    """)

    # Migration: Comprehensive check for fb_orders columns (Fixes guest_name error)
    fb_cols = [
        ("guest_name", "TEXT"),
        ("waiter_name", "TEXT"),
        ("total_tax", "REAL DEFAULT 0"),
        ("grand_total", "REAL DEFAULT 0"),
        ("status", "TEXT DEFAULT 'Pending'"),
        ("total_amount", "REAL DEFAULT 0"),
        ("order_type", "TEXT"),
        ("table_no", "TEXT"),
        ("reservation_id", "INTEGER"),
        ("room_id", "INTEGER"),
        ("posted_to_folio", "INTEGER DEFAULT 0"),
        ("taken_by", "INTEGER"),
        ("bill_id", "INTEGER REFERENCES fb_bills(id)")
    ]
    for col, defn in fb_cols:
        try:
            cur.execute(f"SELECT {col} FROM fb_orders LIMIT 1")
        except sqlite3.OperationalError:
            try:
                cur.execute(f"ALTER TABLE fb_orders ADD COLUMN {col} {defn}")
                conn.commit()
            except: pass

    # Migration: Add status to kot_header if missing
    try:
        cur.execute("SELECT status FROM kot_header LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute("ALTER TABLE kot_header ADD COLUMN status TEXT DEFAULT 'Pending'")
        conn.commit()

    # 4. KOT Detail
    cur.execute("""
        CREATE TABLE IF NOT EXISTS kot_detail (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kot_id INTEGER REFERENCES kot_header(id),
            item_id INTEGER REFERENCES menu_items(id),
            item_name TEXT,
            qty INTEGER,
            rate REAL,
            tax_percent REAL,
            amount REAL
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fb_bills (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_no TEXT UNIQUE,
            order_id INTEGER,

            bill_date TEXT DEFAULT (CURRENT_DATE),
            table_no TEXT,
            guest_name TEXT,
            waiter_name TEXT,

            sub_total REAL DEFAULT 0,
            discount_amt REAL DEFAULT 0,
            tax_amt REAL DEFAULT 0,
            grand_total REAL DEFAULT 0,
            net_amount REAL DEFAULT 0,

            status TEXT DEFAULT 'Open',
            created_by INTEGER,
            created_at TEXT DEFAULT (CURRENT_TIMESTAMP),
            FOREIGN KEY(order_id) REFERENCES fb_orders(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS fb_bill_items (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            bill_id     INTEGER NOT NULL REFERENCES fb_bills(id),
            item_name   TEXT NOT NULL,
            qty         REAL DEFAULT 1,
            rate        REAL DEFAULT 0,
            amount      REAL DEFAULT 0
        )
    """)
# fb_bills migration
#     fb_bill_cols = [
#         ("table_no", "TEXT"),
#         ("guest_name", "TEXT"),
#         ("waiter_name", "TEXT"),
#         ("grand_total", "REAL DEFAULT 0"),
#         ("created_by", "INTEGER")
#     ]

# # for col, defn in fb_bill_cols:
# try:
#         cur.execute(f"SELECT {col} FROM fb_bills LIMIT 1")
# except sqlite3.OperationalError:
#     cur.execute(
#         f"ALTER TABLE fb_bills ADD COLUMN {col} {defn}"
#     )
#     conn.commit()
    # 5. F&B Collections/Bills
    cur.execute("""
        CREATE TABLE IF NOT EXISTS fb_collections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id INTEGER,
            bill_no TEXT,
            bill_id INTEGER,    
            bill_date TEXT DEFAULT (CURRENT_DATE),
            sub_total REAL,
            discount_amt REAL DEFAULT 0,
            tax_amt REAL,
            net_amount REAL,
            payment_mode TEXT,
            received_by INTEGER,
            created_at TEXT DEFAULT (CURRENT_TIMESTAMP),
            FOREIGN KEY(order_id) REFERENCES fb_orders(id)
        )
    """)
       
# --------------------------------------------------
# Migration: Ensure fb_collections required columns
# --------------------------------------------------
    
    try:
        cur.execute("SELECT order_id FROM fb_collections LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute(
            "ALTER TABLE fb_collections ADD COLUMN order_id INTEGER"
        )
        conn.commit()

    try:
        cur.execute("SELECT bill_id FROM fb_collections LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute(
            "ALTER TABLE fb_collections ADD COLUMN bill_id INTEGER"
        )
        conn.commit()

    try:
        cur.execute("SELECT journal_id FROM fb_collections LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute(
            "ALTER TABLE fb_collections ADD COLUMN journal_id INTEGER"
        )
        conn.commit()

    collection_migrations = [
        ("coll_date", "TEXT DEFAULT (CURRENT_DATE)", "bill_date"),
        ("coll_type", "TEXT", "payment_mode"),
        ("amount", "REAL", "net_amount"),
        ("created_by", "INTEGER", "received_by"),
    ]
    for col_name, col_def, old_col in collection_migrations:
        try:
            cur.execute(f"SELECT {col_name} FROM fb_collections LIMIT 1")
        except sqlite3.OperationalError:
            cur.execute(f"ALTER TABLE fb_collections ADD COLUMN {col_name} {col_def}")
            try:
                cur.execute(
                    f"UPDATE fb_collections SET {col_name} = {old_col} "
                    f"WHERE {col_name} IS NULL"
                )
            except sqlite3.OperationalError:
                pass
            conn.commit()

    # ─────────────────────────────────────────────────────────
    # Migration: Add ledger tracking columns to journal_entries
    # ─────────────────────────────────────────────────────────
    journal_entry_migrations = [
        ("source_module", "TEXT"),
        ("source_table", "TEXT"),
        ("source_id", "INTEGER"),
        ("voucher_type", "TEXT"),
        ("voucher_no", "TEXT"),
        ("folio_id", "INTEGER"),
        ("room_id", "INTEGER"),
    ]
    for col_name, col_def in journal_entry_migrations:
        try:
            cur.execute(f"SELECT {col_name} FROM journal_entries LIMIT 1")
        except sqlite3.OperationalError:
            cur.execute(f"ALTER TABLE journal_entries ADD COLUMN {col_name} {col_def}")
            conn.commit()

    # ─────────────────────────────────────────────────────────
    # Migration: Add journal link to folio_charges
    # ─────────────────────────────────────────────────────────
    try:
        cur.execute("SELECT journal_id FROM folio_charges LIMIT 1")
    except sqlite3.OperationalError:
        cur.execute("ALTER TABLE folio_charges ADD COLUMN journal_id INTEGER REFERENCES journal_entries(id)")
        conn.commit()

    conn.commit()
    cur.close()
    conn.close()


def get_food_groups():
    conn = get_conn(); cur = conn.cursor()
    cur.execute("SELECT id, group_name, tax_percent, group_code FROM menu_groups ORDER BY group_name")
    res = cur.fetchall(); return res

def get_active_food_items(search=""):
    conn = get_conn(); cur = conn.cursor()
    q = f"%{search}%"
    cur.execute("""
        SELECT fi.id, fi.item_code, fi.item_name, fi.restaurant_rate, fi.tax_percent, COALESCE(fg.group_name, 'None')
        FROM menu_items fi 
        LEFT JOIN menu_groups fg ON fg.id = fi.group_id
        WHERE COALESCE(fi.is_active, 1) = 1 AND (fi.item_name LIKE ? OR fi.item_code LIKE ?)
    """, (q, q))
    res = cur.fetchall(); return res

def save_kot(header_data, items):
    """
    header_data: (order_date, table_no, guest_name, waiter_name,
                  order_type, total_amount, total_tax, grand_total, created_by)
    """
    conn = get_conn(); cur = conn.cursor()
    try:
        cur.execute("""
            INSERT INTO fb_orders (order_date, table_no, guest_name, waiter_name, order_type,
                                   total_amount, total_tax, grand_total, status, taken_by)
            VALUES (?,?,?,?,?,?,?,?,'Pending', ?)
        """, header_data)
        kid = cur.lastrowid
        for i in items:
            cur.execute("""
                INSERT INTO fb_order_items (order_id, item_id, quantity, rate, amount)
                VALUES (?,?,?,?,?)
            """, (kid, i['id'], i['qty'], i['rate'], i['amt']))
        conn.commit()
        return kid
    except Exception as e:
        conn.rollback()
        raise e

def settle_bill(kot_id, bill_data):
    conn = get_conn()
    cur = conn.cursor()

    try:
        # Mark order as billed
        cur.execute(
            "UPDATE fb_orders SET status='Billed' WHERE id=?",
            (kot_id,)
        )

       
        cur.execute("""
            INSERT INTO fb_bills
            (
                order_id,
                sub_total,
                discount_amt,
                tax_amt,
                net_amount
            )
            VALUES (?,?,?,?,?)
        """,
        (
            kot_id,
            bill_data[0],   # sub_total
            bill_data[1],   # discount_amt
            bill_data[2],   # tax_amt
            bill_data[3]    # net_amount
        ))

        bill_id = cur.lastrowid

        # Save collection
        cur.execute("""
            INSERT INTO fb_collections
            (
                order_id,
                bill_id,
                sub_total,
                discount_amt,
                tax_amt,
                net_amount,
                payment_mode,
                received_by
            )
            VALUES (?,?,?,?,?,?,?,?)
        """,
        (
            kot_id,
            bill_id,
            bill_data[0],
            bill_data[1],
            bill_data[2],
            bill_data[3],
            bill_data[4],   # payment_mode
            bill_data[5]    # received_by
        ))

        conn.commit()

    except Exception as e:
        conn.rollback()
        raise e

    finally:
        cur.close()
        conn.close()
       
