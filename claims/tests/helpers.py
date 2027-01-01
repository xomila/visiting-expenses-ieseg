"""Shared test data: the three roles and the FAO's own Excel example."""
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile

from claims import rules
from claims.models import Category, Claim, Expense
from claims.roles import FAO, PROFESSORS

PASSWORD = "Test-pass-2026!"


def user(username, group=None, **extra):
    person = User.objects.create_user(username, password=PASSWORD, first_name=username.title(),
                                      last_name="Test", email=f"{username}@example.org", **extra)
    if group:
        person.groups.add(Group.objects.get(name=group))
        person.refresh_from_db()
    return person


def professor(username="prof"):
    return user(username, PROFESSORS)


def fao(username="fao"):
    return user(username, FAO)


def expense(claim, category, day, amount, vendor="Vendor", checked=True, receipt=True, ocr=None):
    item = Expense(claim=claim, category=Category.objects.get(code=category), date=day,
                   amount=Decimal(amount), vendor=vendor, checked=checked, ocr=ocr or {})
    if receipt:
        item.receipt.save("receipt.jpg", ContentFile(b"\xff\xd8\xff fake jpeg " + vendor.encode()), save=False)
    rules.assign_envelope(item)
    item.save()
    return item


def fao_example(owner):
    """The Excel tab 'exemple Violette tuto': 1 to 5 September 2025 in Lille, from Europe.
    (The Excel shows these dates with day and month swapped: 09/01, 09/05...)"""
    claim = Claim.objects.create(professor=owner, title="FAO example", origin=Claim.EUROPE,
                                 first_day=date(2025, 9, 1), last_day=date(2025, 9, 5))
    items = {
        "flight": expense(claim, "plane-eu", date(2025, 9, 1), "450", "Norwegian Airlines"),
        "hotel": expense(claim, "hotel-lille", date(2025, 9, 5), "480", "Adagio Lille Grand Place"),
        "lunch": expense(claim, "meal-lille", date(2025, 9, 2), "12", "Carrefour City Lille"),
        "dinner": expense(claim, "meal-lille", date(2025, 9, 2), "80", "La Guinguette"),
        "coffee": expense(claim, "meal-lille", date(2025, 9, 3), "16", "Starbucks"),
        "train": expense(claim, "train-campuses", date(2025, 9, 5), "40", "SNCF Lille Paris"),
    }
    return claim, items


def fao_decisions(items):
    """What the FAO decided in its Excel: half of the dinner, nothing for the card slip."""
    for key, item in items.items():
        item.decision, item.accepted_amount = Expense.ACCEPTED, item.amount
        if key == "dinner":
            item.decision, item.accepted_amount = Expense.PARTIAL, Decimal("40")
            item.decision_reason = "Only the professor's share is reimbursed"
        if key == "coffee":
            item.decision, item.accepted_amount = Expense.REJECTED, Decimal("0")
            item.decision_reason = "Card slip only: the itemised receipt is needed"
        item.save()
