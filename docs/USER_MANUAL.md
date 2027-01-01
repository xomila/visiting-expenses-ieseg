# [Your app's name]: user manual

> Your professor tests your app with this manual, alone, without you. Write it for a
> visiting professor and for the FAO, with screenshots. Delete these grey quotes.

## Open the app

- Address: [your Render address]
- The free server sleeps after 15 minutes without visitors: the first page can take up to
  a minute. Wait, then reload.

## Test accounts

| Role | Username | Password | What to try |
| --- | --- | --- | --- |
| Visiting professor | [ ] | [ ] | add receipts, submit, read the FAO's answer |
| Second professor | [ ] | [ ] | try to open the first professor's claim |
| FAO | [ ] | [ ] | review, decide, approve, export |
| Superadmin | [ ] | [ ] | create an FAO account |

> Use passwords made for this test only, never your own. Sample receipts to upload are in
> `samples/receipts/` of your code (they are fictional).

## For visiting professors

> Step by step, with a screenshot each: log in, create a claim, add a receipt (photo or
> PDF), check what was read, submit, read the FAO's message, change and resubmit, read
> the GO and the two invoices, say the invoices are in Webaurion. Change your password.

## For the FAO

> Step by step: the claims to review, a receipt, a decision (accepted, partly, not
> reimbursed), sending back, the GO, marking reimbursed, the export, deleting old receipts,
> creating a professor, changing a limit.

## Test it in ten minutes

> A numbered script your professor follows, with the result to expect at each step.
> Example of one step:

1. Log in as the professor, open the claim "[...]", click **Add a receipt** and upload
   `samples/receipts/04_restaurant_dinner_lille.jpg`. **Expect:** the vendor "Le Comptoir
   du Vieux-Lille", 80.00 € and the category Meal or snack, Lille are filled in, with a
   notice "Bill for 2 people".
2. [to fill]

## What does not work yet

> Be honest: what is missing or fragile. A known limit stated here costs you nothing; the
> same limit found by your professor costs more.
