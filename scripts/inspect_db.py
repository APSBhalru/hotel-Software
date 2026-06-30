import os
import sys
from config.settings import Settings
from database.connection import DatabaseConnection

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), os.pardir))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

Settings.ensure_data_dir()
db = DatabaseConnection()
conn = db.connect()
cur = conn.cursor()
print('menu_items columns:')
for row in cur.execute('PRAGMA table_info(menu_items)').fetchall():
    print(row)
print('menu_items count:', cur.execute('SELECT COUNT(*) FROM menu_items').fetchone()[0])
print('fb_orders distinct statuses:')
for row in cur.execute('SELECT DISTINCT(status) FROM fb_orders').fetchall():
    print(row)
print('fb_orders pending count:', cur.execute("SELECT COUNT(*) FROM fb_orders WHERE status='Pending'").fetchone()[0])
print('fb_orders total count:', cur.execute('SELECT COUNT(*) FROM fb_orders').fetchone()[0])
print('fb_bills open count:', cur.execute("SELECT COUNT(*) FROM fb_bills WHERE status='Open'").fetchone()[0])
conn.close()