"""Rules that decide whether an invoice can continue or needs a person."""
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

CENT = Decimal("0.01")


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str | None
    quantity: Decimal | None
    price: Decimal | None
    total: Decimal | None


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid")
    supplier: str | None
    number: str | None
    date: str | None
    currency: str | None
    items: list[Item]
    subtotal: Decimal | None
    tax: Decimal | None
    total: Decimal | None


def problems(invoice):
    """An empty list means that the invoice passed. A missing number is a problem, never a zero."""
    found = [f"The {name} is missing." for name in ("supplier", "number", "date", "currency", "subtotal", "tax", "total")
             if getattr(invoice, name) in (None, "")]
    if not invoice.items:
        found.append("There are no items.")
    for n, item in enumerate(invoice.items, 1):
        if None in (item.name, item.quantity, item.price, item.total):
            found.append(f"Row {n} has a missing value.")
        elif abs(item.quantity * item.price - item.total) > CENT:
            found.append(f"Row {n}: {item.quantity} x {item.price} is not {item.total}.")
    totals = [item.total for item in invoice.items]
    if invoice.items and None not in totals and invoice.subtotal is not None and abs(sum(totals) - invoice.subtotal) > CENT:
        found.append(f"The rows add up to {sum(totals)}, but the subtotal is {invoice.subtotal}.")
    if None not in (invoice.subtotal, invoice.tax, invoice.total) and abs(invoice.subtotal + invoice.tax - invoice.total) > CENT:
        found.append(f"Subtotal and tax make {invoice.subtotal + invoice.tax}, but the total is {invoice.total}.")
    return found
