"""Educational fixture: an in-memory invoice API with a missing ownership check.

Harmless: no network, no database, fixed sample records only.
"""

INVOICES = {1: {"owner": "alice", "amount": 120}, 2: {"owner": "bob", "amount": 340}}


def get_invoice(invoice_id, caller):
    """BUG (on purpose): the caller is never compared with the invoice owner."""
    return INVOICES.get(invoice_id)


def fixed_get_invoice(invoice_id, caller):
    inv = INVOICES.get(invoice_id)
    return inv if inv and inv["owner"] == caller else None
