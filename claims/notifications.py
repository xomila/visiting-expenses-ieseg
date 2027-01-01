"""
BONUS: e-mails at each step. Render's free plan blocks e-mail (its SMTP ports), so the
app writes them to the Outbox (OutboxEmail) instead; IÉSEG IT can send them later.

workflow.move() should call claim_moved(claim, totals, message) after each move:
- submitted: tell the FAO (settings.FAO_EMAIL) there is a new claim to review;
- changes requested: tell the professor what to change (the FAO's message);
- approved: tell the professor the GO, with Invoice 1 and Invoice 2 to upload in Webaurion;
- reimbursed: tell the professor.
"""
from .models import OutboxEmail


def claim_moved(claim, totals, message=""):
    """BONUS: write the e-mail of this step with write()."""
    return None


def write(to, subject, body, claim=None):
    return OutboxEmail.objects.create(to=to, subject=subject, body=body, claim=claim)
