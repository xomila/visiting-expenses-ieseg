"""The life of a claim (claims/workflow.py): who can move it, and when."""
from datetime import date

from django.test import TestCase

from claims import workflow
from claims.models import Claim, Expense, OutboxEmail

from .helpers import expense, fao, fao_decisions, fao_example, professor


class Moves(TestCase):
    def setUp(self):
        self.owner = professor()
        self.other = professor("other")
        self.desk = fao()
        self.claim, self.items = fao_example(self.owner)

    def test_the_whole_journey(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        workflow.move(self.claim, Claim.CHANGES, self.desk, "Please add the itemised bill for the coffee.")
        self.assertEqual(self.claim.fao_message, "Please add the itemised bill for the coffee.")
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        fao_decisions(self.items)
        workflow.move(self.claim, Claim.APPROVED, self.desk)
        workflow.move(self.claim, Claim.INVOICED, self.owner)
        workflow.move(self.claim, Claim.PAID, self.desk)
        self.claim.refresh_from_db()
        self.assertEqual(self.claim.status, Claim.PAID)
        self.assertIsNotNone(self.claim.paid_at)
        actions = list(self.claim.events.values_list("action", flat=True))
        self.assertEqual(actions, ["submitted", "changes requested", "submitted", "approved",
                                   "invoiced in Webaurion", "reimbursed"])

    def test_the_go_tells_the_professor_what_to_invoice(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        fao_decisions(self.items)
        workflow.move(self.claim, Claim.APPROVED, self.desk)
        email = OutboxEmail.objects.get(subject__startswith="GO")
        self.assertIn("Invoice 1 (travel): 450.00 €", email.body)
        self.assertIn("Invoice 2 (stay): 572.00 €", email.body)
        self.assertEqual(email.to, self.owner.email)

    def test_only_the_right_role_moves_a_claim(self):
        with self.assertRaises(workflow.WorkflowError):
            workflow.move(self.claim, Claim.SUBMITTED, self.other)  # not your claim
        with self.assertRaises(workflow.WorkflowError):
            workflow.move(self.claim, Claim.SUBMITTED, self.desk)  # the FAO does not submit for you
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        with self.assertRaises(workflow.WorkflowError):
            workflow.move(self.claim, Claim.APPROVED, self.owner)  # you cannot approve yourself

    def test_no_shortcuts(self):
        with self.assertRaises(workflow.WorkflowError):
            workflow.move(self.claim, Claim.APPROVED, self.desk)  # a draft cannot be approved
        with self.assertRaises(workflow.WorkflowError):
            workflow.move(self.claim, Claim.PAID, self.desk)

    def test_changes_need_a_message(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        with self.assertRaises(workflow.WorkflowError) as caught:
            workflow.move(self.claim, Claim.CHANGES, self.desk, "  ")
        self.assertIn("Say what needs to change.", caught.exception.problems)

    def test_approval_needs_a_decision_on_every_expense(self):
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        with self.assertRaises(workflow.WorkflowError) as caught:
            workflow.move(self.claim, Claim.APPROVED, self.desk)
        self.assertIn("6 expense(s) not reviewed yet.", caught.exception.problems)

    def test_a_claim_needs_complete_checked_expenses(self):
        empty = Claim.objects.create(professor=self.owner, title="Empty", origin=Claim.EUROPE,
                                     first_day=date(2026, 11, 2), last_day=date(2026, 11, 6))
        self.assertEqual(workflow.problems_before(empty, Claim.SUBMITTED), ["Add at least one expense."])
        expense(empty, "meal-lille", date(2026, 11, 3), "12", checked=False)
        expense(empty, "meal-lille", date(2026, 11, 3), "15", receipt=False)
        problems = workflow.problems_before(empty, Claim.SUBMITTED)
        self.assertEqual(problems, ["Expense 1: check what was read, then save.", "Expense 2 needs a receipt."])

    def test_a_submitted_claim_is_locked_for_the_professor(self):
        self.assertTrue(self.claim.editable)
        workflow.move(self.claim, Claim.SUBMITTED, self.owner)
        self.assertFalse(self.claim.editable)


class PartialNeedsAnAmount(TestCase):
    def test_partial_without_amount_blocks_the_go(self):
        owner, desk = professor(), fao()
        claim, items = fao_example(owner)
        workflow.move(claim, Claim.SUBMITTED, owner)
        fao_decisions(items)
        items["dinner"].accepted_amount = None
        items["dinner"].save()
        problems = workflow.problems_before(claim, Claim.APPROVED)
        self.assertEqual(problems, ["La Guinguette: say how much is accepted."])
        self.assertEqual(items["dinner"].decision, Expense.PARTIAL)
