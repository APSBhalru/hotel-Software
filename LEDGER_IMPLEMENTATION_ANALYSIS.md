# Ledger Inquiry System - Complete Workflow Analysis

## Executive Summary
This document provides a complete analysis of the HMS20 accounting workflow and the required implementation for a professional Ledger Inquiry system with automatic drill-down navigation to source documents.

---

## 1. EXISTING ACCOUNTING WORKFLOW ANALYSIS

### 1.1 Current Transaction Flow

#### **F&B Food Bill Collection Workflow**
```
Step 1: KOT Entry
├─ CREATE: fb_orders (id, order_date, table_no, grand_total, status='Pending')
├─ CREATE: fb_order_items (order_id, item_id, qty, rate, amount)
└─ Status: Pending

Step 2: Bill Generation
├─ CREATE: fb_bills (id, order_id, bill_date, table_no, grand_total, status='Open')
├─ CREATE: fb_bill_items (bill_id, item_name, qty, rate, amount)
├─ UPDATE: fb_orders (status='Billed')
└─ Status: Open

Step 3: Collection & Journal Posting
├─ CREATE: journal_entries (id, entry_date, ref_type='FB_BILL', ref_id=bill_id, narration)
├─ CREATE: journal_lines (entry_id, account_id, debit/credit)
│  ├─ Dr: Cash/Bank/Party Ledger  Amount
│  └─ Cr: F&B Income Account      Amount
├─ CREATE: fb_collections (bill_id, order_id, coll_type, amount, journal_id)
├─ UPDATE: fb_bills (status='Paid')
└─ Status: Paid
```

#### **Room Transfer Special Case** (No Journal)
```
When payment mode = "Room Transfer":
├─ CREATE: folio_charges (reservation_id, amount, description)
├─ CREATE: fb_collections (bill_id, order_id, coll_type, amount, journal_id=NULL)
├─ UPDATE: fb_bills (status='Paid')
└─ ❌ NO JOURNAL ENTRY (Dead-end for drill-down)
```

### 1.2 Database Schema - Key Tables

#### **journal_entries**
```sql
CREATE TABLE journal_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_date TEXT NOT NULL,
    ref_type TEXT,              -- e.g., 'FB_BILL'
    ref_id INTEGER,             -- e.g., bill_id
    narration TEXT,
    created_by INTEGER,
    created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
)
-- ❌ MISSING: source_module, source_table, source_id, voucher_type, voucher_no
```

#### **journal_lines** (Ledger Transactions)
```sql
CREATE TABLE journal_lines (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    entry_id INTEGER NOT NULL REFERENCES journal_entries(id),
    account_id INTEGER NOT NULL REFERENCES coa(id),
    debit REAL DEFAULT 0,
    credit REAL DEFAULT 0,
    narration TEXT
)
```

#### **coa** (Chart of Accounts / Ledgers)
```sql
CREATE TABLE coa (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    type TEXT NOT NULL,         -- Asset, Liability, Equity, Income, Expense
    parent_id INTEGER,
    is_active INTEGER DEFAULT 1
)
```

#### **fb_collections** (Payment Records)
```sql
CREATE TABLE fb_collections (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER,
    bill_id INTEGER REFERENCES fb_bills(id),
    coll_date TEXT DEFAULT (CURRENT_DATE),
    coll_type TEXT NOT NULL,    -- Cash, Bank, Party, Room
    amount REAL NOT NULL,
    created_by INTEGER,
    journal_id INTEGER REFERENCES journal_entries(id),  -- Links to journal
    created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
)
```

#### **fb_bills** (Consolidated Bill)
```sql
CREATE TABLE fb_bills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    bill_no TEXT UNIQUE,
    order_id INTEGER,           -- Links to fb_orders/KOT
    bill_date TEXT DEFAULT (CURRENT_DATE),
    table_no TEXT,
    grand_total REAL DEFAULT 0,
    status TEXT DEFAULT 'Open', -- Open, Paid, Cancelled
    created_by INTEGER,
    created_at TEXT DEFAULT (CURRENT_TIMESTAMP)
)
```

#### **fb_orders** (KOT Header)
```sql
CREATE TABLE fb_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_date TEXT DEFAULT (CURRENT_TIMESTAMP),
    table_no TEXT,
    guest_name TEXT,
    total_amount REAL DEFAULT 0,
    grand_total REAL DEFAULT 0,
    status TEXT DEFAULT 'Pending', -- Pending, Served, Billed, Paid
    taken_by INTEGER
)
```

