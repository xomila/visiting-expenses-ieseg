"""
The FAO's rules (claims/rules.py), checked against the FAO's own Excel example.
Run: python manage.py test claims
"""
from datetime import date
from decimal import Decimal

from django.test import TestCase

from claims import rules
from claims.models import Claim, Envelope, Expense

from .helpers import expense, fao_decisions, fao_example, professor


class FaoExcelExample(TestCase):
    """Excel tab 'exemple Violette tuto': Invoice 1 = 450, Invoice 2 = 572."""

    def setUp(self):
        self.claim, self.items = fao_example(professor())

    def test_each_expense_lands_in_the_excel_column(self):
        lines = {key: item.envelope.code for key, item in self.items.items()}
        self.assertEqual(lines, {"flight": "travel-europe", "hotel": "week-lille", "lunch": "week-lille",
                                 "dinner": "week-lille", "coffee": "week-lille", "train": "commuting"})

    def test_the_two_invoices_after_the_fao_decisions(self):
        fao_decisions(self.items)
        totals = rules.totals(self.claim)
        self.assertEqual(totals.invoice1, Decimal("450.00"))
        self.assertEqual(totals.invoice2, Decimal("572.00"))
        self.assertEqual(totals.claimed, Decimal("1078.00"))
        self.assertEqual(totals.over, Decimal("0.00"))

    def test_what_is_left_on_each_line(self):
        fao_decisions(self.items)
        left = {line.envelope.code: line.remaining for line in rules.budget(self.claim)}
        self.assertEqual(left["travel-europe"], Decimal("50.00"))   # 500 - 450
        self.assertEqual(left["week-lille"], Decimal("318.00"))     # 850 - (480 + 12 + 40 + 0)
        self.assertIsNone(left["commuting"])                       # no limit

    def test_before_the_review_everything_paid_counts(self):
        totals = rules.totals(self.claim)
        self.assertEqual(totals.invoice2, Decimal("628.00"))  # 480 + 12 + 80 + 16 + 40

    def test_a_day_month_swap_would_break_the_weekend_rule(self):
        """The Excel stores 2 September as 9 February 2025, a Sunday."""
        self.items["lunch"].date = date(2025, 2, 9)
        self.assertEqual(rules.envelope_code_for(self.items["lunch"]), "weekend")


class WhichLine(TestCase):
    def setUp(self):
        self.owner = professor()

    def claim(self, origin=Claim.EUROPE):
        return Claim.objects.create(professor=self.owner, title="Visit", origin=origin,
                                    first_day=date(2026, 11, 23), last_day=date(2026, 11, 27))

    def test_travel_follows_the_visitors_origin(self):
        claim = self.claim(Claim.OVERSEAS)
        self.assertEqual(expense(claim, "plane-eu", date(2026, 11, 22), "100").envelope.code, "travel-overseas")
        self.assertEqual(expense(claim, "train-eu", date(2026, 11, 22), "50").envelope.code, "travel-overseas")

    def test_weekend_stay_counts_in_weekend_whatever_the_campus(self):
        claim = self.claim()
        self.assertEqual(expense(claim, "meal-paris", date(2026, 11, 28), "20").envelope.code, "weekend")
        self.assertEqual(expense(claim, "hotel-lille", date(2026, 11, 22), "90").envelope.code, "weekend")
        self.assertEqual(expense(claim, "meal-paris", date(2026, 11, 24), "20").envelope.code, "week-paris")

    def test_trains_between_campuses_and_visas(self):
        claim = self.claim()
        self.assertEqual(expense(claim, "train-campuses", date(2026, 11, 28), "40").envelope.code, "commuting")
        self.assertEqual(expense(claim, "visa", date(2026, 11, 1), "60").envelope.code, "visa")

    def test_the_fao_can_move_an_expense_to_another_line(self):
        claim = self.claim()
        hotel = expense(claim, "hotel-paris", date(2026, 11, 22), "972")  # arrives on a Sunday
        self.assertEqual(hotel.envelope.code, "weekend")
        hotel.envelope = Envelope.objects.get(code="week-paris")
        hotel.envelope_set_by_fao = True
        rules.assign_envelope(hotel)
        self.assertEqual(hotel.envelope.code, "week-paris")

    def test_limits_cap_what_can_be_invoiced(self):
        claim = self.claim()
        expense(claim, "visa", date(2026, 11, 1), "80")
        totals = rules.totals(claim)
        self.assertEqual(totals.invoice2, Decimal("60.00"))
        self.assertEqual(totals.over, Decimal("20.00"))
        self.assertEqual([line.state for line in totals.lines], ["over"])
        self.assertIn("20.00 € over", rules.claim_alerts(claim)[0].text)

    def test_close_to_a_limit(self):
        claim = self.claim()
        expense(claim, "hotel-paris", date(2026, 11, 23), "900")  # 900 of 1,050
        self.assertEqual(rules.budget(claim)[0].state, "near")

    def test_limits_come_from_the_database(self):
        Envelope.objects.filter(code="visa").update(cap=Decimal("100"))
        claim = self.claim()
        expense(claim, "visa", date(2026, 11, 1), "80")
        totals = rules.totals(claim)
        self.assertEqual((totals.invoice2, totals.over), (Decimal("80.00"), Decimal("0.00")))


