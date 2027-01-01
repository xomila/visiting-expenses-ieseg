"""
The FAO desk: the review queue, one claim with its receipts, decisions, the GO,
the export and the receipts' retention. Every page is locked by @fao_required.
"""
from django.conf import settings
from django.contrib import messages
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import rules
from .models import Claim, Expense
from .roles import fao_required
from .views import not_built

QUEUES = [
    (Claim.SUBMITTED, "To review"),
    (Claim.CHANGES, "Waiting for the professor"),
    (Claim.APPROVED, "Approved"),
    (Claim.INVOICED, "Invoiced"),
    (Claim.PAID, "Reimbursed"),
    ("all", "All"),
]


@fao_required
def queue(request):
    status = request.GET.get("status", Claim.SUBMITTED)
    search = request.GET.get("q", "").strip()
    claims = Claim.objects.exclude(status=Claim.DRAFT).select_related("professor")
    if status != "all":
        claims = claims.filter(status=status)
    if search:
        claims = claims.filter(Q(professor__last_name__icontains=search) | Q(professor__first_name__icontains=search)
                               | Q(professor__username__icontains=search) | Q(title__icontains=search))
    claims = claims.annotate(expense_count=Count("expenses")).order_by("submitted_at", "pk")
    rows = []
    for claim in claims:
        summary = rules.totals(claim)
        rows.append((claim, summary, len(rules.claim_alerts(claim, summary.lines))))
    counts = dict(Claim.objects.exclude(status=Claim.DRAFT).values_list("status")
                  .annotate(n=Count("id")).values_list("status", "n"))
    return render(request, "fao/queue.html", {
        "rows": rows, "status": status, "queues": QUEUES, "counts": counts, "search": search,
        "drafts": Claim.objects.filter(status=Claim.DRAFT).count(),
    })


@fao_required
def review(request, pk):
    """MISSION 4: one claim, its receipts, the FAO's decisions and answer."""
    claim = get_object_or_404(Claim.objects.select_related("professor"), pk=pk)
    return not_built(request, 4, f"Review claim #{claim.pk}", [
        "Shows the professor, the visit and the status, then every expense with its receipt "
        "(a thumbnail that opens /receipts/<id>/), its budget line and its alerts (rules.alerts_for).",
        "For each expense, a decision form (forms.DecisionForm): accepted, partly accepted with an "
        "amount, or not reimbursed, with a reason the professor will read; optionally another budget line.",
        "The budget lines with their limits and the two invoices (rules.totals), and the alerts "
        "of lines above their limit (rules.claim_alerts).",
        "The answer: send back for changes with a message, or approve (the GO), with "
        "workflow.move(); after the GO, mark it reimbursed.",
        "The history of the claim (claim.events).",
    ], test="claims.tests.test_workflow", back="/fao/")


@fao_required
@require_POST
def decide(request, pk, eid):
    """MISSION 4: save the FAO's decision on one expense."""
    messages.info(request, "Decisions are not built yet (mission 4).")
    return redirect("review", pk=pk)


@fao_required
@require_POST
def move(request, pk):
    """MISSION 4: changes, approve or paid, with workflow.move()."""
    messages.info(request, "The FAO's answer is not built yet (mission 4).")
    return redirect("review", pk=pk)


@fao_required
def export(request):
    """MISSION 5: an Excel file of the expenses, with filters."""
    return not_built(request, 5, "Export to Excel", [
        "A form with filters (forms.ExportForm): dates, professor, claim status, budget line.",
        "With ?download=1, an Excel file (openpyxl): one row per expense of the claims sent to the "
        "FAO (never the drafts), and one row per claim with its Invoice 1 and Invoice 2.",
    ], test="claims.tests.test_extraction", back="/fao/")


def expired_receipts():
    """MISSION 5: the expenses whose receipt is past the retention period (a queryset)."""
    return Expense.objects.none()  # TODO mission 5


def purge_receipts(user=None):
    """MISSION 5: delete the receipt files of claims reimbursed more than
    settings.RECEIPT_RETENTION_DAYS ago; keep amounts, decisions and history.
    Set expense.receipt_purged_at. Return how many files were deleted."""
    return 0  # TODO mission 5


@fao_required
def retention(request):
    """MISSION 5: how many receipts are kept, how many are past the retention period, a button."""
    return not_built(request, 5, "Receipts kept", [
        f"Says how long receipts are kept after reimbursement ({settings.RECEIPT_RETENTION_DAYS} days).",
        "Counts the receipts kept, those past the retention period, those already deleted.",
        "A button that deletes the expired files with purge_receipts() (amounts and decisions stay).",
    ], test="claims.tests.test_extraction", back="/fao/")


@fao_required
def outbox(request):
    """BONUS: the e-mails the app would send (OutboxEmail), newest first."""
    return not_built(request, "bonus", "Outbox", [
        "Lists the OutboxEmail rows: date, to, subject, body, link to the claim.",
        "notifications.claim_moved() writes them at each step of a claim.",
    ], back="/fao/")
