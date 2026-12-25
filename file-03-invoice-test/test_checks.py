import copy

import pytest
from pydantic import ValidationError

from checks import Invoice, problems
from classic import compare

GOOD = {"supplier": "Northside Supplies", "number": "NS-2048", "date": "2026-12-18", "currency": "USD",
        "items": [{"name": "Paper", "quantity": "12", "price": "4.50", "total": "54.00"},
                  {"name": "Ink", "quantity": "3", "price": "28.75", "total": "86.25"},
                  {"name": "Lamp", "quantity": "2", "price": "31.20", "total": "62.40"}],
        "subtotal": "202.65", "tax": "16.21", "total": "218.86"}


def check(**changes):
    return problems(Invoice(**{**copy.deepcopy(GOOD), **changes}))


def test_correct_invoice_passes():
    assert check() == []


def test_wrong_total_is_found():
    assert "218.36" in check(total="218.36")[0]


def test_missing_total_is_not_zero():
    assert check(total=None) == ["The total is missing."]


def test_empty_invoice_does_not_pass():
    assert len(check(items=[], subtotal=None, tax=None, total=None)) == 4


def test_wrong_row_is_found():
    items = copy.deepcopy(GOOD["items"])
    items[0]["price"] = "4.60"
    assert "Row 1" in check(items=items)[0]


def test_european_number_is_refused():
    with pytest.raises(ValidationError):
        Invoice(**{**GOOD, "total": "1.250,50"})


def test_part_of_a_number_does_not_count():
    assert compare("Tax 16.21", {"tax": "16.21", "wrong": "6.21"}) == {"tax": True, "wrong": False}
