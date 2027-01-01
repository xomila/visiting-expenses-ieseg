"""
The tables of the expense-claims app. Django creates them for you:
python manage.py migrate

Words used everywhere in the app:
- a claim (N2F says "note de frais") gathers the expenses of ONE teaching visit;
- an expense is one receipt: a train ticket, a hotel bill, a lunch;
- a category says what the expense is (Hotel Lille, Plane EU...), from the FAO's list;
- an envelope is a budget line of the FAO's Excel template (Week in Lille, Weekend...),
  with its cap; the rules (rules.py) decide which envelope each expense counts in.
"""
import uuid
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User, UserManager
from django.core.files.storage import storages
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


def receipts_storage():
    """Where receipt files go: the database, Supabase Storage or a laptop folder (settings.py)."""
    return storages["receipts"]


def receipt_path(expense, filename):
    """A random name: no professor's name or vendor in file names."""
    ext = Path(filename).suffix.lower() or ".bin"
    return f"receipts/{uuid.uuid4().hex}{ext}"


class Envelope(models.Model):
    """A budget line, one column of the FAO's Excel template."""

    INVOICES = [(1, "Invoice 1 (travel)"), (2, "Invoice 2 (stay)")]

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    invoice = models.PositiveSmallIntegerField(choices=INVOICES)
    cap = models.DecimalField(
        "limit (€)", max_digits=9, decimal_places=2, null=True, blank=True,
        validators=[MinValueValidator(Decimal("0"))],
        help_text="Leave empty for no limit.",
    )
    order = models.PositiveSmallIntegerField(default=0)
    explanation = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "budget line"

    def __str__(self):
        return self.name


