# HMS — Quick Start Guide

## Installation (One-Time Setup)

### Step 1: Install Python 3.10+
```bash
# Check Python version
python --version
# Should output: Python 3.10.x or higher
```

### Step 2: Install Dependencies
```bash
cd "d:\Ajeet Data Design Folder\HMS"
pip install -r requirements.txt
```

## Running the Application

```bash
python main.py
```

**First login:**
- Username: `admin`
- Password: `admin123`

## Key Workflows

### 📋 Create a Reservation
1. **Front Office** → **New Reservation**
2. Enter guest details (Name, Mobile, Email optional)
3. Select check-in/check-out dates
4. System shows available rooms + auto rates
5. Click **Save Reservation**
6. Guest is reserved; folio created

### ✅ Check In Guest
1. **Front Office** → **Check-In**
2. Find reservation (search by name/date or see today's list)
3. Click **Check-In** button
4. Room status changes to "Occupied"
5. Folio opens for adding charges

### 🍽️ Add Room Charges
1. **Front Office** → **Check-In** (find guest)
2. In Folio tab, click **Add Charge**
3. Select charge type (F&B, Laundry, Services)
4. Enter amount
5. Charge added to guest folio

### 🍽️ Place Food Order (KOT)
1. **Accounts** → **KOT / Food Bill**
2. **New KOT** tab
3. Pick items from menu on left
4. Select room/table on right
5. Click **Place Order**
6. KOT slip prints to kitchen

### 📊 Check-Out Guest
1. **Front Office** → **Check-Out**
2. Find guest in checked-in list
3. Click **Check-Out**
4. System generates:
   - Auto journal entry (Room Rent Income credit, Cash debit)
   - Final bill (room + charges + tax)
5. Print or export bill
6. Guest checked out; folio closed

### 💰 Print Check-Out Bill
1. **Billing** → **Check-Out Bill**
2. Find reservation by guest name or booking#
3. Select bill type:
   - **Only Room**: Room charges only
   - **Only Food**: Food/services only
   - **Both**: Combined room + food
4. Click **Print Bill**
5. Prints to default printer or shows print preview

### 📈 Generate Trial Balance
1. **Accounts** → **Trial Balance**
2. Set date range (From/To)
3. Click **Generate**
4. View Dr/Cr totals per account
5. **Export Excel** for records

### 📊 Profit & Loss Report
1. **Accounts** → **Profit & Loss**
2. Set date range
3. Click **Generate**
4. Shows Income vs Expenses
5. Calculates Net Profit/Loss
6. **Print** or **Export Excel**

### 📋 View All Bookings
1. **Front Office** → (tab: Bookings if available)
2. Or **Reports** → **Reservation Report**
3. Filter by status (Reserved, Checked-in, Checked-out)
4. Search by guest name/date

### 🧹 Housekeeping Task
1. **House Keeping** → **HK Tasks**
2. Select room from dropdown
3. Enter task (Cleaning, Turndown, Maintenance, Inspection)
4. Assign to staff member
5. Click **Add Task**
6. Staff completes task → click **Complete**

### 🏪 Setup New Room Type
1. **Setup** → **Room Types**
2. Enter type name (e.g., "Deluxe")
3. Enter base rate (₹2500)
4. Click **Add**

### 🛏️ Add New Room
1. **Setup** → **Rooms**
2. Enter room number (e.g., "205")
3. Select type from dropdown
4. Select status (default: Available)
5. Click **Add Room**

### 👤 Add New User
1. **Setup** → **Users**
2. Enter username, password, name
3. Select role (Admin / Staff)
4. Click **Add User**

## Common Reports

| Report | Where | Purpose |
|--------|-------|---------|
| **Trial Balance** | Accounts → Trial Balance | Verify Dr=Cr; check all account balances |
| **Profit & Loss** | Accounts → Profit & Loss | Show Income vs Expenses for period |
| **Balance Sheet** | Accounts → Balance Sheet | Assets vs Liabilities + Equity as on date |
| **GST/Tax Report** | Front Office → Tax Report | GST breakdown for reservations (optional) |
| **Reservation Report** | Reports → Reservation Report | List all bookings with guest details |
| **Occupancy Report** | Reports → Occupancy Report | Room availability stats by date |
| **Revenue Report** | Reports → Daily Revenue | Room rent + F&B daily totals |

## Keyboard Shortcuts

| Key | Action |
|-----|--------|
| **Enter** | Move to next field (in forms) |
| **Tab** | Move to next widget |
| **Shift+Tab** | Move to previous widget |
| **Escape** | Exit with confirmation |
| **Ctrl+P** | Print (in report windows) |

## Troubleshooting

### "Cannot operate on closed database"
- **Fix**: Close all windows and restart the app. This was fixed in Phase 3.

### Excel export not working
- **Fix**: Install openpyxl: `pip install openpyxl==3.1.0`

### Login fails
- **Fix**: Check username/password. Default is `admin` / `admin123`.
- Admin must be in `users` table.

### Rooms not showing in reservation form
- **Fix**: Add rooms under **Setup** → **Rooms**

### Journal entries not posting
- **Fix**: Ensure journal entry is **balanced** (Dr = Cr)
- Check Chart of Accounts under **Accounts** → **Journal Entries** → COA tab

## Tips & Best Practices

✅ **Daily Backup**
- Copy `data/hms.db` to external drive once per day

✅ **End-of-Day Close**
- **Accounts** → **KOT** → **Day Close** tab
- Closes F&B sales for the day

✅ **Monthly Accounting**
- Generate Trial Balance for month-end
- Generate P&L for profit tracking
- Generate Balance Sheet for balance verification

✅ **Guest History**
- Check **Guest History** to see repeat guests
- Useful for loyalty / VIP recognition

✅ **Room Status Tracking**
- Keep room status up-to-date:
  - **Available**: Ready for check-in
  - **Occupied**: Guest checked in
  - **Dirty**: Post-checkout cleaning needed
  - **Maintenance**: Repair in progress

✅ **Multi-User**
- Each user gets own login (admin / staff)
- Track who created reservations/entries (created_by field)

## Support

For issues:
1. Check error messages in application
2. Refer to main [README.md](readme.MD) for detailed documentation
3. Check database integrity: `python -m unittest tests.test_database -v`

## Next Steps

- **Customize**: Edit `config/settings.py` for hotel name, paths
- **Add Users**: Set up staff accounts under **Setup** → **Users**
- **Import Data**: Consider migrating from old system (if available)
- **Backup**: Regular backups of `data/hms.db`
- **Extend**: Add features or customize views as needed

---

**Version**: 1.0.0  
**Last Updated**: 2026-06-10  
**Status**: Production Ready ✅
