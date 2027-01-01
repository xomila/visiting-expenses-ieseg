"""
python manage.py seed_demo --password "A-good-password-2026"

Creates three fictional demo accounts and their claims, with the sample receipts
of samples/receipts. Run it again to start the demo over (it deletes the demo
accounts' claims first). It never touches anybody else's data.

- fao.demo  (Camille Durand, FAO)
- isolberg  (Ingrid Solberg, professor from Oslo): the FAO's Excel example, submitted
- dokafor   (Daniel Okafor, professor from Montréal): a claim in progress, with traps
"""
import json
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group, User
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand
from django.utils import timezone

from claims import files, ocr, rules, workflow
from claims.models import Category, Claim, Expense
from claims.roles import FAO, PROFESSORS

SAMPLES = Path(settings.BASE_DIR) / "samples" / "receipts"


class Command(BaseCommand):
    help = "Creates fictional demo accounts and claims. Run it again to start the demo over."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Password of the three demo accounts.")

    def handle(self, *args, **options):
        password = options["password"]
        readings = json.loads((SAMPLES / "readings.json").read_text(encoding="utf-8"))
        fao = account("fao.demo", "Camille", "Durand", FAO, password)
        ingrid = account("isolberg", "Ingrid", "Solberg", PROFESSORS, password)
        daniel = account("dokafor", "Daniel", "Okafor", PROFESSORS, password)
        for professor in (ingrid, daniel):
            for claim in Claim.objects.filter(professor=professor):
                for expense in claim.expenses.all():
                    if expense.receipt:
                        expense.receipt.delete(save=False)
                claim.delete()

        # 1. The FAO's Excel example, ready to review
        lille = Claim.objects.create(professor=ingrid, title="Teaching week, Lille, 2 to 6 November 2026",
                                     origin=Claim.EUROPE, first_day=date(2026, 11, 2), last_day=date(2026, 11, 6))
        workflow.log(lille, ingrid, "created")
        for name, category, note in [
                ("01_flight_aeronord_oslo_lille.pdf", "plane-eu", "Return trip Oslo, Lille, Paris, Oslo"),
                ("02_hotel_beffroi_lille.pdf", "hotel-lille", ""),
                ("03_supermarket_lunch_lille.jpg", "meal-lille", ""),
                ("04_restaurant_dinner_lille.jpg", "meal-lille", "Dinner with a colleague"),
                ("05_card_slip_cafe.jpg", "meal-lille", "Lunch between two classes"),
                ("06_train_lille_paris.pdf", "train-campuses", "To fly home from Paris")]:
            add(lille, name, readings[name], category, note=note)
        moved = self.move(lille, Claim.SUBMITTED, ingrid)

        # 2. A claim in progress, with the traps the FAO meets
        paris = Claim.objects.create(professor=daniel, title="Teaching week, Paris, 23 to 27 November 2026",
                                     origin=Claim.OVERSEAS, first_day=date(2026, 11, 23), last_day=date(2026, 11, 27))
        workflow.log(paris, daniel, "created")
        add(paris, "07_flight_mapleair_montreal_paris.pdf", readings["07_flight_mapleair_montreal_paris.pdf"],
            "plane-non-eu", amount="860.00", note="Paid in Canadian dollars: 860.00 € on my bank statement")
        add(paris, "08_hotel_arche_defense_paris.pdf", readings["08_hotel_arche_defense_paris.pdf"], "hotel-paris")
        add(paris, "09_metro_paris.png", readings["09_metro_paris.png"], "transport-paris")
        add(paris, "10_weekend_brunch_paris.jpg", readings["10_weekend_brunch_paris.jpg"], "meal-paris")
        add(paris, "11_visa_fee_receipt.pdf", readings["11_visa_fee_receipt.pdf"], "visa")

        # 3. An old claim, reimbursed four months ago: its receipt is past the retention period
        june = Claim.objects.create(professor=ingrid, title="Teaching week, Paris, 8 to 12 June 2026",
                                    origin=Claim.EUROPE, first_day=date(2026, 6, 8), last_day=date(2026, 6, 12))
        expense = add(june, "12_metro_paris_june.png", readings["12_metro_paris_june.png"], "transport-paris")
        if moved and self.move(june, Claim.SUBMITTED, ingrid):
            expense.decision, expense.accepted_amount = Expense.ACCEPTED, expense.amount
            expense.save()
            for status, who in [(Claim.APPROVED, fao), (Claim.INVOICED, ingrid), (Claim.PAID, fao)]:
                self.move(june, status, who)
            long_ago = timezone.now() - timedelta(days=settings.RECEIPT_RETENTION_DAYS + 30)
            Claim.objects.filter(pk=june.pk).update(paid_at=long_ago, approved_at=long_ago, submitted_at=long_ago)
            june.events.update(at=long_ago)

        self.stdout.write(self.style.SUCCESS(
            "Demo ready: fao.demo (FAO), isolberg and dokafor (professors), with the password you chose."))
        if not moved:
            self.stdout.write("The claims stay in progress until the journey (workflow.py, mission 4) is built.")

    def move(self, claim, status, user):
        """Move a claim, or say why not (for instance while workflow.py is not built yet)."""
        try:
            workflow.move(claim, status, user)
            return True
        except workflow.WorkflowError as error:
            self.stdout.write(f"Claim #{claim.pk} stays {claim.get_status_display().lower()}: {error}")
            return False


def account(username, first, last, group, password):
    user, _ = User.objects.get_or_create(username=username)
    user.first_name, user.last_name = first, last
    user.email = f"{first}.{last}@example.org".lower()
    user.is_superuser = False
    user.set_password(password)
    user.save()
    user.groups.set([Group.objects.get(name=group)])
    user.refresh_from_db()
    return user


def add(claim, name, expected, category, amount=None, note=""):
    """An expense as if the professor had uploaded the sample, the AI had read it,
    and the professor had checked it."""
    data = (SAMPLES / name).read_bytes()
    prepared = files.prepare(SimpleUploadedFile(name, data))
    reading = ocr.parse(json.dumps(expected))
    reading.model, reading.seconds = "sample reading (no API call)", 0.0
    expense = Expense(claim=claim, receipt_original_name=name, receipt_sha256=prepared.sha256,
                      ocr=reading.as_json(), note=note, checked=True, vendor=reading.vendor, date=reading.date,
                      amount=Decimal(amount) if amount else reading.total,
                      category=Category.objects.get(code=category))
    expense.receipt.save(f"receipt{prepared.extension}", ContentFile(prepared.data), save=False)
    rules.assign_envelope(expense)
    expense.save()
    return expense