#### **folio_charges** (Room Charges)
```sql
CREATE TABLE folio_charges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    reservation_id INTEGER NOT NULL REFERENCES reservations(id),
    charge_date TEXT NOT NULL DEFAULT (date('now')),
    description TEXT,
    amount REAL NOT NULL DEFAULT 0,
    charge_type TEXT DEFAULT 'F&B',
    added_by INTEGER
    -- ❌ MISSING: journal_id for drill-down
)
```

---

## 2. ROOT FILES INVOLVED

### 2.1 Current Accounting Files
```
d:\PROGRAM FILE\HMS20\
├─ database/
│  ├─ schema.py          # Table definitions
│  └─ fb_db.py           # F&B-specific migrations
├─ models/accounting/
│  ├─ account.py         # ChartOfAccount entity
│  ├─ invoice.py         # Folio, FolioCharge
│  └─ transaction.py     # JournalEntry, JournalLine
├─ services/
│  └─ accounting_service.py  # BillingService, AccountingService
├─ ui/views/
│  ├─ accounting.py      # Chart of Accounts browser
│  ├─ balance_sheet.py   # Balance sheet with mint green theme (STYLE REFERENCE)
│  ├─ journal.py         # Journal entries viewer
│  ├─ kot.py             # KOT → Bill → Collection (journal posting logic)
│  ├─ billing.py         # Billing/Food Transfer
│  ├─ bill_collection.py # Basic collection UI
│  ├─ profit_loss.py     # P&L report
│  └─ trial_balance.py   # Trial balance report
├─ ui/
│  ├─ navigation.py      # Menu registration
│  ├─ styles.py          # Color scheme (CLR dict)
│  └─ app.py             # Main app
└─ LEDGER_IMPLEMENTATION_ANALYSIS.md (THIS FILE)
```

### 2.2 Key Posting Logic Locations

**Journal Entry Creation** (kot.py, CollectionWindow._collect)
```python
Line ~1716: INSERT INTO journal_entries (entry_date, ref_type, ref_id, narration, ...)
Line ~1724-1729: INSERT INTO journal_lines (entry_id, account_id, debit/credit, ...)
Line ~1735: INSERT INTO fb_collections (..., journal_id)
```

**Collection Posting** (kot.py)
- Drill-down source is `ref_type='FB_BILL'` and `ref_id=bill_id`

---

## 3. REQUIRED MODIFICATIONS

### 3.1 Database Schema Changes (Non-Breaking)

#### **Step 1: Enhance journal_entries with source tracking**
```sql
-- Add these columns with defaults so existing entries don't break
ALTER TABLE journal_entries ADD COLUMN source_module TEXT;
ALTER TABLE journal_entries ADD COLUMN source_table TEXT;
ALTER TABLE journal_entries ADD COLUMN source_id INTEGER;
ALTER TABLE journal_entries ADD COLUMN voucher_type TEXT;
ALTER TABLE journal_entries ADD COLUMN voucher_no TEXT;

-- For room-related entries
ALTER TABLE journal_entries ADD COLUMN folio_id INTEGER;
ALTER TABLE journal_entries ADD COLUMN room_id INTEGER;
```

#### **Step 2: Link room charges to journal**
```sql
ALTER TABLE folio_charges ADD COLUMN journal_id INTEGER REFERENCES journal_entries(id);
```

#### **Step 3: Populate tracking for new entries**

Example data structure after enhancement:
```
journal_entries record:
id=1, entry_date='2025-06-22', ref_type='FB_BILL', ref_id=5
  source_module='FOOD_BILL'      ← New
  source_table='fb_bills'         ← New
  source_id=5                     ← New (bill_id)
  voucher_type='BILL'             ← New
  voucher_no='B-0005'             ← New (generated)

journal_entries record:
id=2, entry_date='2025-06-22', ref_type='FOLIO_CHARGE', ref_id=12
  source_module='ROOM_FOLIO'     ← New
  source_table='folio_charges'   ← New
  source_id=12                   ← New (folio_charge_id)
  folio_id=8                     ← New (reservation_id)
  room_id=3                      ← New
```

### 3.2 New Files to Create

#### **File 1: ui/views/ledger.py** (Main Ledger Inquiry)
- 1000+ lines
- Three-part UI:
  1. **Ledger List**: All G/L accounts with opening/closing balances
  2. **Ledger Detail**: Transactions for selected ledger
  3. **Drill-Down Navigation**: Click transaction → Open source document

