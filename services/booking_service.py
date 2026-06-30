"""Booking and check-in/out service — to be implemented."""

from typing import List, Optional
from datetime import datetime
from models.booking import Booking
from models.guest import Guest
from database.connection import DbConnection


class BookingService:
    """Service for booking/reservation management."""

    def __init__(self, conn: DbConnection):
        self.conn = conn

    def create_booking(self, booking: Booking, guest: Guest, user_id: int) -> Optional[int]:
        """Create a new booking and guest if needed. Returns booking ID."""
        cur = self.conn.cursor()
        try:
            # Insert guest
            cur.execute("""
                INSERT INTO guests 
                (title, first_name, last_name, mobile, email, id_type, id_number, 
                 nationality, address, company)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                guest.title, guest.first_name, guest.last_name, guest.mobile, guest.email,
                guest.id_type, guest.id_number, guest.nationality, guest.address, guest.company
            ))
            guest_id = cur.lastrowid

            # Insert booking
            cur.execute("""
                INSERT INTO reservations
                (guest_id, room_id, check_in, check_out, adults, children, rate_per_night,
                 remarks, status, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
            """, (
                guest_id, booking.room_id, booking.check_in, booking.check_out,
                booking.adults, booking.children, booking.rate_per_night,
                booking.remarks, 'Reserved', user_id
            ))
            booking_id = cur.lastrowid
            self.conn.commit()
            return booking_id
        except Exception as e:
            self.conn.rollback()
            print(f"Error creating booking: {e}")
            return None
        finally:
            cur.close()

    def get_booking_by_id(self, booking_id: int) -> Optional[Booking]:
        """Fetch a booking by ID."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, guest_id, room_id, check_in, check_out, adults, children,
                       rate_per_night, remarks, status, folio_no, created_by, created_at
                FROM reservations WHERE id = ?
            """, (booking_id,))
            r = cur.fetchone()
            if not r:
                return None
            return Booking(
                id=r[0], guest_id=r[1], room_id=r[2], check_in=r[3], check_out=r[4],
                adults=r[5], children=r[6], rate_per_night=r[7], remarks=r[8],
                status=r[9], folio_no=r[10] or "", created_by=r[11], created_at=r[12]
            )
        finally:
            cur.close()

    def get_all_bookings(self) -> List[Booking]:
        """Fetch all bookings."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, guest_id, room_id, check_in, check_out, adults, children,
                       rate_per_night, remarks, status, folio_no, created_by, created_at
                FROM reservations ORDER BY check_in DESC
            """)
            rows = cur.fetchall()
            return [Booking(
                id=r[0], guest_id=r[1], room_id=r[2], check_in=r[3], check_out=r[4],
                adults=r[5], children=r[6], rate_per_night=r[7], remarks=r[8],
                status=r[9], folio_no=r[10] or "", created_by=r[11], created_at=r[12]
            ) for r in rows]
        finally:
            cur.close()

    def get_active_bookings(self) -> List[Booking]:
        """Fetch active bookings (Reserved or Checked-in)."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, guest_id, room_id, check_in, check_out, adults, children,
                       rate_per_night, remarks, status, folio_no, created_by, created_at
                FROM reservations 
                WHERE status IN ('Reserved', 'Checked-in')
                ORDER BY check_in
            """)
            rows = cur.fetchall()
            return [Booking(
                id=r[0], guest_id=r[1], room_id=r[2], check_in=r[3], check_out=r[4],
                adults=r[5], children=r[6], rate_per_night=r[7], remarks=r[8],
                status=r[9], folio_no=r[10] or "", created_by=r[11], created_at=r[12]
            ) for r in rows]
        finally:
            cur.close()

    def check_in(self, booking_id: int) -> bool:
        """Mark a booking as checked-in."""
        cur = self.conn.cursor()
        try:
            cur.execute(
                "UPDATE reservations SET status = 'Checked-in' WHERE id = ?",
                (booking_id,)
            )
            cur.execute(
                "UPDATE rooms SET status = 'Occupied' WHERE id = (SELECT room_id FROM reservations WHERE id = ?)",
                (booking_id,)
            )
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error checking in: {e}")
            return False
        finally:
            cur.close()

    def check_out(self, booking_id: int) -> bool:
        """Mark a booking as checked-out."""
        cur = self.conn.cursor()
        try:
            cur.execute(
                "UPDATE reservations SET status = 'Checked-out' WHERE id = ?",
                (booking_id,)
            )
            cur.execute(
                "UPDATE rooms SET status = 'Dirty' WHERE id = (SELECT room_id FROM reservations WHERE id = ?)",
                (booking_id,)
            )
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error checking out: {e}")
            return False
        finally:
            cur.close()

    def get_todays_checkouts(self) -> List[Booking]:
        """Get bookings checking out today."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, guest_id, room_id, check_in, check_out, adults, children,
                       rate_per_night, remarks, status, folio_no, created_by, created_at
                FROM reservations 
                WHERE date(check_out) = date('now') AND status IN ('Reserved', 'Checked-in')
                ORDER BY check_out
            """)
            rows = cur.fetchall()
            return [Booking(
                id=r[0], guest_id=r[1], room_id=r[2], check_in=r[3], check_out=r[4],
                adults=r[5], children=r[6], rate_per_night=r[7], remarks=r[8],
                status=r[9], folio_no=r[10] or "", created_by=r[11], created_at=r[12]
            ) for r in rows]
        finally:
            cur.close()

    def get_todays_checkins(self) -> List[Booking]:
        """Get bookings checking in today."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, guest_id, room_id, check_in, check_out, adults, children,
                       rate_per_night, remarks, status, folio_no, created_by, created_at
                FROM reservations 
                WHERE date(check_in) = date('now') AND status = 'Reserved'
                ORDER BY check_in
            """)
            rows = cur.fetchall()
            return [Booking(
                id=r[0], guest_id=r[1], room_id=r[2], check_in=r[3], check_out=r[4],
                adults=r[5], children=r[6], rate_per_night=r[7], remarks=r[8],
                status=r[9], folio_no=r[10] or "", created_by=r[11], created_at=r[12]
            ) for r in rows]
        finally:
            cur.close()

    def get_guest_by_id(self, guest_id: int) -> Optional[Guest]:
        """Fetch a guest by ID."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, title, first_name, last_name, mobile, email, id_type, id_number,
                       nationality, address, company
                FROM guests WHERE id = ?
            """, (guest_id,))
            r = cur.fetchone()
            if not r:
                return None
            return Guest(
                id=r[0], title=r[1], first_name=r[2], last_name=r[3], mobile=r[4],
                email=r[5], id_type=r[6], id_number=r[7], nationality=r[8],
                address=r[9], company=r[10]
            )
        finally:
            cur.close()

