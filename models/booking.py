"""Booking / reservation entity model."""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime


@dataclass
class Booking:
    """Reservation/booking information."""
    id: Optional[int] = None
    guest_id: int = 0
    room_id: int = 0
    check_in: str = ""  # ISO format date-time
    check_out: str = ""  # ISO format date-time
    adults: int = 1
    children: int = 0
    rate_per_night: float = 0.0
    remarks: str = ""
    status: str = "Reserved"  # Reserved, Checked-in, Checked-out, Cancelled
    folio_no: str = ""
    created_by: Optional[int] = None
    created_at: str = ""

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'guest_id': self.guest_id,
            'room_id': self.room_id,
            'check_in': self.check_in,
            'check_out': self.check_out,
            'adults': self.adults,
            'children': self.children,
            'rate_per_night': self.rate_per_night,
            'remarks': self.remarks,
            'status': self.status,
            'folio_no': self.folio_no,
            'created_by': self.created_by,
            'created_at': self.created_at,
        }

    def is_active(self) -> bool:
        return self.status in ["Reserved", "Checked-in"]

    def is_checked_in(self) -> bool:
        return self.status == "Checked-in"

    def guest_count(self) -> int:
        return self.adults + self.children

