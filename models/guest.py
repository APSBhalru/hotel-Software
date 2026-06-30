"""Guest entity model."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Guest:
    """Guest/customer information."""
    id: Optional[int] = None
    title: str = ""
    first_name: str = ""
    last_name: str = ""
    mobile: str = ""
    email: str = ""
    id_type: str = ""  # Passport, PAN, Aadhar, etc.
    id_number: str = ""
    nationality: str = ""
    address: str = ""
    company: str = ""

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'mobile': self.mobile,
            'email': self.email,
            'id_type': self.id_type,
            'id_number': self.id_number,
            'nationality': self.nationality,
            'address': self.address,
            'company': self.company,
        }

