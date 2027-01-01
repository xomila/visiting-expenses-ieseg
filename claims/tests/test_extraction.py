"""
Mission 5: the FAO extracts its data, and receipts do not stay forever.
These tests check what the FAO needs, not how your pages look.
"""
import io
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from openpyxl import load_workbook

from claims import fao as desk_views
from claims import workflow
from claims.models import Claim, Expense

from .helpers import fao, fao_decisions, fao_example, professor


def all_cells(response):
    book = load_workbook(io.BytesIO(response.content))
    return " ".join(str(cell) for sheet in book.worksheets for row in sheet.iter_rows(values_only=True)
                    for cell in row if cell is not None)


class Export(TestCase):
    def setUp(self):
        self.owner, self.desk = professor("ingrid"), fao()
        self.claim, self.items = fao_example(self.owner)
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        self.client.force_login(self.desk)

    def test_the_export_page_opens(self):
        self.assertEqual(self.client.get("/fao/export/").status_code, 200)

    def test_an_excel_file_with_every_expense(self):
        response = self.client.get("/fao/export/", {"download": "1"})
        self.assertEqual(response.status_code, 200)
        self.assertIn("spreadsheetml", response["Content-Type"])
        cells = all_cells(response)
        for item in self.items.values():
            self.assertIn(item.vendor, cells)

    def test_filters_by_date(self):
        response = self.client.get("/fao/export/", {"download": "1", "date_from": "2030-01-01"})
        self.assertNotIn("La Guinguette", all_cells(response))

    def test_drafts_stay_private(self):
        draft, _ = fao_example(professor("daniel"))
        draft.expenses.update(vendor="Draft vendor")
        self.assertNotIn("Draft vendor", all_cells(self.client.get("/fao/export/", {"download": "1"})))

    def test_professors_cannot_export(self):
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get("/fao/export/", {"download": "1"}).status_code, 403)


class Retention(TestCase):
    def setUp(self):
        self.owner, self.desk = professor("ingrid"), fao()
        self.claim, self.items = fao_example(self.owner)
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        fao_decisions(self.items)
        workflow.move(self.claim, Claim.APPROVED, self.desk)
        workflow.move(self.claim, Claim.PAID, self.desk)

    def test_nothing_goes_before_the_end_of_the_retention_period(self):
        self.assertEqual(desk_views.purge_receipts(), 0)
        self.assertTrue(all(item.has_receipt for item in self.claim.expenses.all()))

    def test_files_go_amounts_stay(self):
        Claim.objects.filter(pk=self.claim.pk).update(
            paid_at=timezone.now() - timedelta(days=settings.RECEIPT_RETENTION_DAYS + 1))
        out = io.StringIO()
        call_command("purge_receipts", stdout=out)
        self.assertIn("6 receipt file(s) deleted", out.getvalue())
        dinner = Expense.objects.get(pk=self.items["dinner"].pk)
        self.assertFalse(dinner.has_receipt)
        self.assertEqual(dinner.accepted_amount, Decimal("40.00"))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(f"/receipts/{dinner.pk}/").status_code, 404)
        self.assertEqual(desk_views.purge_receipts(), 0)  # twice is harmless

    def test_unpaid_claims_keep_their_receipts(self):
        other, _ = fao_example(professor("daniel"))
        Claim.objects.filter(pk=self.claim.pk).update(
            paid_at=timezone.now() - timedelta(days=settings.RECEIPT_RETENTION_DAYS + 1))
        desk_views.purge_receipts()
        self.assertTrue(all(item.has_receipt for item in other.expenses.all()))
