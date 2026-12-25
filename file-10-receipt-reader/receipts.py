"""The shape of a receipt, and the checks that decide if a person should look at it."""
from decimal import Decimal

from pydantic import BaseModel, Field


class Item(BaseModel):
    name: str
    amount: Decimal | None = None


class Receipt(BaseModel):
    store: str | None = None
    date: str | None = None
    currency: str | None = None
    items: list[Item] = Field(default_factory=list, max_length=200)
    tax: Decimal | None = None
    total: Decimal | None = None
    unreadable: list[str] = Field(default_factory=list, max_length=20)


def problems(receipt: Receipt) -> list[str]:
    """Returns reasons to check the receipt by hand. An empty list means the numbers agree."""
    found = [f"The AI could not read: {part}" for part in receipt.unreadable]
    if receipt.total is None:
        found.append("The total is missing.")
    if not receipt.items:
        found.append("No items were found.")
    if any(item.amount is None for item in receipt.items):
        found.append("At least one price is missing.")
    if found:
        return found

    added = sum((item.amount for item in receipt.items), receipt.tax or Decimal(0))
    if added != receipt.total:
        found.append(f"The items and tax add up to {added:.2f}, but the total says {receipt.total:.2f}.")
    return found
