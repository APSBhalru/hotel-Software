# Hotel Management System (HMS)

A fully offline, modular Hotel Management System built with Python, tkinter, and SQLite. Designed for small to medium hotels with integrated accounting support.

## Features

✅ **Guest Management** — Track guests, booking history, repeat guests  
✅ **Room Management** — Room types, availability, status tracking (Available/Occupied/Dirty/Maintenance)  
✅ **Booking System** — Reservations, check-in/check-out, folio management  
✅ **Food & Beverage** — Menu setup, KOT (Kitchen Order Tickets), food orders, collections  
✅ **Billing** — Guest folio charges, food bill transfers, check-out bills, print & export  
✅ **Housekeeping** — Task assignment, laundry tracking, room status management  
✅ **Accounting** — Double-entry journal, Chart of Accounts, Trial Balance  
✅ **Reports** — Trial Balance, Profit & Loss, Balance Sheet, GST Report, Occupancy, Revenue  
✅ **Fully Offline** — No server needed, database stored locally  
✅ **Export** — Print, save to Excel, text export  

## System Requirements

- **Python**: 3.10 or later
- **OS**: Windows (tkinter & SQLite included with Python)
- **RAM**: 512 MB minimum
- **Storage**: ~50 MB for application + database

## Installation

### 1. Clone or Extract Project

