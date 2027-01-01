# Prompt cards

Each card is a first message for your LLM. Paste `docs/CONTEXT.md` first, then the
files the card names (copy their whole content), then the card. Read what comes back
before you paste it into VS Code, run it, then run the tests. One mission per chat:
start a new chat for the next one.

When something breaks, paste the last 20 lines of the error with the file it names,
and ask: "Explain this error in two sentences, then give me the fixed file."

---

## Mission 2 · A receipt in, a reading out

**Paste:** `claims/professor.py`, `claims/files.py`, `claims/ocr.py`, `claims/forms.py`,
`claims/rules.py` (only `suggest_category`), `templates/claims/claim_detail.html`.

> Build the two steps of adding a receipt in claims/professor.py, replacing the
> "not built" versions of add_expense and edit_expense, and write their templates
> templates/claims/expense_upload.html and templates/claims/expense_form.html (they
> extend base.html). Step 1: a form with one file field (UploadForm) and a drop zone;
> files.prepare() checks the file, ocr.read_receipt() reads it, then create the Expense
> with the receipt, receipt_sha256, ocr=reading.as_json(), and prefill vendor, date,
> amount (only when the currency is EUR) and the category from rules.suggest_category.
> Then redirect to step 2. Step 2: the receipt on the left (an img of /receipts/<id>/,
> with ?as=picture for PDFs), on the right what the AI read, the alerts, and the
> ExpenseForm; on save set checked=True and call rules.assign_envelope. Also write
> delete_expense. Then write suggest_category in rules.py from its docstring.

**Check:** upload `samples/receipts/04_restaurant_dinner_lille.jpg` and
`02_hotel_beffroi_lille.pdf`. Without a Groq key the page must say so and let you type.
`python manage.py test claims.tests.test_rules.SuggestedCategory`

---

## Mission 3 · The FAO's rules

**Paste:** `claims/rules.py`, `claims/models.py`, `claims/policy.py`,
`claims/tests/test_rules.py`, `claims/tests/helpers.py`.

> Implement every function of claims/rules.py marked "TODO mission 3", following the
> rules in its docstring and the tests in test_rules.py. Keep every name and output.
> totals() must leave not_built False. Explain each rule in one comment line.

**Check:** `python manage.py test claims.tests.test_rules`, then open a claim: the
budget lines and the two invoices appear.

---

## Mission 4 · The journey of a claim

**Paste:** `claims/workflow.py`, `claims/models.py`, `claims/roles.py`,
`claims/tests/test_workflow.py`, then in a second message `claims/fao.py`,
`claims/forms.py` (DecisionForm, ChangesForm), `templates/parts/budget.html`.

> First message: implement claims/workflow.py from its docstring and the tests in
> test_workflow.py: MOVES, problems_before(), move(). move() checks the move exists,
> the role (professor owns the claim, or is_fao), the message for changes, the
> problems; then sets the status and its date, writes a ClaimEvent, and calls
> notifications.claim_moved(claim, rules.totals(claim), message).
>
> Second message: build the FAO's review page in claims/fao.py (review, decide, move)
> and templates/fao/review.html: every expense with its receipt thumbnail, alerts and
> a DecisionForm (prefix f"e{expense.pk}"), the budget lines and invoices
> (parts/budget.html), the history, and the buttons: send back for changes (with a
> message), approve, mark as reimbursed.

**Check:** `python manage.py test claims.tests.test_workflow claims.tests.test_security`,
then play the whole journey with the demo accounts (`seed_demo`).

---

## Mission 5 · Extraction and retention

**Paste:** `claims/fao.py` (export, expired_receipts, purge_receipts, retention),
`claims/exports.py`, `claims/forms.py` (ExportForm), `claims/tests/test_extraction.py`.

> Build the Excel export (openpyxl) in claims/exports.py and the export page in
> claims/fao.py with templates/fao/export.html: filters from ExportForm, and with
> ?download=1 a workbook with one row per expense of claims sent to the FAO (never
> drafts) and a sheet with one row per claim and its two invoices. Then implement
> expired_receipts() and purge_receipts() and the retention page
> templates/fao/retention.html with its button.

**Check:** `python manage.py test claims.tests.test_extraction`, then open the Excel file.

---

## Mission 6 · Easy for everyone, in IÉSEG colours

**Paste:** `static/css/ieseg.css`, `static/css/pages.css`, the template you improve,
and a screenshot of the page (most LLMs read images).

> This page is for [a visiting professor on a phone / the FAO on a laptop]. Make it
> clearer: [what bothers you]. Use only the IÉSEG palette variables of ieseg.css.
> Orange only for lines and accents, never for text. Put new styles in pages.css.

**Check:** the page on a phone (browser developer tools, phone size), a keyboard-only
pass (Tab, Enter), and a colleague who has never seen it doing one task without help.

---

## Mission 8 · The book for IT

**Paste:** `docs/SPECIFICATIONS.md` and the code it describes.

> Here is our specification book template and our code. Draft section [N] from what the
> code really does. Mark with [to confirm with the FAO] anything the code decides that
> the FAO never said. Do not invent features we do not have.

Read every line it writes: IT will trust this book, and so will your grade.

---

## Bonus cards

- **E-mails:** "Implement notifications.claim_moved() from its docstring, and the
  outbox page in claims/fao.py with templates/fao/outbox.html."
- **Supabase Storage:** follow the comments of `RECEIPTS_STORAGE` in
  `portal/settings.py`, then run `python manage.py check_storage`.
- **A dashboard like N2F's:** "On My claims, add a chart of my expenses by category
  this year, with Chart.js from cdn.jsdelivr.net, IÉSEG colours."
