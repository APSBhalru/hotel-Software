"""Chart of accounts entity model."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ChartOfAccount:
    """Chart of accounts entry for accounting."""
    id: Optional[int] = None
    code: str = ""
    name: str = ""
    type: str = ""  # Asset, Liability, Equity, Income, Expense
    parent_id: Optional[int] = None
    is_active: bool = True

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'type': self.type,
            'parent_id': self.parent_id,
            'is_active': self.is_active,
        }

