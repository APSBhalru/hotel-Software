"""Adapt PostgreSQL-style SQL for SQLite execution."""

import re


def adapt_sql(sql: str) -> str:
    """Convert common PostgreSQL patterns to SQLite equivalents."""
    s = sql

    # Placeholders
    s = s.replace("%s", "?")

    # Booleans
    s = re.sub(r"\bTRUE\b", "1", s, flags=re.IGNORECASE)
    s = re.sub(r"\bFALSE\b", "0", s, flags=re.IGNORECASE)

    # Date formatting
    s = re.sub(
        r"TO_CHAR\s*\(\s*o\.order_date\s*,\s*'DD-Mon HH24:MI'\s*\)",
        "strftime('%d-%b %H:%M', o.order_date)",
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(
        r"TO_CHAR\s*\(\s*o\.order_date\s*,\s*'HH24:MI'\s*\)",
        "strftime('%H:%M', o.order_date)",
        s,
        flags=re.IGNORECASE,
    )

    # Night count: (check_out - check_in) in PostgreSQL
    s = re.sub(
        r"\(\s*r\.check_out\s*-\s*r\.check_in\s*\)",
        "(CAST(julianday(r.check_out) - julianday(r.check_in) AS INTEGER))",
        s,
    )

    # lastval() -> last_insert_rowid()
    s = re.sub(r"SELECT\s+lastval\s*\(\s*\)", "SELECT last_insert_rowid()", s, flags=re.IGNORECASE)

    # DATE(column) = CURRENT_DATE
    s = re.sub(r"DATE\s*\(\s*(\w+\.\w+)\s*\)", r"date(\1)", s, flags=re.IGNORECASE)
    # CURRENT_DATE -> DATE('now', 'localtime')
    s = re.sub(r"\bCURRENT_DATE\b", "DATE('now', 'localtime')", s, flags=re.IGNORECASE)

    return s
