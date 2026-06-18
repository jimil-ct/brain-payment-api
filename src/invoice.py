"""Invoice generation module.
Author: Jimil Joshi
"""
from datetime import datetime, timezone
from decimal import Decimal


def generate_invoice(db, user_id: int, items: list[dict], tax_rate: Decimal = Decimal("0.18")) -> dict:
    # Validate items list
    if not items or not isinstance(items, list):
        raise ValueError("Items must be a non-empty list")
    
    # Validate tax_rate to prevent manipulation
    if tax_rate < Decimal('0') or tax_rate > Decimal('0.5'):
        raise ValueError(
            f"Invalid tax_rate: {tax_rate}. Must be between 0 and 0.5 (inclusive)."
        )
    
    if not items or not isinstance(items, list):
        raise ValueError("Items must be a non-empty list")
    if len(items) > 1000:  # Reasonable upper bound
        raise ValueError("Too many items in invoice")
    
    # Validate and sum amounts
    total = Decimal("0")
    for item in items:
        if not isinstance(item, dict) or "amount" not in item:
            raise ValueError("Each item must be a dict with 'amount' key")
        amount = Decimal(str(item["amount"]))
        if amount < 0 or amount > Decimal("1000000"):  # Prevent negative amounts and unreasonable values
            raise ValueError("Item amount must be positive and reasonable")
        total += amount
    tax = total * tax_rate
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO invoices (user_id, subtotal, tax, total, status, created_at) "
        "VALUES (%s, %s, %s, %s, %s, %s)",
        (user_id, str(total), str(tax), str(total + tax), "draft", datetime.now(timezone.utc)),
    )
    db.commit()
    return {"subtotal": str(total), "tax": str(tax), "total": str(total + tax)}
