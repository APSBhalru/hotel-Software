"""Invoice / billing entity model."""

from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class FolioCharge:
    """Individual charge on a guest folio."""
    id: Optional[int] = None
    reservation_id: int = 0
    charge_date: str = ""
    description: str = ""
    amount: float = 0.0
    charge_type: str = "F&B"  # F&B, Room, Laundry, etc.
    added_by: Optional[int] = None

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'reservation_id': self.reservation_id,
            'charge_date': self.charge_date,
            'description': self.description,
            'amount': self.amount,
            'charge_type': self.charge_type,
            'added_by': self.added_by,
        }


@dataclass
class Folio:
    """Guest folio / invoice with charges."""
    reservation_id: int = 0
    room_number: str = ""
    guest_name: str = ""
    check_in: str = ""
    check_out: str = ""
    charges: List[FolioCharge] = field(default_factory=list)

    @property
    def total_charges(self) -> float:
        return sum(c.amount for c in self.charges)

    def add_charge(self, charge: FolioCharge) -> None:
        self.charges.append(charge)

    def to_dict(self) -> dict:
        return {
            'reservation_id': self.reservation_id,
            'room_number': self.room_number,
            'guest_name': self.guest_name,
            'check_in': self.check_in,
            'check_out': self.check_out,
            'total_charges': self.total_charges,
            'charges': [c.to_dict() for c in self.charges],
        }