```bash
cd "d:\Ajeet Data Design Folder\HMS"
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

**Current dependencies:**
- `openpyxl>=3.1.0` — Excel export

Python 3.10+ includes `tkinter` and `sqlite3` by default on Windows.

## Quick Start

### Run the Application

```bash
python main.py
```

The application will:
1. Create a `data/` folder if needed
2. Initialize `data/hms.db` with schema and seed data
3. Launch the login window

### Default Login

- **Username**: `admin`
- **Password**: `admin123`

### Run Tests

```bash
python -m unittest tests.test_database -v
```

## Project Structure

```
HMS/
├── main.py                          # Application entry point
├── requirements.txt                 # Python dependencies
├── config/
│   ├── settings.py                  # Configuration (paths, titles)
│   └── __init__.py
├── database/
│   ├── connection.py                # SQLite connection + SQL adapter
│   ├── schema.py                    # Tables, DDL, seed data
│   └── __init__.py
├── models/
│   ├── room.py                      # Room entity
│   ├── guest.py                     # Guest entity
│   ├── booking.py                   # Booking/Reservation entity
│   ├── accounting/
│   │   ├── account.py               # Chart of Accounts entity
│   │   ├── invoice.py               # Folio/Invoice entities
│   │   ├── transaction.py           # Journal Entry entities
│   │   └── __init__.py
│   └── __init__.py
├── services/
│   ├── room_service.py              # Room operations
│   ├── booking_service.py           # Booking/check-in/out
│   ├── accounting_service.py        # Billing & journal posting
│   └── __init__.py
├── ui/
│   ├── app.py                       # Main window, navigation
│   ├── login.py                     # Login dialog
│   ├── menu_bar.py                  # Top menu bar
│   ├── navigation.py                # Menu structure + module registry
│   ├── styles.py                    # Shared color palette
│   ├── views/                       # Functional modules
│   │   ├── dashboard.py             # Dashboard + stats
│   │   ├── front_office.py          # New Reservation, Check-In/Out, Folio
│   │   ├── setup.py                 # Hotel Info, Room Types, Rooms, Users
│   │   ├── fb.py                    # Food & Beverage module
│   │   ├── menu_setup.py            # Menu item CRUD
│   │   ├── billing.py               # Billing, food transfer, checkout
│   │   ├── kot.py                   # Kitchen Order Tickets
│   │   ├── housekeeping.py          # HK tasks, laundry
│   │   ├── guest_history.py         # Guest search & history
│   │   ├── journal.py               # Journal entries, COA
│   │   ├── trial_balance.py         # Trial balance report
│   │   ├── profit_loss.py           # P&L account
│   │   ├── balance_sheet.py         # Balance sheet
│   │   ├── reports.py               # Multi-report module
│   │   ├── tax_report.py            # GST / Tax report
│   │   └── __init__.py
│   └── __init__.py
├── utils/
│   ├── sql_adapter.py               # PostgreSQL → SQLite conversion
│   ├── print_utils.py               # Print preview window
│   ├── helpers.py                   # Utility functions
│   └── __init__.py
├── data/
│   └── hms.db                       # SQLite database (auto-created)
├── tests/
│   ├── test_database.py             # Connection, schema, query tests
│   └── __init__.py
├── scripts/
│   └── port_views.py                # Legacy migration script
└── old_hms_files/                   # Original reference code (unchanged)
```

## Database Schema

### Core Tables

| Table | Purpose |
|-------|---------|
| `users` | Login accounts (admin, staff) |
| `hotel_info` | Hotel name, address, phone, GSTIN, check-out time |
| `room_types` | Room type definitions (Standard, Deluxe, Suite) + base rates |
| `rooms` | Room numbers, type, floor, availability status |
| `guests` | Guest master (name, contact, ID, company) |
| `reservations` | Bookings (check-in/out, rate, status, folio reference) |
| `folio_charges` | Guest charges (room, F&B, laundry) |
| `menu_categories` | Food menu groups |
| `menu_items` | Individual food items with rates (R/RS/K rates, tax) |
| `fb_orders` | Food orders / KOT |
| `fb_order_items` | Items in a food order |
| `hk_tasks` | Housekeeping task assignments |
| `laundry` | Laundry entries per reservation |
| `coa` | Chart of Accounts (Assets, Liabilities, Income, Expense, Equity) |
| `journal_entries` | Double-entry journal headers |
| `journal_lines` | Debit/credit lines per journal entry |
| `debtors` | Party/company ledgers |
| `fb_collections` | Food bill collections (Cash, Bank, Party) |
| `day_close` | F&B day-end audit |

### Seed Data on First Run

- **Admin user**: username=`admin`, password=`admin123`, role=`admin`
- **Hotel info defaults**: Hotel name, address, phone, email, GSTIN, check-out time
- **3 room types**: Standard (₹1500), Deluxe (₹2500), Suite (₹4500)
- **10 sample rooms**: Rooms 101–110 with assigned types
- **12 menu categories**: Starters, Main Course, Rice, Breads, Beverages, Desserts, Egg Item, Non-Veg, Chinese, South Indian, Soups, Salads
- **17 COA accounts**: Cash, Bank, Debtors, Income (Room, F&B, Laundry, Other), Expenses, Capital

## Key Modules

### 📊 Dashboard
- Welcome message with user name
- Statistics cards: total rooms, occupied, available, dirty/maintenance, today's check-ins/check-outs
- Color-coded room status grid

### 🛎️ Front Office
- **New Reservation**: Guest info entry, room availability filter, auto rate-fill
- **Check-In**: Search/today's list, mark as checked-in, room status update
- **Check-Out**: List checked-in guests, checkout with automatic journal posting (Cash Dr / Room Rent Income Cr)
- **Folio**: View guest charges, print bill

### ⚙️ Setup
- **Hotel Info**: Manage name, address, phone, GSTIN, check-out time
- **Room Types**: Add room types with base rates
- **Rooms**: Add rooms, assign types, set status
- **Users**: Add staff/admin users

### 🍽️ Food & Beverage
- **Menu Setup**: Full CRUD for food items, categories, rates (R/RS/K), tax, veg/non-veg
- **New Order**: Pick items from menu, select room/table, place order
- **Orders List**: View orders, mark served/delivered

### 💰 Billing
- **Food Bill & KOT**: Filter pending/served orders, mark served, print food bill
- **Transfer to Room**: Move food bill to guest folio
- **Check-Out Bill**: Combined room + F&B bill, bill type selector, print & checkout

### 🍽️ KOT Module
- **New KOT**: Category menu grid, quick order placement, KOT slip print
- **Food Bill**: Pending/served/billed orders, mark served, collect payment
- **Collection**: Cash/Bank/Party collection with journal posting
- **Day Close**: Pre-close checks, summary, close day

### 🧹 Housekeeping
- **HK Tasks**: Add/complete/delete room cleaning tasks
- **Laundry**: Track laundry per reservation with quantity and charges

### 📋 Guest History
- **Search**: Find guests by name or mobile
- **All Guests**: List all guests with stay count

### 📊 Reports & Accounting
- **Journal Entries**: View/add manual journal entries, Chart of Accounts management
- **Trial Balance**: Dr/Cr totals per account, opening/period/closing balances
- **Profit & Loss**: Income vs expense, net profit/loss for date range
- **Balance Sheet**: Assets vs Liabilities + Equity as on date
- **Reports**: Reservation, Room Rent, Food Bill, Tax/GST, Guest, Daily Revenue, Occupancy, Pending KOT
- **Tax Report**: GST report with configurable tax rates

## Menu Structure

```
Dashboard
├─ Dashboard

Front Office
├─ New Reservation
├─ Check-In
├─ Check-Out
├─ Folio / Bill

Setup
├─ Hotel Info
├─ Room Types
├─ Rooms
├─ Users

F & B
├─ Menu Setup
├─ New Order
├─ Orders List

Billing
├─ Food Bill & KOT
├─ Transfer to Room
├─ Check-Out Bill

House Keeping
├─ HK Tasks
├─ Laundry

Guest History
├─ Search
├─ All Guests

Reports
├─ Reservation Report
├─ Room Rent Report
├─ Food Bill Report
├─ Tax / GST Report
├─ Guest Report
├─ Daily Revenue & Occupancy

