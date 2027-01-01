"""The given blocks: receipt files (claims/files.py), the reading (claims/ocr.py), the database file store.
They pass from the first day: if one fails on your laptop, the installation has a problem."""
import io
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest import mock

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.files.storage import storages
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, TestCase, override_settings
from PIL import Image

from claims import files, ocr

SAMPLES = Path(settings.BASE_DIR) / "samples" / "receipts"


def upload(name):
    return SimpleUploadedFile(name, (SAMPLES / name).read_bytes())


class PreparingFiles(SimpleTestCase):
    def test_a_phone_photo_becomes_a_reasonable_jpeg(self):
        big = Image.new("RGB", (4000, 3000), "white")
        raw = io.BytesIO()
        big.save(raw, "PNG")
        prepared = files.prepare(SimpleUploadedFile("photo.PNG", raw.getvalue()))
        self.assertEqual(prepared.extension, ".jpg")
        self.assertEqual(max(Image.open(io.BytesIO(prepared.data)).size), 2000)
        self.assertEqual(len(prepared.sha256), 64)

    def test_pdfs_are_kept_and_their_first_page_can_be_read(self):
        prepared = files.prepare(upload("06_train_lille_paris.pdf"))
        self.assertEqual(prepared.extension, ".pdf")
        picture = files.picture_for_reading(prepared.data, ".pdf")
        self.assertLessEqual(max(Image.open(io.BytesIO(picture)).size), 1600)

    def test_what_is_refused(self):
        cases = [
            (SimpleUploadedFile("notes.docx", b"PK..."), "Please upload a photo or a PDF"),
            (SimpleUploadedFile("fake.pdf", b"hello"), "not a real PDF"),
            (SimpleUploadedFile("broken.pdf", b"%PDF-1.4 broken"), "cannot be opened"),
            (SimpleUploadedFile("fake.jpg", b"not an image"), "not a picture"),
            (SimpleUploadedFile("empty.jpg", b""), "empty"),
        ]
        for uploaded, message in cases:
            with self.subTest(name=uploaded.name), self.assertRaisesMessage(files.ReceiptError, message):
                files.prepare(uploaded)

    @override_settings(RECEIPT_MAX_MB=0)
    def test_too_big(self):
        with self.assertRaisesMessage(files.ReceiptError, "larger than"):
            files.prepare(upload("03_supermarket_lunch_lille.jpg"))


class DatabaseStorage(TestCase):
    def test_save_open_delete(self):
        storage = storages["receipts"]
        self.assertEqual(type(storage).__name__, "DatabaseStorage")
        name = storage.save("receipts/test.jpg", ContentFile(b"abc"))
        self.assertTrue(storage.exists(name))
        self.assertEqual(storage.size(name), 3)
        with storage.open(name) as handle:
            self.assertEqual(handle.read(), b"abc")
        second = storage.save("receipts/test.jpg", ContentFile(b"xyz"))
        self.assertNotEqual(name, second)  # never overwrites
        storage.delete(name)
        self.assertFalse(storage.exists(name))
        with self.assertRaises(NotImplementedError):
            storage.url(second)