class Category(models.Model):
    """What an expense is, from the FAO's list (Hotel Lille, Plane EU...)."""

    TRAVEL, STAY, COMMUTING, VISA = "travel", "stay", "commuting", "visa"
    KINDS = [
        (TRAVEL, "Travel to and from home"),
        (STAY, "Stay on campus (hotel, meals, local transport)"),
        (COMMUTING, "Train between IÉSEG campuses"),
        (VISA, "Visa"),
    ]
    CAMPUSES = [("lille", "Lille"), ("paris", "Paris")]

    code = models.SlugField(unique=True)
    name = models.CharField(max_length=60)
    kind = models.CharField(max_length=10, choices=KINDS)
    campus = models.CharField(max_length=10, choices=CAMPUSES, blank=True)
    icon = models.CharField(max_length=4, blank=True)  # an emoji shown on the tiles
    active = models.BooleanField(default=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.name


class Claim(models.Model):
    """One teaching visit, and all its expenses."""

    DRAFT, SUBMITTED, CHANGES, APPROVED, INVOICED, PAID = (
        "draft", "submitted", "changes", "approved", "invoiced", "paid")
    STATUSES = [
        (DRAFT, "In progress"),
        (SUBMITTED, "Under review"),
        (CHANGES, "Changes requested"),
        (APPROVED, "Approved"),
        (INVOICED, "Invoiced"),
        (PAID, "Reimbursed"),
    ]
    EUROPE, OVERSEAS = "europe", "overseas"
    ORIGINS = [(EUROPE, "From Europe"), (OVERSEAS, "From outside Europe")]

    professor = models.ForeignKey(User, on_delete=models.PROTECT, related_name="claims")
    title = models.CharField(max_length=120)
    origin = models.CharField("travelling from", max_length=10, choices=ORIGINS, default=EUROPE)
    first_day = models.DateField("first day of the visit")
    last_day = models.DateField("last day of the visit")
    status = models.CharField(max_length=10, choices=STATUSES, default=DRAFT)
    fao_message = models.TextField(blank=True)  # the FAO's last request for changes
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True,
                                    related_name="reviewed_claims")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    submitted_at = models.DateTimeField(null=True, blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        permissions = [("review_claim", "Can review claims (FAO)")]
        constraints = [
            models.CheckConstraint(condition=Q(last_day__gte=models.F("first_day")),
                                   name="visit_ends_after_it_starts"),
        ]

    def __str__(self):
        return f"#{self.pk} {self.title}"

    @property
    def editable(self):
        """The professor can add, change or delete expenses only in these two statuses."""
        return self.status in (self.DRAFT, self.CHANGES)


class Expense(models.Model):
    """One receipt of a claim."""

    PENDING, ACCEPTED, PARTIAL, REJECTED = "pending", "accepted", "partial", "rejected"
    DECISIONS = [
        (PENDING, "Not reviewed yet"),
        (ACCEPTED, "Accepted"),
        (PARTIAL, "Partly accepted"),
        (REJECTED, "Not reimbursed"),
    ]

    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="expenses")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    vendor = models.CharField("vendor or description", max_length=120, blank=True)
    amount = models.DecimalField("amount paid (€)", max_digits=9, decimal_places=2, null=True, blank=True)
    note = models.CharField("note for the FAO", max_length=200, blank=True)
    checked = models.BooleanField(default=False)  # the professor saved the form after the reading

    receipt = models.FileField(upload_to=receipt_path, storage=receipts_storage, blank=True)
    receipt_original_name = models.CharField(max_length=200, blank=True)
    receipt_sha256 = models.CharField(max_length=64, blank=True, db_index=True)
    receipt_purged_at = models.DateTimeField(null=True, blank=True)
    ocr = models.JSONField(default=dict, blank=True)  # what the model read on the receipt

    envelope = models.ForeignKey(Envelope, on_delete=models.PROTECT, null=True, blank=True)
    envelope_set_by_fao = models.BooleanField(default=False)

    decision = models.CharField(max_length=10, choices=DECISIONS, default=PENDING)
    accepted_amount = models.DecimalField(max_digits=9, decimal_places=2, null=True, blank=True)
    decision_reason = models.CharField(max_length=200, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "created_at"]
        constraints = [
            models.CheckConstraint(condition=Q(amount__isnull=True) | Q(amount__gt=0),
                                   name="amount_is_positive"),
            models.CheckConstraint(
                condition=Q(accepted_amount__isnull=True) | Q(accepted_amount__gte=0),
                name="accepted_amount_not_negative"),
        ]

    def __str__(self):
        return f"{self.vendor or 'Receipt'} {self.amount or ''}"

    @property
    def has_receipt(self):
        return bool(self.receipt) and self.receipt_purged_at is None

    @property
    def is_pdf(self):
        return (self.receipt.name or "").lower().endswith(".pdf")


class ClaimEvent(models.Model):
    """The history of a claim: who did what, when. Nothing is ever deleted from it."""

    claim = models.ForeignKey(Claim, on_delete=models.CASCADE, related_name="events")
    at = models.DateTimeField(auto_now_add=True)
    by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    action = models.CharField(max_length=40)
    from_status = models.CharField(max_length=10, blank=True)
    to_status = models.CharField(max_length=10, blank=True)
    message = models.TextField(blank=True)

    class Meta:
        ordering = ["at", "pk"]

    def __str__(self):
        return f"{self.at:%d/%m/%Y %H:%M} {self.action}"


class OutboxEmail(models.Model):
    """An e-mail the app would send. Render's free plan blocks e-mail, so they wait here."""

    to = models.CharField(max_length=200)
    subject = models.CharField(max_length=200)
    body = models.TextField()
    claim = models.ForeignKey(Claim, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "outbox e-mail"

    def __str__(self):
        return f"{self.subject} to {self.to}"


class ProfessorManager(UserManager):
    def get_queryset(self):
        return super().get_queryset().filter(groups__name=settings_professors_group())


def settings_professors_group():
    from .roles import PROFESSORS

    return PROFESSORS


class Professor(User):
    """The same users table, seen through the Professors group only.

    The FAO creates professors here in the admin. It cannot see or change any
    other account, so it can never give itself more rights.
    """

    objects = ProfessorManager()

    class Meta:
        proxy = True
        verbose_name = "visiting professor"
