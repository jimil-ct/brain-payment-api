"""Invoice generation module.
Author: Jimil Joshi
"""
from datetime import datetime, timezone
from decimal import Decimal


def generate_invoice(db, user_id: int, items: list[dict], tax_rate: Decimal = Decimal("0.18")) -> dict:
    # Validate items list
    # Authorization check: verify user exists and is authorized
    cursor = db.cursor()
    cursor.execute("SELECT id FROM users WHERE id = %s AND active = true", (user_id,))
    if not cursor.fetchone():
        raise PermissionError(f"User {user_id} not authorized for invoice generation")
 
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
    invoice_id = cursor.lastrowid
    return {"subtotal": str(total), "tax": str(tax), "total": str(total + tax), "invoice_id": invoice_id}


def finalize_invoice(db, invoice_id: int, user_id: int) -> dict:
    """
    Transition an invoice from draft to issued status.
    
    Args:
        db: database connection
        invoice_id: invoice ID to finalize
        user_id: user ID for authorization check
    
    Returns:
        dict with success and new status
    """
    cursor = db.cursor()
    cursor.execute(
        "SELECT status, user_id FROM invoices WHERE id = %s",
        (invoice_id,)
    )
    row = cursor.fetchone()
    if not row:
        raise ValueError("Invoice not found")
    
    current_status, invoice_user_id = row
    
    # Authorization check: user can only finalize their own invoices
    if invoice_user_id != user_id:
        raise ValueError("Unauthorized: cannot finalize another user's invoice")
    
    if current_status != "draft":
        raise ValueError(f"Cannot finalize invoice in {current_status} status")
    
    cursor.execute(
        "UPDATE invoices SET status = 'issued', updated_at = %s WHERE id = %s",
        (datetime.now(timezone.utc), invoice_id)
    )
    db.commit()
    return {"success": True, "status": "issued"}


def mark_invoice_paid(db, invoice_id: int, payment_id: int) -> dict:
    """
    Transition an invoice from issued to paid status.
    
    Args:
        db: database connection
        invoice_id: invoice ID to mark as paid
        payment_id: associated payment ID
    
    Returns:
        dict with success and new status
    """
    cursor = db.cursor()
    cursor.execute("SELECT status FROM invoices WHERE id = %s", (invoice_id,))
    row = cursor.fetchone()
    if not row:
        raise ValueError("Invoice not found")
    
    current_status = row[0]
    
    if current_status != "issued":
        raise ValueError(f"Cannot mark invoice as paid from {current_status} status")
    
    cursor.execute(
        "UPDATE invoices SET status = 'paid', payment_id = %s, updated_at = %s WHERE id = %s",
        (payment_id, datetime.now(timezone.utc), invoice_id)
    )
    db.commit()
    return {"success": True, "status": "paid"}
