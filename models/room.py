"""Room entity model with types and status."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class RoomType:
    """Room type definition."""
    id: Optional[int] = None
    type_name: str = ""
    base_rate: float = 0.0
    description: str = ""

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'type_name': self.type_name,
            'base_rate': self.base_rate,
            'description': self.description,
        }


@dataclass
class Room:
    """Room entity with type and availability status."""
    id: Optional[int] = None
    room_number: str = ""
    type_id: Optional[int] = None
    type_name: str = ""
    floor: str = ""
    status: str = "Available"  # Available, Occupied, Dirty, Maintenance

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'room_number': self.room_number,
            'type_id': self.type_id,
            'type_name': self.type_name,
            'floor': self.floor,
            'status': self.status,
        }

    def is_available(self) -> bool:
        return self.status == "Available"

    def is_occupied(self) -> bool:
        return self.status == "Occupied"
