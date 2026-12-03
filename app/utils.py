"""Helper functions used when building application documents."""

import re
from datetime import date, datetime
from decimal import Decimal
from uuid import uuid4


def calculate_total(items):
    """Return the sum of all item amounts."""
    total = sum((Decimal(str(item["amount"])) for item in items), Decimal("0"))
    return float(total)


def format_amount(amount):
    """Format a money amount for display, e.g. 1500.5 -> '1,500.50'."""
    return f"{Decimal(str(amount)):,.2f}"


def format_date(date_value):
    """Convert '2026-12-03' (ISO) or a date object to '03/12/2026' (DD/MM/YYYY)."""
    if isinstance(date_value, date):
        return date_value.strftime("%d/%m/%Y")
    d = datetime.strptime(date_value, "%Y-%m-%d")
    return d.strftime("%d/%m/%Y")


def safe_filename(applicant_name):
    """Build a safe .docx file name from the applicant's name."""
    name = re.sub(r"[^A-Za-z0-9]+", "_", applicant_name).strip("_") or "document"
    return f"{name}_{uuid4().hex[:8]}.docx"
