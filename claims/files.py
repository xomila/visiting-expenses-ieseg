"""
BLOCK: receipt files, from the upload to the screen.

- prepare(): checks an upload (type, size, really an image or a PDF), turns photos
  into reasonable JPEGs (rotated the right way, at most 2000 pixels), keeps PDFs.
- picture_for_reading(): the picture the AI reads, at most 1600 pixels; for a PDF,
  its first page.
- show_receipt(): the page that shows a receipt, only to its professor and the FAO.
"""
import hashlib
import io
import threading
from dataclasses import dataclass
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404
from django.views.decorators.clickjacking import xframe_options_sameorigin
from PIL import Image, ImageOps, UnidentifiedImageError

from .models import Expense
from .roles import is_fao

IMAGE_TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
ACCEPTED = ", ".join(sorted(set(ext.upper().lstrip(".") for ext in IMAGE_TYPES) | {"PDF"}))


class ReceiptError(Exception):
    """An upload we cannot accept, with a message for people."""


@dataclass
class Prepared:
    data: bytes
    extension: str      # .jpg or .pdf
    sha256: str         # the receipt's fingerprint, to spot the same receipt twice
    original_name: str


def prepare(upload):
    """Check an uploaded file and return a Prepared receipt, or raise ReceiptError."""
    name = Path(upload.name or "receipt").name
    extension = Path(name).suffix.lower()
    if extension not in IMAGE_TYPES and extension != ".pdf":
        raise ReceiptError(f"Please upload a photo or a PDF ({ACCEPTED}).")
    if upload.size > settings.RECEIPT_MAX_MB * 1024 * 1024:
        raise ReceiptError(f"This file is larger than {settings.RECEIPT_MAX_MB} MB.")
    raw = upload.read()
    if not raw:
        raise ReceiptError("This file is empty.")
    sha256 = hashlib.sha256(raw).hexdigest()

    if extension == ".pdf":
        if not raw.startswith(b"%PDF"):
            raise ReceiptError("This file is not a real PDF.")
        pdf_first_page(raw)  # raises ReceiptError if it cannot be opened
        return Prepared(raw, ".pdf", sha256, name)

    try:
        image = Image.open(io.BytesIO(raw))
        image.load()
    except (UnidentifiedImageError, OSError):
        raise ReceiptError("This file is not a picture we can open.")
    return Prepared(to_jpeg(image, 2000), ".jpg", sha256, name)


def to_jpeg(image, longest_side, quality=85):
    image = ImageOps.exif_transpose(image)  # phones store photos sideways
    if image.mode not in ("RGB", "L"):
        background = Image.new("RGB", image.size, "white")  # transparent PNGs get a white page
        rgba = image.convert("RGBA")
        background.paste(rgba, mask=rgba.split()[-1])
        image = background
    image.thumbnail((longest_side, longest_side))
    out = io.BytesIO()
    image.convert("RGB").save(out, "JPEG", quality=quality, optimize=True)
    return out.getvalue()


PDFIUM_LOCK = threading.Lock()  # PDFium crashes if two requests use it at the same time


def pdf_first_page(data, scale=2.0):
    """The first page of a PDF, as a picture (pypdfium2)."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        raise ReceiptError("PDF receipts need the pypdfium2 package: upload a photo instead.")
    with PDFIUM_LOCK:
        try:
            pdf = pdfium.PdfDocument(data)
        except Exception:
            raise ReceiptError("This PDF cannot be opened (damaged, or protected by a password).")
        try:
            if len(pdf) == 0:
                raise ReceiptError("This PDF has no pages.")
            page = pdf[0]
            bitmap = page.render(scale=scale)
            image = bitmap.to_pil().copy()  # our own copy, before PDFium frees its memory
            bitmap.close()
            page.close()
            return image
        finally:
            pdf.close()


def picture_for_reading(data, extension):
    """What the AI reads: a JPEG of at most 1600 pixels."""
    image = pdf_first_page(data) if extension == ".pdf" else Image.open(io.BytesIO(data))
    return to_jpeg(image, 1600)


def can_see(user, expense):
    return is_fao(user) or expense.claim.professor_id == user.pk


@login_required
@xframe_options_sameorigin
def show_receipt(request, eid):
    """THE LOCK for receipts: its professor and the FAO, nobody else."""
    expense = get_object_or_404(Expense.objects.select_related("claim"), pk=eid)
    if not can_see(request.user, expense):
        raise Http404  # not even "it exists"
    if not expense.has_receipt:
        raise Http404("No receipt kept for this expense.")
    try:
        handle = expense.receipt.open("rb")
    except FileNotFoundError:
        raise Http404("The receipt file is missing.")
    content_type = "application/pdf" if expense.is_pdf else "image/jpeg"
    if expense.is_pdf and request.GET.get("as") == "picture":  # thumbnails: the first page
        with handle:
            picture = to_jpeg(pdf_first_page(handle.read(), scale=1.5), 1400)
        handle, content_type = io.BytesIO(picture), "image/jpeg"
    response = FileResponse(handle, content_type=content_type)
    response["Content-Disposition"] = f'inline; filename="receipt-{expense.pk}{Path(expense.receipt.name).suffix}"'
    response["Cache-Control"] = "private, max-age=300"
    response["X-Content-Type-Options"] = "nosniff"
    return response