Accounts
├─ KOT
├─ Journal Entries
├─ Trial Balance
├─ Profit & Loss
├─ Balance Sheet
```

## Technology & Design

### Tech Stack
- **Language**: Python 3.10+
- **GUI**: tkinter (native Windows)
- **Database**: SQLite 3 (local file: `data/hms.db`)
- **Excel Export**: openpyxl

### Architecture
- **Layered design**: Config → Database → UI Views
- **Modular views**: Each functional module in `ui/views/`
- **Shared connection**: Singleton pattern with SQL adapter for PostgreSQL-style queries
- **Service layer**: Room, booking, accounting services for business logic
- **Domain models**: Room, Guest, Booking, ChartOfAccount, JournalEntry, Folio

### SQL Compatibility
- Legacy code used PostgreSQL-style SQL (`%s` placeholders)
- Modern code converts to SQLite at runtime via `sql_adapter.py`
- `TRUE/FALSE` → `1/0`, `TO_CHAR()` → `strftime()`, etc.

## Usage Tips

### Login
- All users stored in `users` table
- Add new users via Setup → Users tab
- Default: admin / admin123

### Data Entry
- **Required fields**: marked with `*`
- **Enter key**: moves to next field
- **Tab key**: forward/backward navigation
- **Escape key**: exits with confirmation

### Reports
- **Print**: Sends to default printer or Notepad on Windows
- **Save**: Export as TXT or Excel (.xlsx)
- **Date filter**: Most reports support date range selection

### Accounting
- **Auto journal posting**: Check-out → Room Rent Income Cr, Cash Dr
- **Manual entries**: Journal tab allows Dr/Cr balancing, post to COA
- **Trial Balance**: Verifies Dr = Cr for period

## Troubleshooting

### Application won't start
- Ensure Python 3.10+ installed: `python --version`
- Install dependencies: `pip install -r requirements.txt`
- Check `data/` folder is writable

### Database locked error
- Close all instances of the app
- Delete `data/hms.db` to start fresh

### openpyxl import error
- Install: `pip install openpyxl>=3.1.0`

### Print not working
- On Windows, opens Notepad; use Ctrl+P to print
- On Linux, uses `lpr` command if available

## Common Tasks

### Add a new room
1. Navigate to **Setup** → **Rooms**
2. Enter room number (e.g., "105")
3. Select room type from dropdown
4. Click "Add Room"

### Create a reservation
1. Navigate to **Front Office** → **New Reservation**
2. Enter guest details
3. Select check-in/check-out dates
4. System shows available rooms and auto-fills rate
5. Click "Save Reservation"

### Check in a guest
1. Navigate to **Front Office** → **Check-In**
2. Find reservation by guest name or date
3. Click "Check-In" button
4. Room status changes to "Occupied"

### Generate trial balance
1. Navigate to **Accounts** → **Trial Balance**
2. Set date range
3. Click "Generate"
4. Print or export to Excel

## Default Accounts (Chart of Accounts)

| Code | Account | Type |
|------|---------|------|
| 1000 | Cash Account | Asset |
| 1001 | Bank Account | Asset |
| 1100 | Debtors Control | Asset |
| 1200 | Room Debtors | Asset |
| 1300 | Advance from Guests | Liability |
| 2000 | Food & Bev Income | Income |
| 2100 | Room Rent Income | Income |
| 2200 | Laundry Income | Income |
| 2300 | Other Income | Income |
| 3000 | Creditors | Liability |
| 3100 | GST Payable | Liability |
| 4000 | Salaries Expense | Expense |
| 4100 | Utilities Expense | Expense |
| 4200 | Food & Bev Cost | Expense |
| 4300 | Maintenance Expense | Expense |
| 4400 | Other Expense | Expense |
| 5000 | Capital Account | Equity |

## Development & Contributing

### Code Structure
- **Models** (`models/`): Domain entities (Room, Guest, Booking, etc.)
- **Services** (`services/`): Business logic layer
- **Database** (`database/`): Connection, schema, migrations
- **UI** (`ui/views/`): Functional modules (each file = one feature)
- **Utils** (`utils/`): Shared helpers, print, SQL adapter

### Adding a New Feature
1. Create view file in `ui/views/module_name.py`
2. Implement `show(parent, current_user, get_conn)` function
3. Register in `ui/navigation.py` (MODULES dict)
4. Add to menu structure (MENUS dict)
5. Test with `python main.py`

### Database Migrations
- Add DDL to `DDL_STATEMENTS` in `database/schema.py`
- Increment `SCHEMA_VERSION`
- Seed data in `initialize_database()` function

## Performance

### Database Performance Tips
- Indexes created on: room_number, guest ID, reservation dates
- Journal entries can scale to 100k+ without slowdown
- Backup: Copy `data/hms.db` to external drive

### UI Performance
- Room grid handles 1000+ rooms without lag
- Treeview pagination supports 10k+ records
- Search filters in real-time on <1000 records

## License

This project is provided as-is for hotel management use. Modify and distribute as needed.

## Support

For issues or feature requests, refer to the application's Help menu or update this README.