class CountedAmounts(TestCase):
    def setUp(self):
        claim = Claim.objects.create(professor=professor(), title="Visit", origin=Claim.EUROPE,
                                     first_day=date(2026, 11, 23), last_day=date(2026, 11, 27))
        self.item = expense(claim, "meal-paris", date(2026, 11, 24), "80")

    def test_each_decision(self):
        self.assertEqual(rules.counted_amount(self.item), Decimal("80"))
        self.item.decision, self.item.accepted_amount = Expense.PARTIAL, Decimal("40")
        self.assertEqual(rules.counted_amount(self.item), Decimal("40"))
        self.item.decision = Expense.REJECTED
        self.assertEqual(rules.counted_amount(self.item), Decimal("0"))
        self.item.decision, self.item.accepted_amount = Expense.ACCEPTED, Decimal("80")
        self.assertEqual(rules.counted_amount(self.item), Decimal("80"))


class Alerts(TestCase):
    def setUp(self):
        self.owner = professor()
        self.claim = Claim.objects.create(professor=self.owner, title="Visit", origin=Claim.EUROPE,
                                          first_day=date(2026, 11, 23), last_day=date(2026, 11, 27))

    def texts(self, item):
        return " | ".join(alert.text for alert in rules.alerts_for(item))

    def test_what_the_receipt_says(self):
        item = expense(self.claim, "meal-paris", date(2026, 11, 24), "85",
                       ocr={"total": "80.00", "currency": "EUR", "itemized": False, "people": 2})
        text = self.texts(item)
        self.assertIn("The receipt reads 80.00 €, but 85.00 € was entered", text)
        self.assertIn("Card slip only", text)
        self.assertIn("Bill for 2 people", text)

    def test_other_currency_and_dates(self):
        item = expense(self.claim, "plane-eu", date(2026, 10, 1), "860", ocr={"total": "1385.40", "currency": "CAD"})
        text = self.texts(item)
        self.assertIn("Receipt in CAD", text)
        self.assertIn("Outside the visit", text)
        self.assertNotIn("The receipt reads", text)

    def test_the_same_receipt_twice(self):
        first = expense(self.claim, "meal-paris", date(2026, 11, 24), "20")
        first.receipt_sha256 = "a" * 64
        first.save()
        other = Claim.objects.create(professor=self.owner, title="Other", origin=Claim.EUROPE,
                                     first_day=date(2026, 11, 23), last_day=date(2026, 11, 27))
        second = expense(other, "meal-paris", date(2026, 11, 24), "20")
        second.receipt_sha256 = "a" * 64
        second.save()
        self.assertIn(f"already in claim #{self.claim.pk}", self.texts(second))


class SuggestedCategory(TestCase):
    def setUp(self):
        self.claim = Claim(origin=Claim.EUROPE)

    def test_from_what_was_read(self):
        cases = [
            ({"kind": "plane"}, "plane-eu"),
            ({"kind": "train", "route": "Lille Flandres to Paris Nord"}, "train-campuses"),
            ({"kind": "train", "route": "Brussels to Lille"}, "train-eu"),
            ({"kind": "hotel", "city": "Puteaux"}, "hotel-paris"),
            ({"kind": "meal", "city": "Lille"}, "meal-lille"),
            ({"kind": "public_transport", "city": "La Défense"}, "transport-paris"),
            ({"kind": "visa"}, "visa"),
            ({"kind": "meal", "city": "Berlin"}, None),
            ({"kind": "other"}, None),
        ]
        for reading, expected in cases:
            with self.subTest(reading=reading):
                self.assertEqual(rules.suggest_category(reading, self.claim), expected)
        self.claim.origin = Claim.OVERSEAS
        self.assertEqual(rules.suggest_category({"kind": "plane"}, self.claim), "plane-non-eu")
