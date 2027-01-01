# Context for your LLM: IÉSEG Visiting Expenses

Paste this whole file at the start of every new chat with your LLM, then the file you
want to change, then your request. It saves you from explaining the project again.

## What we are building

A prototype of an expense-claims web app for IÉSEG's FAO (the back-office team that
checks the expenses of visiting professors), inspired by N2F. Today the FAO works with
SharePoint folders and an Excel template sent by e-mail. With the app:

1. a visiting professor creates a **claim** for one teaching visit, uploads each
   receipt (photo or PDF), and an AI model **reads** it (date, vendor, amount); the
   professor checks what was read and saves;
2. the professor submits the claim to the FAO;
3. the FAO checks each expense against IÉSEG's policy: accepted, partly accepted (an
   amount) or not reimbursed (a reason); it can send the claim back for changes;
4. the FAO gives the **GO**: the professor sees the two amounts to invoice in
   Webaurion (IÉSEG's invoicing system): Invoice 1 for travel, Invoice 2 for the stay;
5. the professor says the invoices are in Webaurion, the FAO marks the claim reimbursed;
6. receipts are deleted a set number of days after reimbursement (personal data);
   amounts and decisions stay.

## The three doors

- **Visiting professors**: group `Professors`. They see only their own claims.
- **The FAO**: group `FAO`. The FAO desk at `/fao/`, and the admin at `/admin/` where
  it creates professors (menu Professors) and changes the budget limits. It cannot see
  the users or groups tables, so it cannot give itself more rights.
- **The superadmin**: a superuser. Creates FAO accounts in the admin (Users, then the
  group FAO, which also opens the admin to them).

## Statuses of a claim

In progress (`draft`) → Under review (`submitted`) → Changes requested (`changes`) →
Under review → Approved (`approved`, the GO) → Invoiced (`invoiced`) → Reimbursed (`paid`).

## The FAO's rules (claims/rules.py)

- Categories (FAO's list): Plane (non-EU countries), Plane (EU), Train (EU), Hotel Lille,
  Hotel Paris, Meal or snack Lille, Meal or snack Paris, Public transport Lille, Public
  transport Paris, Train between IÉSEG campuses, Visa.
- Budget lines (envelopes), from the FAO's Excel, with their limits per claim:
  Travel from Europe 500 €, Travel from outside Europe 1,500 € (Invoice 1);
  Week in Lille 850 €, Week in Paris 1,050 €, Weekend 350 €, Commuting Lille and Paris
  (no limit), Visa 60 € (Invoice 2). The FAO changes limits in the admin.
- Travel counts in the line of the visitor's origin. Hotel, meals and local transport
  count in their campus's week line, or Weekend on a Saturday or Sunday.
- What counts: what was paid; after the FAO's decision, the accepted amount (0 if not
  reimbursed). Each line pays at most its limit; above it, the app warns.
- The FAO's own Excel example must give Invoice 1 = 450.00 € and Invoice 2 = 572.00 €.

## The stack

- Django 6.1 on Python 3.14, server-side pages (Django templates), a little JavaScript.
  No React, no separate front end.
- Database: PostgreSQL on Supabase (`DATABASE_URL` in `.env`), SQLite on a laptop
  when `DATABASE_URL` is empty.
- Receipts: stored by Django's storage `receipts`; by default inside the database
  (`filestore` app), so they survive Render's restarts. Optional: Supabase Storage.
- Reading receipts: Groq, model `qwen/qwen3.8-27b` (vision), key in `GROQ_API_KEY`.
- Online: Render (free plan), `build.sh` then `gunicorn portal.wsgi`.
- Look: IÉSEG palette, navy `#001F44`, yellow `#FFDD00`, orange `#FD9E00` (accents
  only, never small text), light grey `#F4F4F4`, borders `#DEE1E5`; font Source Sans 3.
  The shared styles are in `static/css/ieseg.css`; your page styles go in `static/css/pages.css`.

## Map of the code

| File | What it does | Change it? |
| --- | --- | --- |
| `portal/settings.py`, `portal/urls.py` | wiring, every address | rarely |
| `claims/models.py` | the tables: Envelope, Category, Claim, Expense, ClaimEvent, OutboxEmail, Professor | add fields if needed, then `makemigrations` |
| `claims/policy.py`, migration 0002 | the FAO's categories and limits, loaded once | no (the FAO edits them in the admin) |
| `claims/roles.py` | BLOCK: groups, `@professor_required`, `@fao_required` | no |
| `claims/files.py` | BLOCK: checks uploads, PDF first page, the receipt page (locked) | no |
| `claims/ocr.py` | BLOCK: `read_receipt(data, extension)` returns a `Reading`, never crashes | no |
| `filestore/` | BLOCK: receipts kept in the database | no |
| `claims/admin.py` | the back office, with the FAO's safe Professors page | yes, carefully |
| `claims/rules.py` | CONTRACT: the FAO's rules (mission 3) | build the inside, keep the names |
| `claims/workflow.py` | CONTRACT: the life of a claim (mission 4) | build the inside, keep the names |
| `claims/professor.py`, `claims/fao.py` | the pages; some are "not built yet" | yes |
| `claims/exports.py`, `claims/notifications.py` | Excel export (mission 5), e-mails (bonus) | yes |
| `claims/forms.py` | the forms, already written | yes |
| `templates/` | the pages' HTML | yes |
| `claims/tests/` | acceptance tests: `python manage.py test claims` | add yours, keep ours |

## Rules for you, the LLM

- Give back whole files (or whole functions), never fragments with "...".
- Keep the names and outputs of the contracts in `rules.py` and `workflow.py`.
- Every page stays locked: professor pages use `@professor_required` and `my_claim()`,
  FAO pages use `@fao_required`.
- Money is computed only in `rules.py`. Pages ask `rules.totals(claim)`.
- The AI reads, Python checks, people confirm: never save a reading without the
  professor's check.
- No new package without saying so (it must go in `requirements.txt` for Render).
- Never write a key or a password in the code: they live in `.env` and on Render.
- English for everything people read, amounts in euros (`1,234.50 €`).
