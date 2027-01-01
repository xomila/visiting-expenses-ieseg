"""python manage.py check_storage: can the app save, read and delete a receipt file?"""
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Saves, reads back and deletes a small file where receipts are kept."

    def handle(self, *args, **options):
        storage = storages["receipts"]
        self.stdout.write(f"Receipts are kept in: {settings.RECEIPTS_STORAGE} ({type(storage).__name__})")
        try:
            name = storage.save("receipts/check-storage.txt", ContentFile(b"IESEG storage check"))
            with storage.open(name, "rb") as handle:
                back = handle.read()
            storage.delete(name)
        except Exception as error:  # the message tells what to fix: keys, bucket, region
            self.stdout.write(self.style.ERROR(f"It failed: {error}"))
            raise SystemExit(1)
        if back != b"IESEG storage check":
            self.stdout.write(self.style.ERROR("The file came back different."))
            raise SystemExit(1)
        self.stdout.write(self.style.SUCCESS("Saved, read back and deleted: receipts storage works."))
