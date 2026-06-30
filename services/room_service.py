"""Room management service — to be implemented."""

from typing import List, Optional
from models.room import Room, RoomType
from database.connection import DbConnection


class RoomService:
    """Service for room management operations."""

    def __init__(self, conn: DbConnection):
        self.conn = conn

    def get_all_rooms(self) -> List[Room]:
        """Fetch all rooms with their types."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT r.id, r.room_number, r.type_id, rt.type_name, r.floor, r.status
                FROM rooms r
                LEFT JOIN room_types rt ON r.type_id = rt.id
                ORDER BY r.room_number
            """)
            rows = cur.fetchall()
            return [Room(
                id=r[0],
                room_number=r[1],
                type_id=r[2],
                type_name=r[3] or "",
                floor=r[4] or "",
                status=r[5]
            ) for r in rows]
        finally:
            cur.close()

    def get_room_by_id(self, room_id: int) -> Optional[Room]:
        """Fetch a single room by ID."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT r.id, r.room_number, r.type_id, rt.type_name, r.floor, r.status
                FROM rooms r
                LEFT JOIN room_types rt ON r.type_id = rt.id
                WHERE r.id = ?
            """, (room_id,))
            r = cur.fetchone()
            if not r:
                return None
            return Room(
                id=r[0],
                room_number=r[1],
                type_id=r[2],
                type_name=r[3] or "",
                floor=r[4] or "",
                status=r[5]
            )
        finally:
            cur.close()

    def get_room_by_number(self, room_number: str) -> Optional[Room]:
        """Fetch a room by room number."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT r.id, r.room_number, r.type_id, rt.type_name, r.floor, r.status
                FROM rooms r
                LEFT JOIN room_types rt ON r.type_id = rt.id
                WHERE r.room_number = ?
            """, (room_number,))
            r = cur.fetchone()
            if not r:
                return None
            return Room(
                id=r[0],
                room_number=r[1],
                type_id=r[2],
                type_name=r[3] or "",
                floor=r[4] or "",
                status=r[5]
            )
        finally:
            cur.close()

    def get_available_rooms(self) -> List[Room]:
        """Get all available rooms."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT r.id, r.room_number, r.type_id, rt.type_name, r.floor, r.status
                FROM rooms r
                LEFT JOIN room_types rt ON r.type_id = rt.id
                WHERE r.status = 'Available'
                ORDER BY r.room_number
            """)
            rows = cur.fetchall()
            return [Room(
                id=r[0],
                room_number=r[1],
                type_id=r[2],
                type_name=r[3] or "",
                floor=r[4] or "",
                status=r[5]
            ) for r in rows]
        finally:
            cur.close()

    def get_occupied_rooms(self) -> List[Room]:
        """Get all occupied rooms."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT r.id, r.room_number, r.type_id, rt.type_name, r.floor, r.status
                FROM rooms r
                LEFT JOIN room_types rt ON r.type_id = rt.id
                WHERE r.status = 'Occupied'
                ORDER BY r.room_number
            """)
            rows = cur.fetchall()
            return [Room(
                id=r[0],
                room_number=r[1],
                type_id=r[2],
                type_name=r[3] or "",
                floor=r[4] or "",
                status=r[5]
            ) for r in rows]
        finally:
            cur.close()

    def update_room_status(self, room_id: int, status: str) -> bool:
        """Update room status."""
        cur = self.conn.cursor()
        try:
            cur.execute(
                "UPDATE rooms SET status = ? WHERE id = ?",
                (status, room_id)
            )
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error updating room status: {e}")
            return False
        finally:
            cur.close()

    def get_room_stats(self) -> dict:
        """Get room statistics."""
        cur = self.conn.cursor()
        try:
            cur.execute("SELECT COUNT(*) FROM rooms")
            total = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM rooms WHERE status = 'Available'")
            available = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM rooms WHERE status = 'Occupied'")
            occupied = cur.fetchone()[0]
            
            cur.execute("SELECT COUNT(*) FROM rooms WHERE status IN ('Dirty', 'Maintenance')")
            dirty = cur.fetchone()[0]
            
            return {
                'total': total,
                'available': available,
                'occupied': occupied,
                'dirty': dirty
            }
        finally:
            cur.close()

    def get_room_types(self) -> List[RoomType]:
        """Get all room types."""
        cur = self.conn.cursor()
        try:
            cur.execute(
                "SELECT id, type_name, base_rate, description FROM room_types ORDER BY type_name"
            )
            rows = cur.fetchall()
            return [RoomType(
                id=r[0],
                type_name=r[1],
                base_rate=r[2],
                description=r[3] or ""
            ) for r in rows]
        finally:
            cur.close()

