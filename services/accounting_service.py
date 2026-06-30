"""Accounting and billing service — to be implemented."""

from typing import List, Optional
from models.accounting.invoice import Folio, FolioCharge
from models.accounting.transaction import JournalEntry, JournalLine
from database.connection import DbConnection


class BillingService:
    """Service for guest billing and folio management."""

    def __init__(self, conn: DbConnection):
        self.conn = conn

    def add_folio_charge(self, reservation_id: int, description: str, 
                        amount: float, charge_type: str = "F&B", user_id: int = None) -> bool:
        """Add a charge to guest folio."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                INSERT INTO folio_charges 
                (reservation_id, charge_date, description, amount, charge_type, added_by)
                VALUES (?, date('now'), ?, ?, ?, ?)
            """, (reservation_id, description, amount, charge_type, user_id))
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error adding folio charge: {e}")
            return False
        finally:
            cur.close()

    def get_folio(self, reservation_id: int) -> Optional[Folio]:
        """Get complete folio for a reservation."""
        cur = self.conn.cursor()
        try:
            # Get reservation and room details
            cur.execute("""
                SELECT r.id, r.room_id, r.check_in, r.check_out, g.first_name, g.last_name, rm.room_number
                FROM reservations r
                JOIN guests g ON r.guest_id = g.id
                JOIN rooms rm ON r.room_id = rm.id
                WHERE r.id = ?
            """, (reservation_id,))
            res = cur.fetchone()
            if not res:
                return None

            folio = Folio(
                reservation_id=res[0],
                room_number=res[6],
                guest_name=f"{res[4]} {res[5]}",
                check_in=res[2],
                check_out=res[3]
            )

            # Get all charges
            cur.execute("""
                SELECT id, reservation_id, charge_date, description, amount, charge_type, added_by
                FROM folio_charges WHERE reservation_id = ? ORDER BY charge_date
            """, (reservation_id,))
            charges = cur.fetchall()
            for charge in charges:
                folio.add_charge(FolioCharge(
                    id=charge[0],
                    reservation_id=charge[1],
                    charge_date=charge[2],
                    description=charge[3],
                    amount=charge[4],
                    charge_type=charge[5],
                    added_by=charge[6]
                ))

            return folio
        finally:
            cur.close()

    def get_folio_total(self, reservation_id: int) -> float:
        """Get total charges for a folio."""
        cur = self.conn.cursor()
        try:
            cur.execute(
                "SELECT SUM(amount) FROM folio_charges WHERE reservation_id = ?",
                (reservation_id,)
            )
            result = cur.fetchone()
            return result[0] or 0.0 if result else 0.0
        finally:
            cur.close()


class AccountingService:
    """Service for accounting operations and journal entries."""

    def __init__(self, conn: DbConnection):
        self.conn = conn

    def create_journal_entry(self, entry_date: str, narration: str, 
                            ref_type: str = None, ref_id: int = None, 
                            user_id: int = None) -> Optional[int]:
        """Create a journal entry. Returns entry ID."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                INSERT INTO journal_entries 
                (entry_date, ref_type, ref_id, narration, created_by, created_at)
                VALUES (?, ?, ?, ?, ?, datetime('now', 'localtime'))
            """, (entry_date, ref_type, ref_id, narration, user_id))
            entry_id = cur.lastrowid
            self.conn.commit()
            return entry_id
        except Exception as e:
            self.conn.rollback()
            print(f"Error creating journal entry: {e}")
            return None
        finally:
            cur.close()

    def add_journal_line(self, entry_id: int, account_id: int, 
                        debit: float = 0.0, credit: float = 0.0, 
                        narration: str = "") -> bool:
        """Add a debit/credit line to a journal entry."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                INSERT INTO journal_lines 
                (entry_id, account_id, debit, credit, narration)
                VALUES (?, ?, ?, ?, ?)
            """, (entry_id, account_id, debit, credit, narration))
            self.conn.commit()
            return True
        except Exception as e:
            self.conn.rollback()
            print(f"Error adding journal line: {e}")
            return False
        finally:
            cur.close()

    def get_journal_entry(self, entry_id: int) -> Optional[JournalEntry]:
        """Get a complete journal entry with all lines."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT id, entry_date, ref_type, ref_id, narration, created_by, created_at
                FROM journal_entries WHERE id = ?
            """, (entry_id,))
            e = cur.fetchone()
            if not e:
                return None

            entry = JournalEntry(
                id=e[0], entry_date=e[1], ref_type=e[2], ref_id=e[3],
                narration=e[4], created_by=e[5], created_at=e[6]
            )

            # Get all lines
            cur.execute("""
                SELECT jl.id, jl.entry_id, jl.account_id, c.code, c.name, jl.debit, jl.credit, jl.narration
                FROM journal_lines jl
                JOIN coa c ON jl.account_id = c.id
                WHERE jl.entry_id = ? ORDER BY jl.id
            """, (entry_id,))
            lines = cur.fetchall()
            for line in lines:
                entry.add_line(JournalLine(
                    id=line[0], entry_id=line[1], account_id=line[2],
                    account_code=line[3], account_name=line[4],
                    debit=line[5], credit=line[6], narration=line[7]
                ))

            return entry
        finally:
            cur.close()

    def get_coa_accounts(self, account_type: str = None) -> List[dict]:
        """Get chart of accounts, optionally filtered by type."""
        cur = self.conn.cursor()
        try:
            if account_type:
                cur.execute(
                    "SELECT id, code, name, type FROM coa "
                    "WHERE type = ? AND is_active = 1 AND COALESCE(is_group,0)=0 ORDER BY code",
                    (account_type,)
                )
            else:
                cur.execute(
                    "SELECT id, code, name, type FROM coa "
                    "WHERE is_active = 1 AND COALESCE(is_group,0)=0 ORDER BY code"
                )
            rows = cur.fetchall()
            return [{'id': r[0], 'code': r[1], 'name': r[2], 'type': r[3]} for r in rows]
        finally:
            cur.close()

    def get_account_balance(self, account_id: int) -> dict:
        """Get debit/credit balance for an account."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT SUM(debit) as debit_total, SUM(credit) as credit_total
                FROM journal_lines WHERE account_id = ?
            """, (account_id,))
            r = cur.fetchone()
            return {
                'debit': r[0] or 0.0,
                'credit': r[1] or 0.0,
                'balance': (r[0] or 0.0) - (r[1] or 0.0)
            }
        finally:
            cur.close()

    def get_trial_balance(self) -> List[dict]:
        """Get trial balance for all accounts."""
        cur = self.conn.cursor()
        try:
            cur.execute("""
                SELECT c.id, c.code, c.name, c.type,
                       SUM(CASE WHEN jl.debit > 0 THEN jl.debit ELSE 0 END) as debit_total,
                       SUM(CASE WHEN jl.credit > 0 THEN jl.credit ELSE 0 END) as credit_total
                FROM coa c
                LEFT JOIN journal_lines jl ON c.id = jl.account_id
                WHERE c.is_active = 1
                GROUP BY c.id, c.code, c.name, c.type
                ORDER BY c.code
            """)
            rows = cur.fetchall()
            return [{
                'id': r[0],
                'code': r[1],
                'name': r[2],
                'type': r[3],
                'debit': r[4] or 0.0,
                'credit': r[5] or 0.0,
                'balance': (r[4] or 0.0) - (r[5] or 0.0)
            } for r in rows]
        finally:
            cur.close()