#### **File 2: Database migration in schema.py or fb_db.py**
- Add migration logic to safely add new columns
- Populate tracking columns for existing entries

---

## 4. OLD CODE EXAMPLES

### 4.1 Current Journal Posting (kot.py, lines 1716-1735)

```python
# CURRENT: ref_type and ref_id insufficient for drill-down
if mode != "Room":
    cur.execute("""
        INSERT INTO journal_entries
            (entry_date, ref_type, ref_id, narration, created_by, created_at)
        VALUES (date('now'), 'FB_BILL', ?, ?, ?, datetime('now','localtime'))
    """, (self.bill_id, narr, self.user["id"]))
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
```

**Problem**: `ref_type='FB_BILL'` doesn't tell us which module to open. Need `source_module`.

### 4.2 Current Room Transfer (kot.py, lines 1706-1713)

```python
# CURRENT: No journal entry for room transfers
if mode == "Room":
    res_id = self._res_map[sel]
    desc = f"Food Bill {self.table} | {date.today()} | Rs.{amt:,.2f}"
    cur.execute("""
        INSERT INTO folio_charges
            (reservation_id, charge_date, description, amount, charge_type, added_by)
        VALUES (?, DATE('now'), ?, ?, 'F&B', ?)
    """, (res_id, desc, amt, self.user["id"]))

    cur.execute("""
        INSERT INTO fb_collections
            (bill_id, order_id, coll_date, coll_type, amount, created_by)
        VALUES (?, ?, date('now'), ?, ?, ?)
    """, (self.bill_id, order_id, mode, amt, self.user["id"]))
```

**Problem**: No journal entry created, so entry doesn't appear in ledger.

### 4.3 Chart of Accounts View (accounting.py - Current State)

```python
# Current accounting.py shows account balances but:
# ✓ Shows debit/credit totals per account
# ✓ Calculates balance
# ✓ BUT: No drill-down to individual transactions
# BUT: No way to navigate from account → transactions → source documents

for row in cur.fetchall():
    id, code, name, acc_type, debit, credit = row
    balance = debit - credit
    self.tree.insert("", "end", values=(id, code, name, acc_type, 
                                        f"₹{debit:.2f}", 
                                        f"₹{credit:.2f}", 
                                        f"₹{balance:.2f}"))
```

---

## 5. NEW CODE ARCHITECTURE

### 5.1 Ledger.py Structure

```python
"""Ledger Inquiry — Ledger-wise details with drill-down navigation."""

import tkinter as tk
from tkinter import ttk, messagebox

class LedgerFrame:
    """Main Ledger Inquiry Frame"""
    
    def _build(self):
        # Part 1: Ledger List
        self._build_ledger_list_panel()
        
        # Part 2: Ledger Detail (Transactions)
        self._build_ledger_detail_panel()
    
    def _build_ledger_list_panel(self):
        """Display all ledgers with balances"""
        # Columns: Ledger Name | Group | Opening | Debit | Credit | Closing
        # Shows debit/credit totals and calculated balance
    
    def _build_ledger_detail_panel(self):
        """Show transactions for selected ledger"""
        # Columns: Date | Voucher Type | Voucher No | Particulars | Debit | Credit | Balance
        # Bind double-click for drill-down
    
    def _on_ledger_select(self, event):
        """Load transactions when ledger is selected"""
        # Query: SELECT journal_lines with all details
    
    def _on_transaction_double_click(self, event):
        """CRITICAL: Navigate to source document"""
        # Extract journal_id
        # Query journal_entries for source_module, source_id
        # Call navigation function based on source_module
    
    def _open_source_document(self, source_module, source_id):
        """Drill-down router"""
        if source_module == "FOOD_BILL":
            open_food_bill(bill_id=source_id)
        elif source_module == "ROOM_FOLIO":
            open_room_folio(folio_id=source_id)
        elif source_module == "COLLECTION":
            open_collection_voucher(coll_id=source_id)
        elif source_module == "JOURNAL":
            open_journal_entry(entry_id=source_id)
```

### 5.2 Key Queries for Ledger.py

#### **Query 1: Get All Ledgers with Balances**
```sql
SELECT 
    c.id,
    c.code,
    c.name,
    c.type,
    COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) as total_debit,
    COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as total_credit,
    COALESCE(SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END), 0) -
    COALESCE(SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END), 0) as balance
FROM coa c
LEFT JOIN journal_lines jl ON c.id = jl.account_id
WHERE c.is_active = 1
GROUP BY c.id, c.code, c.name, c.type
ORDER BY c.code
```

