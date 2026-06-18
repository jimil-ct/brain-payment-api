"""Invoice generation module.
Author: Jimil Joshi
"""
from datetime import datetime, timezone
from decimal import Decimal


def generate_invoice(db, user_id: int, items: list[dict], tax_rate: Decimal = Decimal("0.18")) -> dict:
    # REMOVED: This function is vulnerable to IDOR - it accepts arbitrary user_id without authorization
    # Use generate_invoice_secure() instead
    raise NotImplementedError(
        "generate_invoice() is deprecated due to IDOR vulnerability. "
        "Use generate_invoice_secure(db, authenticated_user_id, user_id, items, tax_rate, is_admin=False) instead."
    )


def generate_invoice_secure(db, authenticated_user_id: int, user_id: int, items: list[dict], 
                             tax_rate: Decimal = Decimal("0.18"), is_admin: bool = False) -> dict:
    # Authorization check: user can only create invoices for themselves unless they are admin
    if not is_admin and authenticated_user_id != user_id:
        raise PermissionError("Cannot create invoice for another user")

    # Validate items list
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
