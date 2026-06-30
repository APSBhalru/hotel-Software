"""Ledger transaction entity model."""

from dataclasses import dataclass, field
from typing import Optional, List


@dataclass
class JournalLine:
    """Individual debit/credit line in a journal entry."""
    id: Optional[int] = None
    entry_id: Optional[int] = None
    account_id: int = 0
    account_code: str = ""
    account_name: str = ""
    debit: float = 0.0
    credit: float = 0.0
    narration: str = ""

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'entry_id': self.entry_id,
            'account_id': self.account_id,
            'account_code': self.account_code,
            'account_name': self.account_name,
            'debit': self.debit,
            'credit': self.credit,
            'narration': self.narration,
        }


@dataclass
class JournalEntry:
    """Journal entry with multiple debit/credit lines."""
    id: Optional[int] = None
    entry_date: str = ""
    ref_type: str = ""  # Booking, FB, Laundry, etc.
    ref_id: Optional[int] = None
    narration: str = ""
    created_by: Optional[int] = None
    created_at: str = ""
    lines: List[JournalLine] = field(default_factory=list)

    def add_line(self, line: JournalLine) -> None:
        self.lines.append(line)

    @property
    def total_debit(self) -> float:
        return sum(l.debit for l in self.lines)

    @property
    def total_credit(self) -> float:
        return sum(l.credit for l in self.lines)

    def is_balanced(self) -> bool:
        return abs(self.total_debit - self.total_credit) < 0.01

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'entry_date': self.entry_date,
            'ref_type': self.ref_type,
            'ref_id': self.ref_id,
            'narration': self.narration,
            'created_by': self.created_by,
            'created_at': self.created_at,
            'total_debit': self.total_debit,
            'total_credit': self.total_credit,
            'is_balanced': self.is_balanced(),
            'lines': [l.to_dict() for l in self.lines],
        }