#### **Query 2: Get Transactions for a Ledger**
```sql
SELECT 
    je.id as entry_id,
    je.entry_date,
    COALESCE(je.voucher_type, je.ref_type) as voucher_type,
    COALESCE(je.voucher_no, 'J-' || je.id) as voucher_no,
    COALESCE(je.narration, 'Entry ' || je.id) as particulars,
    jl.debit,
    jl.credit,
    -- Running balance (complex calculation)
    je.source_module,
    je.source_id,
    je.source_table
FROM journal_entries je
JOIN journal_lines jl ON je.id = jl.entry_id
WHERE jl.account_id = ?
ORDER BY je.entry_date, je.id
```

#### **Query 3: Trace Transaction Back to Source**
```sql
SELECT 
    je.id,
    je.source_module,
    je.source_table,
    je.source_id,
    je.folio_id,
    je.room_id
FROM journal_entries je
WHERE je.id = ?
```

---

## 6. DRILL-DOWN NAVIGATION IMPLEMENTATION

### 6.1 Drill-Down Architecture

```
User clicks ledger transaction
            ↓
Extract journal_id from selected row
            ↓
Query: SELECT source_module, source_id FROM journal_entries WHERE id = ?
            ↓
                ┌─────────────────────────────────────────┐
                │ Route by source_module                   │
                └─────────────────────────────────────────┘
                    ↙              ↓              ↘
        FOOD_BILL          ROOM_FOLIO       COLLECTION
            ↓                  ↓                  ↓
    fb_bills.id         reservations.id    fb_collections.id
            ↓                  ↓                  ↓
    Open Food Bill     Open Room Folio    Open Collection
```

### 6.2 Drill-Down Mapper (New Function in ledger.py)

```python
DRILL_DOWN_ROUTES = {
    'FOOD_BILL': {
        'function': 'open_food_bill_from_ledger',
        'query': 'SELECT * FROM fb_bills WHERE id = ?',
        'target_module': 'ui.views.kot'
    },
    'ROOM_FOLIO': {
        'function': 'open_room_folio_from_ledger',
        'query': 'SELECT * FROM folio_charges WHERE id = ?',
        'target_module': 'ui.views.front_office'
    },
    'COLLECTION': {
        'function': 'open_collection_from_ledger',
        'query': 'SELECT * FROM fb_collections WHERE id = ?',
        'target_module': 'ui.views.kot'
    },
    'JOURNAL': {
        'function': 'open_journal_from_ledger',
        'query': 'SELECT * FROM journal_entries WHERE id = ?',
        'target_module': 'ui.views.journal'
    }
}

def _navigate_to_source(self, source_module, source_id):
    """Route drill-down to appropriate handler"""
    route = DRILL_DOWN_ROUTES.get(source_module)
    if not route:
        messagebox.showwarning("Cannot Navigate", 
            f"Source module '{source_module}' not configured")
        return
    
    handler = getattr(self, route['function'], None)
    if handler:
        handler(source_id)
    else:
        messagebox.showerror("Error", 
            f"Handler for {source_module} not found")
```

### 6.3 Individual Drill-Down Handlers

#### **Handler 1: Open Food Bill**
```python
def open_food_bill_from_ledger(self, bill_id):
    """Navigate to KOT/Food Bill screen and load bill"""
    try:
        from ui.views import kot
        # Reset UI
        kot.show(self.parent, self.user, self.get_conn)
        # TODO: Load specific bill into KOT module
        messagebox.showinfo("Navigation", 
            f"Opening Food Bill #{bill_id}")
    except Exception as e:
        messagebox.showerror("Error", str(e))
```

#### **Handler 2: Open Room Folio**
```python
def open_room_folio_from_ledger(self, folio_id):
    """Navigate to Front Office and load folio"""
    try:
        from ui.views import front_office
        front_office.show(self.parent, self.user, self.get_conn)
        # TODO: Load specific folio
        messagebox.showinfo("Navigation", 
            f"Opening Room Folio #{folio_id}")
    except Exception as e:
        messagebox.showerror("Error", str(e))
```

