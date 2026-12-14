
import re
from decimal import Decimal, InvalidOperation


def verify_transaction(db, transaction_id, account, amount):
    transaction_id = transaction_id.strip()
    account = account.strip()

    status = "REJECTED"
    reason = ""

    if not re.fullmatch(r"[A-Za-z0-9-]{6,40}", transaction_id):
        reason = "Invalid transaction ID"

    elif not re.fullmatch(r"[0-9]{8,20}", account):
        reason = "Invalid account reference"

    else:
        try:
            value = Decimal(amount)
            if not value.is_finite() or value <= 0 or value > Decimal("1000000"):
                reason = "Invalid or excessive transaction amount"
        except (InvalidOperation, TypeError):
            reason = "Invalid transaction amount"

    if not reason:
        duplicate = db.execute(
            "SELECT id FROM transactions WHERE transaction_id = ?",
            (transaction_id,)
        ).fetchone()

        if duplicate:
            reason = "Duplicate transaction detected"

    if not reason:
        status = "APPROVED"
        reason = "All security checks passed"

    masked_account = "******" + account[-4:] if len(account) >= 4 else "****"

    db.execute("""
        INSERT INTO transactions
        (transaction_id, account, amount, status, reason)
        VALUES (?, ?, ?, ?, ?)
    """, (transaction_id, masked_account, float(value) if status == "APPROVED" else 0,
          status, reason))

    db.execute("""
        INSERT INTO security_logs (transaction_id, event, details)
        VALUES (?, ?, ?)
    """, (transaction_id or "INVALID", status, reason))

    db.commit()

    return {
        "status": status,
        "message": reason
    }
