"""Database and module smoke tests."""

import unittest

from database import get_conn, initialize_database


class TestDatabase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        initialize_database()

    def test_connection(self):
        conn = get_conn()
        self.assertIsNotNone(conn)
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM users")
        self.assertGreaterEqual(cur.fetchone()[0], 1)

    def test_core_tables_exist(self):
        conn = get_conn()
        cur = conn.cursor()
        tables = [
            "rooms", "room_types", "guests", "reservations",
            "menu_items", "fb_orders", "coa", "journal_entries",
        ]
        for t in tables:
            cur.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                (t,),
            )
            self.assertIsNotNone(cur.fetchone(), f"Missing table {t}")

    def test_reservation_flow(self):
        conn = get_conn()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO guests (first_name, last_name, mobile) VALUES (?,?,?)",
            ("Unit", "Test", "8888800000"),
        )
        guest_id = cur.lastrowid
        cur.execute("SELECT id FROM rooms WHERE status='Available' LIMIT 1")
        room_id = cur.fetchone()[0]
        cur.execute(
            """INSERT INTO reservations
               (guest_id, room_id, check_in, check_out, rate_per_night, status, created_by)
               VALUES (?, ?, date('now'), date('now','+1 day'), 1500, 'Reserved', 1)""",
            (guest_id, room_id),
        )
        res_id = cur.lastrowid
        cur.execute("UPDATE rooms SET status='Reserved' WHERE id=?", (room_id,))
        conn.commit()
        cur.execute("SELECT status FROM reservations WHERE id=?", (res_id,))
        self.assertEqual(cur.fetchone()[0], "Reserved")
        conn.rollback()


class TestModuleImports(unittest.TestCase):
    def test_view_modules_import(self):
        modules = [
            "ui.views.dashboard",
            "ui.views.front_office",
            "ui.views.setup",
            "ui.views.billing",
            "ui.views.journal",
        ]
        for mod in modules:
            __import__(mod)


if __name__ == "__main__":
    unittest.main()