#### **Handler 3: Open Collection**
```python
def open_collection_from_ledger(self, coll_id):
    """Navigate to collection record"""
    try:
        conn = self.get_conn()
        cur = conn.cursor()
        cur.execute("""
            SELECT bill_id, table_no, amount, coll_type
            FROM fb_collections WHERE id = ?
        """, (coll_id,))
        row = cur.fetchone()
        if row:
            messagebox.showinfo("Collection Details", 
                f"Bill ID: {row[0]}\n"
                f"Table/Room: {row[1]}\n"
                f"Amount: ₹{row[2]:.2f}\n"
                f"Mode: {row[3]}")
    except Exception as e:
        messagebox.showerror("Error", str(e))
```

---

## 7. UI STYLING & THEME

### 7.1 Reference: balance_sheet.py Style

The new Ledger UI will use the same styling as balance_sheet.py:

```python
# From balance_sheet.py
hdr = tk.Frame(self.parent, bg=CLR["hdr"], height=44)
tf = tk.Frame(self.parent, bg=CLR["white"], 
              highlightbackground=CLR["border"], 
              highlightthickness=1)

# Treeview styling
cols = ("id", "code", "name", "type", "debit", "credit", "balance")
self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=20)
for c, h, w in zip(cols, ("ID", "Code", "Account Name", "Type", "Debit", "Credit", "Balance"),
                  (50, 70, 220, 90, 100, 100, 100)):
    self.tree.heading(c, text=h)
    self.tree.column(c, width=w, anchor="center" if c != "name" else "w")
```

### 7.2 Color Scheme

From `ui/styles.py`:
- `CLR["header_bg"]` - Header background (mint green)
- `CLR["white"]` - Panel background
- `CLR["accent"]` - Highlight color
- `CLR["success"]` - Green for positive
- `CLR["danger"]` - Red for negative
- `CLR["border"]` - Border color

---

## 8. MIGRATION STRATEGY

### 8.1 Phase 1: Database Migration (Non-Breaking)
1. Add new columns to `journal_entries` with NULL defaults
2. Add new column to `folio_charges`
3. Existing entries remain functional (backward compatible)

### 8.2 Phase 2: Update Posting Logic (kot.py)
1. Modify `CollectionWindow._collect()` to populate new columns
2. Ensure all new journal entries have `source_module`, `source_table`, `source_id`
3. Generate `voucher_no` for bills

### 8.3 Phase 3: Create ledger.py
1. Build main Ledger frame with three parts
2. Implement ledger list view
3. Implement ledger detail view with transactions
4. Add drill-down navigation

### 8.4 Phase 4: Register in Navigation
1. Add entry to `MODULES` dict in navigation.py
2. Add menu item under "  Accounts" → "Ledger"
3. Add breadcrumb

---

## 9. DELIVERABLES CHECKLIST

### Before Implementation
- [x] Existing workflow analysis (Section 1)
- [x] Root files identification (Section 2)
- [x] Required modifications (Section 3)
- [x] Old code examples (Section 4)
- [x] New code architecture (Section 5)
- [x] Drill-down explanation (Section 6)
- [x] UI styling reference (Section 7)

### After Implementation
- [ ] ledger.py created (1000+ lines)
- [ ] Database migration added
- [ ] Navigation.py updated
- [ ] Drill-down handlers implemented
- [ ] Testing: KOT → Bill → Collection → Ledger → Drill-down to Bill

---

## 10. IMPLEMENTATION NOTES

### 10.1 Key Considerations
1. **Backward Compatibility**: All new columns are NULLABLE with defaults
2. **Performance**: Add indexes on `source_module`, `source_id` for fast drill-down
3. **User Experience**: Double-click on transaction automatically opens source
4. **Error Handling**: Graceful fallback if source record deleted

### 10.2 Testing Scenarios
1. **F&B Bill**: KOT → Bill → Collect (Cash) → Ledger → Click transaction → Open Bill
2. **Room Transfer**: KOT → Bill → Collect (Room) → Ledger → (Should show folio_charge)
3. **Multi-account**: One bill posts to multiple accounts, navigate from each
4. **Deleted Source**: Source record deleted but journal entry remains, handle gracefully

### 10.3 Future Enhancements
1. Reverse drill-down: From KOT → show all accounting entries
2. Audit trail: Show who posted entry and when
3. Entry reversal: Reverse/adjust journal entries from ledger
4. Multi-period: Ledger balance as of date filter
5. Export: Export ledger to Excel with drill-down indicators

---

## END OF ANALYSIS DOCUMENT

**Total Implementation Scope**: 1200+ lines of code across 3 files
**Estimated Complexity**: Medium-High (requires careful drill-down routing)
**Risk Level**: Low (all changes backward compatible)
**User Impact**: High (enables complete transaction traceability)

