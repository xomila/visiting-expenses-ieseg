# [Your app's name]: specification book

> **Who reads this book:** IÉSEG IT, who may take your prototype over, and the FAO, who
> asked for it. Write for someone who was not in class: plain English, short sentences,
> tables where they help. Describe what your app **really does today**; mark anything the
> FAO never told you with **[to confirm with the FAO]**. Delete every grey quote like this
> one before you hand the book in.

- Team: [names]
- Version and date: [1.0, January 2027]
- Live prototype: [your Render address]
- Source code: [your repository], how to run it: `README.md`
- Test accounts: `docs/USER_MANUAL.md`

## 1. Purpose and scope

> Three short paragraphs: how the FAO works today (SharePoint, the Excel template, the GO,
> Webaurion), what the app changes, and what it does not do (out of scope). Then the
> table below, completed.

| The FAO's must-have (its slides) | Covered by |
| --- | --- |
| Categorisation of the expenses according to the policy | [FR-.., BR-..] |
| Warnings about the budget limits | |
| Calculation of the global claim, with warnings | |
| An easy way for visitors to upload and follow | |
| Easy extraction of the data (by visitor, by date, by expense) | |
| Nice to have: e-mails for reminders, changes, end of process | |

## 2. Glossary

> Every word that IT or the FAO could misunderstand. Example:

| Word | Meaning |
| --- | --- |
| Budget line (envelope) | A column of the FAO's Excel, with its limit: Week in Lille, 850 € |
| [to fill] | |

## 3. Users and roles

> Who uses the app, how each account is created, and what each role can and cannot do
> (a table with a row per action and a column per role).

| Can... | Professor | FAO | Superadmin |
| --- | --- | --- | --- |
| See a receipt | own only | all | through the admin |
| [to fill] | | | |

## 4. The process

> Every status of a claim and every move between two statuses: who makes it, what must be
> true before, what happens after (dates, history, e-mails). A table, then one sentence on
> what is refused.

| From | To | Who | Conditions | What else happens |
| --- | --- | --- | --- | --- |
| In progress | Under review | the claim's professor | [to fill] | [to fill] |

## 5. Functional requirements

> One row per thing a user can do, with an ID, a priority (M must, S should, C could) and a
> status (built, partly built, not built). Then, for every requirement, its acceptance
> criteria in EARS, the format of Kiro's specs:
> WHEN [something happens], THE SYSTEM SHALL [respond].
> WHILE [a state], THE SYSTEM SHALL [...]. IF [something goes wrong], THEN THE SYSTEM SHALL [...].
> Each criterion should be checked by a test or by your manual test script.

| ID | As a... | I want... | Priority | Status |
| --- | --- | --- | --- | --- |
| FR-01 | FAO | to create a professor account with a temporary password | M | built |
| FR-.. | | | | |

- **FR-01.** WHEN the FAO adds a professor with a username, name, e-mail and temporary
  password, THE SYSTEM SHALL create an account in the group Professors, without access to
  the back office.
- **FR-..** [to fill]

## 6. Business rules

> The FAO's rules, numbered, exactly as your code applies them (claims/rules.py): which
> budget line, what counts, the limits, the two invoices, the warnings, the retention of
> receipts. Then the FAO's own Excel example worked out by hand, with its result.

| ID | Rule |
| --- | --- |
| BR-01 | Travel counts in the line of the visitor's origin: Travel from Europe (500 €) or from outside Europe (1,500 €). |
| BR-.. | [to fill] |

## 7. Data

> Each table and its important fields, how tables are linked (a diagram: GitHub draws
> Mermaid diagrams written in a code block), and the rules the database itself enforces.

## 8. Screens

> Each page: address, who uses it, what it is for. Add a screenshot of the main ones
> (put the pictures in docs/screens/).

## 9. Integrations

> Each outside service (Groq, Supabase, Render, and any you added): what for, the limits of
> the free plan that matter, and what the app does when the service fails.

## 10. Security, privacy, accessibility

> The locks (who can open what, and what you tested), where the secrets live, the personal
> data in receipts and how long you keep them, colours and contrast, keyboard and phone use.

## 11. Testing

> How many automated tests, what they cover, how to run them. Your manual test script.
> The bugs you know about and did not fix.

## 12. Deployment and operations

> Every environment variable and what it means, the Render settings, and the tasks an
> administrator does (create FAO accounts, change limits, delete old receipts).

## 13. Open questions for the FAO

> What you had to decide without the FAO's answer. Example:

1. The Excel's two tabs disagree on the limits (Week in Lille: 750 or 850 €). Which are right?
2. [to fill]

## 14. Backlog for IT

> What IT should build next, most important first, and why.

| Priority | Item | Why |
| --- | --- | --- |
| 1 | [to fill] | |

## 15. How this was built

> Your tools (which LLMs, for what), your key prompts and decisions (or a link to your
> prompt log), and who in the team built what.
