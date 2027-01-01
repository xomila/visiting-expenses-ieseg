"""
MISSION 4: the life of a claim, as in N2F. A CONTRACT: keep the names, build the inside.

    In progress  --professor submits-->  Under review
    Under review --FAO asks for changes (with a message)-->  Changes requested
    Changes requested  --professor resubmits-->  Under review
    Under review --FAO gives the GO-->  Approved
    Approved     --professor has invoiced in Webaurion-->  Invoiced
    Approved or Invoiced  --FAO marks it paid-->  Reimbursed

Any other move is refused, and so is a move by the wrong person: a professor moves only
their own claims, and only the FAO approves. Before a move:
- to Under review: at least one expense, and every expense has a receipt, a category, a
  date and an amount, and was checked by the professor (expense.checked);
- to Approved: every expense has a decision, and a partial decision has an amount.
Each move fills the right date (submitted_at, approved_at, paid_at), writes a ClaimEvent
in the history and, for the bonus, an e-mail in the Outbox (notifications.py).

    python manage.py test claims.tests.test_workflow
"""
from .models import Claim, ClaimEvent  # noqa: F401 (you will need them)

PROFESSOR, FAO = "professor", "fao"

# Which moves exist, and who makes them: (from status, to status) -> PROFESSOR or FAO
MOVES = {
    # TODO mission 4, for example: (Claim.DRAFT, Claim.SUBMITTED): PROFESSOR,
}


class WorkflowError(Exception):
    """A move that is not allowed. error.problems is the list of sentences people read."""

    def __init__(self, problems):
        self.problems = problems if isinstance(problems, list) else [problems]
        super().__init__("; ".join(self.problems))


def problems_before(claim, to_status):
    """The list of sentences that block this move (empty list: go). The tests expect, for
    example, "Add at least one expense.", "Expense 2 needs a receipt.",
    "Expense 1: check what was read, then save." and "6 expense(s) not reviewed yet."."""
    return ["Sending claims to the FAO is not built yet (mission 4)."]  # TODO mission 4


def move(claim, to_status, user, message=""):
    """Move the claim to to_status, or raise WorkflowError with the reasons."""
    raise WorkflowError("The journey of a claim is not built yet (mission 4).")  # TODO mission 4


def log(claim, user, action, message=""):
    """Write something in the history that is not a change of status (given)."""
    ClaimEvent.objects.create(claim=claim, by=user, action=action, message=message,
                              from_status=claim.status, to_status=claim.status)
