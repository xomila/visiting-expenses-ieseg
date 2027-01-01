"""python manage.py check_ocr [a receipt file]: is the Groq key working? Reads one receipt."""
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management.base import BaseCommand

from claims import files, ocr


class Command(BaseCommand):
    help = "Reads one receipt with the Groq model, to check GROQ_API_KEY."

    def add_arguments(self, parser):
        parser.add_argument("path", nargs="?",
                            default=str(Path(settings.BASE_DIR) / "samples/receipts/03_supermarket_lunch_lille.jpg"))

    def handle(self, *args, **options):
        path = Path(options["path"])
        prepared = files.prepare(SimpleUploadedFile(path.name, path.read_bytes()))
        self.stdout.write(f"Reading {path.name} with {settings.GROQ_MODEL}...")
        reading = ocr.read_receipt(prepared.data, prepared.extension)
        if not reading.ok:
            self.stdout.write(self.style.ERROR(reading.message))
            return
        for key in ("vendor", "date", "total", "currency", "kind", "city", "route", "itemized", "people"):
            self.stdout.write(f"  {key:9s} {getattr(reading, key)}")
        for problem in reading.problems:
            self.stdout.write(self.style.WARNING(f"  check: {problem}"))
        self.stdout.write(self.style.SUCCESS(f"Read in {reading.seconds} s. The key works."))
