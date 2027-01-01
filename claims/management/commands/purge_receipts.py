"""python manage.py purge_receipts: deletes the receipt files past the retention period.
IÉSEG IT can run it every night; the FAO has the same button on its Receipts page."""
from django.conf import settings
from django.core.management.base import BaseCommand

from claims.fao import purge_receipts


class Command(BaseCommand):
    help = "Deletes receipt files of claims reimbursed more than RECEIPT_RETENTION_DAYS ago."

    def handle(self, *args, **options):
        count = purge_receipts()
        self.stdout.write(f"{count} receipt file(s) deleted (retention: {settings.RECEIPT_RETENTION_DAYS} days).")
