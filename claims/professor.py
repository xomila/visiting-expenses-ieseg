"""
The visiting professor's pages: my claims, a claim, adding a receipt.

Two locks on every page: @professor_required (who you are) and my_claim()
(the claim must be yours: changing the number in the address shows nothing).
"""
from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import rules, workflow
from .forms import ClaimForm
from .models import Claim, Expense
from .roles import professor_required
from .views import not_built


def my_claim(request, pk):
    """THE SECOND LOCK: a claim that belongs to the professor asking, or a 404."""
    return get_object_or_404(Claim, pk=pk, professor=request.user)


def not_editable(request, claim):
    """A way back to the claim, with a message, when the claim is with the FAO. Else None."""
    if claim.editable:
        return None
    messages.error(request, "This claim is with the FAO: it cannot be changed now.")
    return redirect("claim", pk=claim.pk)


@professor_required
def my_claims(request):
    claims = (Claim.objects.filter(professor=request.user)
              .annotate(expense_count=Count("expenses")).order_by("-created_at"))
    status = request.GET.get("status", "")
    if status in dict(Claim.STATUSES):
        claims = claims.filter(status=status)
    rows = [(claim, rules.totals(claim)) for claim in claims]
    counts = dict(Claim.objects.filter(professor=request.user).values_list("status")
                  .annotate(n=Count("id")).values_list("status", "n"))
    return render(request, "claims/my_claims.html", {
        "rows": rows, "status": status, "statuses": Claim.STATUSES, "counts": counts,
        "paid_total": sum((t.payable for c, t in rows if c.status == Claim.PAID), rules.ZERO),
    })


@professor_required
def new_claim(request):
    form = ClaimForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        claim = form.save(commit=False)
        claim.professor = request.user
        claim.save()
        workflow.log(claim, request.user, "created")
        messages.success(request, "Claim created. Now add your receipts, one by one.")
        return redirect("claim", pk=claim.pk)
    return render(request, "claims/claim_form.html", {"form": form, "claim": None})


@professor_required
def edit_claim(request, pk):
    claim = my_claim(request, pk)
    locked = not_editable(request, claim)
    if locked:
        return locked
    form = ClaimForm(request.POST or None, instance=claim)
    if request.method == "POST" and form.is_valid():
        claim = form.save()
        for expense in claim.expenses.all():  # the origin can change the travel line
            rules.assign_envelope(expense)
            expense.save(update_fields=["envelope"])
        messages.success(request, "Claim updated.")
        return redirect("claim", pk=claim.pk)
    return render(request, "claims/claim_form.html", {"form": form, "claim": claim})


@professor_required
@require_POST
def delete_claim(request, pk):
    claim = my_claim(request, pk)
    if claim.status != Claim.DRAFT:
        messages.error(request, "Only a claim still in progress can be deleted.")
        return redirect("claim", pk=claim.pk)
    for expense in claim.expenses.all():
        if expense.receipt:
            expense.receipt.delete(save=False)
    claim.delete()
    messages.success(request, "Claim deleted.")
    return redirect("my_claims")


@professor_required
def claim_detail(request, pk):
    claim = my_claim(request, pk)
    expenses = list(claim.expenses.select_related("category", "envelope"))
    summary = rules.totals(claim)
    return render(request, "claims/claim_detail.html", {
        "claim": claim,
        "expenses": [(expense, rules.alerts_for(expense)) for expense in expenses],
        "totals": summary,
        "claim_alerts": rules.claim_alerts(claim, summary.lines),
        "blocking": workflow.problems_before(claim, Claim.SUBMITTED) if claim.editable else [],
        "events": claim.events.select_related("by"),
    })


@professor_required
def add_expense(request, pk):
    """MISSION 2, step 1 of 2: upload the receipt, let the AI read it, then go to step 2."""
    claim = my_claim(request, pk)
    locked = not_editable(request, claim)
    if locked:
        return locked
    return not_built(request, 2, "Add a receipt", [
        "Shows a form with one file field: a photo or a PDF of the receipt (a drop zone is nicer).",
        "Checks the file with files.prepare(upload): it raises files.ReceiptError with a sentence for people.",
        "Asks the AI with ocr.read_receipt(prepared.data, prepared.extension): it never crashes.",
        "Creates the Expense of this claim with the receipt, its fingerprint (prepared.sha256) and "
        "reading.as_json() in expense.ocr, prefilled with what was read (vendor, date, the amount "
        "when the currency is EUR, the category from rules.suggest_category).",
        "Sends the professor to step 2, the expense page, to check what was read.",
    ], back=f"/claims/{claim.pk}/")


@professor_required
def edit_expense(request, pk, eid):
    """MISSION 2, step 2 of 2: the receipt on the left, what was read on the right. Save to confirm."""
    claim = my_claim(request, pk)
    expense = get_object_or_404(Expense, pk=eid, claim=claim)
    return not_built(request, 2, "Check the receipt", [
        f"Shows the receipt (its address is /receipts/{expense.pk}/, add ?as=picture for a PDF's first page).",
        "Shows what the AI read (expense.ocr) and the alerts (rules.alerts_for).",
        "A form with the category, the date, the vendor, the amount in euros and a note (forms.ExpenseForm).",
        "On save: expense.checked = True, rules.assign_envelope(expense), then back to the claim.",
        "While the claim is with the FAO, the form is read-only.",
    ], back=f"/claims/{claim.pk}/")


@professor_required
@require_POST
def delete_expense(request, pk, eid):
    claim = my_claim(request, pk)
    get_object_or_404(Expense, pk=eid, claim=claim)
    messages.info(request, "Deleting a receipt is not built yet (mission 2).")
    return redirect("claim", pk=claim.pk)


@professor_required
@require_POST
def submit_claim(request, pk):
    return move(request, my_claim(request, pk), Claim.SUBMITTED,
                "Sent to the FAO. You will see its answer here.")


@professor_required
@require_POST
def mark_invoiced(request, pk):
    return move(request, my_claim(request, pk), Claim.INVOICED,
                "Noted: your invoices are in Webaurion. The FAO will mark the claim as reimbursed.")


def move(request, claim, to_status, success):
    try:
        workflow.move(claim, to_status, request.user)
    except workflow.WorkflowError as error:
        for problem in error.problems:
            messages.error(request, problem)
    else:
        messages.success(request, success)
    return redirect("claim", pk=claim.pk)
