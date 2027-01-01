"""
MISSION 3 (and a little of mission 2): the FAO's rules, in Python.

This file is a CONTRACT: the names, the inputs and the outputs below are fixed,
because the pages and the tests use them. What happens inside is yours to build,
with your LLM. Until then, every function answers something harmless, so the app
keeps running ("not built yet").

The rules, from the FAO's slides and Excel template:
1. Which budget line (envelope) does an expense count in?
   - travel to and from home (categories of kind "travel"): the line of the visitor's
     origin, "travel-europe" or "travel-overseas" (claim.origin);
   - hotel, meals, local transport (kind "stay"): "week-lille" or "week-paris" from the
     category's campus, but "weekend" when the expense is on a Saturday or a Sunday;
   - trains between the campuses (kind "commuting"): "commuting";
   - visa fees (kind "visa"): "visa".
   The FAO can choose another line by hand (expense.envelope_set_by_fao): then keep it.
2. How much of an expense counts? Not reviewed yet: what was paid. Accepted: what was paid.
   Partly accepted: the accepted amount. Not reimbursed: nothing.
3. Each line has a limit (envelope.cap, None means no limit). What the visitor can invoice
   on a line is what counts, up to the limit. Above it, warn.
4. Invoice 1 adds up the lines of invoice 1 (travel), Invoice 2 all the others.

The FAO's own Excel example must give Invoice 1 = 450.00 € and Invoice 2 = 572.00 €:
    python manage.py test claims.tests.test_rules
"""
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from .models import Category, Claim, Envelope, Expense  # noqa: F401 (you will need them)

ZERO = Decimal("0.00")
NEAR_LIMIT = Decimal("0.80")  # from 80% of a limit, a line is "close to the limit"


def money(value):
    """1234.5 -> '1,234.50 €' for messages."""
    return f"{value:,.2f} €"


def is_weekend(day):
    """True on a Saturday or a Sunday."""
    return day.weekday() >= 5


# ---------- 1. Which line? ----------
def envelope_code_for(expense):
    """The code of the envelope this expense counts in ("week-lille", "weekend"...), or None
    when the expense has no category yet. Rule 1 above."""
    return None  # TODO mission 3


def assign_envelope(expense):
    """Set expense.envelope (an Envelope object, or None) from envelope_code_for(),
    unless the FAO chose the line by hand. Does not save. Returns the envelope."""
    return expense.envelope  # TODO mission 3


# ---------- 2. How much counts? ----------
def counted_amount(expense):
    """A Decimal: what counts of this expense after the FAO's decision. Rule 2 above."""
    return expense.amount or ZERO  # TODO mission 3


# ---------- 3. The lines of a claim ----------
@dataclass
class Line:
    """One budget line of a claim. The pages read: envelope, used, cap, remaining, over,
    payable, state ("ok", "near", "over" or "none" when there is no limit), percent (0 to 100)."""

    envelope: Envelope
    used: Decimal = ZERO
    expenses: int = 0

    @property
    def cap(self):
        return self.envelope.cap

    @property
    def remaining(self):
        return None  # TODO mission 3: the limit minus what is used, None without a limit

    @property
    def over(self):
        return ZERO  # TODO mission 3: how much is above the limit

    @property
    def payable(self):
        return self.used  # TODO mission 3: what counts, up to the limit

    @property
    def state(self):
        return "none"  # TODO mission 3

    @property
    def percent(self):
        return 0  # TODO mission 3: for the progress bar


def budget(claim):
    """A list of Line, one per envelope that has at least one expense of this claim,
    in the order of the Excel (envelope.order)."""
    return []  # TODO mission 3


# ---------- 4. The two invoices ----------
@dataclass
class Totals:
    claimed: Decimal = ZERO   # everything the visitor paid
    counted: Decimal = ZERO   # after the FAO's decisions
    invoice1: Decimal = ZERO  # travel, up to the limits
    invoice2: Decimal = ZERO  # stay, up to the limits
    over: Decimal = ZERO      # above the limits, not payable
    lines: list = field(default_factory=list)
    not_built: bool = False   # the pages say "not built yet" while this is True

    @property
    def payable(self):
        return self.invoice1 + self.invoice2


def totals(claim):
    """A Totals for this claim: the lines from budget(), and the sums. Rules 3 and 4."""
    return Totals(not_built=True)  # TODO mission 3: compute it, and leave not_built False


# ---------- 5. What deserves a look ----------
@dataclass
class Alert:
    level: str  # "info", "warning" or "danger"
    text: str


def alerts_for(expense):
    """A list of Alert for one expense. The tests expect at least:
    - "danger" when there is no receipt (and it was not deleted for retention);
    - "warning" when the date is outside the visit (one day of margin on each side);
    - "info" for a hotel, meal or transport on a weekend ("Spent on a weekend...");
    - "warning" when the amount read on the receipt (expense.ocr["total"]) differs
      from the amount entered: "The receipt reads 80.00 €, but 85.00 € was entered.";
    - "warning" for another currency ("Receipt in CAD...");
    - "warning" for a card slip without details (expense.ocr["itemized"] is False):
      "Card slip only...";
    - "info" for a bill for several people (expense.ocr["people"] > 1): "Bill for 2 people...";
    - "danger" when the same receipt (expense.receipt_sha256) is in another expense of
      the same professor: "The same receipt is already in claim #12."
    """
    return []  # TODO mission 3


def claim_alerts(claim, lines=None):
    """A list of Alert for the budget lines above or close to their limit, for example
    "Visa: 80.00 € for a limit of 60.00 € (20.00 € over)."."""
    return []  # TODO mission 3


# ---------- 6. From a receipt reading to a category (mission 2) ----------
def suggest_category(reading, claim):
    """The code of the category a reading suggests ("hotel-lille", "plane-eu"...), or None.
    reading is a dict like Expense.ocr: kind (plane, train, hotel, meal, public_transport,
    visa, other), city, route, vendor. Examples the tests check:
    - plane: "plane-non-eu" for a visitor from outside Europe, else "plane-eu";
    - train from Lille to Paris (or back): "train-campuses", other trains "train-eu";
    - hotel in Puteaux (La Défense, IÉSEG's Paris campus): "hotel-paris";
    - meal in Lille: "meal-lille"; public transport at La Défense: "transport-paris";
    - visa: "visa"; a meal in Berlin, or anything else: None.
    """
    return None  # TODO mission 2