class ReadingAnswers(SimpleTestCase):
    def test_a_clean_answer(self):
        reading = ocr.parse('{"vendor": "Le Comptoir", "date": "2026-11-03", "total": 80, "currency": "EUR",'
                            ' "kind": "meal", "city": "Lille", "itemized": true, "people": 2}')
        self.assertTrue(reading.ok)
        self.assertEqual((reading.vendor, reading.date, reading.total, reading.kind, reading.people),
                         ("Le Comptoir", date(2026, 11, 3), Decimal("80.00"), "meal", 2))
        self.assertEqual(reading.problems, [])

    def test_european_formats_and_code_fences(self):
        reading = ocr.parse('```json\n{"vendor": "Hôtel", "date": "02/11/2026", "total": "1 385,40",'
                            ' "currency": "€", "kind": "Hotel"}\n```')
        self.assertEqual(reading.date, date(2026, 11, 2))  # day first, as in Europe
        self.assertEqual(reading.total, Decimal("1385.40"))
        self.assertEqual(reading.currency, "EUR")
        self.assertEqual(reading.kind, "hotel")

    def test_amount_formats(self):
        for text, expected in [("80,50", "80.50"), ("1,385.40", "1385.40"), ("1.385,40", "1385.40"),
                               ("EUR 450.00", "450.00"), (12, "12.00"), ("1,385", "1385.00")]:
            with self.subTest(text=text):
                self.assertEqual(ocr.to_amount(text), Decimal(expected))
        self.assertIsNone(ocr.to_amount("free"))
        self.assertIsNone(ocr.to_amount(True))

    def test_python_checks_what_the_ai_read(self):
        reading = ocr.parse('{"vendor": "", "date": "2099-01-01", "total": -3}')
        self.assertIn("No vendor was read.", reading.problems)
        self.assertIn("The date read is in the future.", reading.problems)
        self.assertIn("The total read looks wrong.", reading.problems)

    def test_answers_that_are_not_json(self):
        self.assertFalse(ocr.parse("Sorry, I cannot read this").ok)
        self.assertFalse(ocr.parse("[1, 2]").ok)

    def test_as_json_for_the_database(self):
        data = ocr.parse('{"vendor": "A", "date": "2026-11-03", "total": 12.5}').as_json()
        self.assertEqual((data["date"], data["total"], data["currency"]), ("2026-11-03", "12.50", "EUR"))


class CallingGroq(SimpleTestCase):
    @override_settings(GROQ_API_KEY="")
    def test_no_key_no_crash(self):
        reading = ocr.read_receipt(b"whatever", ".jpg")
        self.assertFalse(reading.ok)
        self.assertIn("not set up", reading.message)

    @override_settings(GROQ_API_KEY="gsk_test")
    def test_a_good_call(self):
        prepared = files.prepare(upload("04_restaurant_dinner_lille.jpg"))
        answer = '{"vendor": "Le Comptoir du Vieux-Lille", "date": "2026-11-03", "total": 80, "people": 2}'
        with mock.patch.object(ocr, "ask_model", return_value=answer) as ask:
            reading = ocr.read_receipt(prepared.data, prepared.extension)
        self.assertTrue(reading.ok)
        self.assertEqual(reading.total, Decimal("80.00"))
        sent = ask.call_args.args[0]
        self.assertTrue(sent.startswith(b"\xff\xd8"))  # the model receives a JPEG

    @override_settings(GROQ_API_KEY="gsk_test")
    def test_failures_become_sentences(self):
        class RateLimitError(Exception):
            status_code = 429
            response = mock.Mock(headers={"retry-after": "12"})

        class AuthenticationError(Exception):
            status_code = 401

        prepared = files.prepare(upload("03_supermarket_lunch_lille.jpg"))
        for error, words in [(RateLimitError(), "try again in about 12 seconds"),
                             (AuthenticationError(), "not valid"), (RuntimeError(), "could not be read")]:
            with self.subTest(error=type(error).__name__), mock.patch.object(ocr, "ask_model", side_effect=error), \
                    self.assertLogs("claims", "WARNING"):
                reading = ocr.read_receipt(prepared.data, prepared.extension)
                self.assertFalse(reading.ok)
                self.assertIn(words, reading.message)

    @override_settings(GROQ_API_KEY="gsk_test", GROQ_BASE_URL="http://127.0.0.1:9/")
    def test_no_network(self):
        prepared = files.prepare(upload("03_supermarket_lunch_lille.jpg"))
        with self.assertLogs("claims", "WARNING"):
            reading = ocr.read_receipt(prepared.data, prepared.extension)
        self.assertFalse(reading.ok)
        self.assertIn("did not answer", reading.message)
