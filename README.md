# IÉSEG Visiting Expenses: starter kit

The base plate of your final project: an expense-claims app for IÉSEG's FAO, in the spirit
of N2F, built on the same structure as the Saturday Crumb bakery. It runs from the first
day. The hard parts are ready (reading receipts with Groq, keeping receipt files, the three
doors); the product is yours to build, mission by mission. The full brief and the missions
are in the project guide on MyCourses.

## Start

```
python -m venv .venv
.venv\Scripts\activate            (Windows)   or   source .venv/bin/activate   (Mac)
pip install -r requirements.txt
copy .env.example .env            (Windows)   or   cp .env.example .env        (Mac)
```

Fill in `.env` (`DEBUG=1`, your Supabase `DATABASE_URL` and `DATABASE_PASSWORD`, your
`GROQ_API_KEY`), then:

```
python manage.py migrate
python manage.py createsuperuser
python manage.py seed_demo --password "Choose-a-demo-password-1"
python manage.py runserver
```

Open http://127.0.0.1:8000/ and log in as `isolberg`, `dokafor` (professors) or `fao.demo`
(FAO) with the demo password, or as your superadmin at `/admin/`.

## Check the blocks

```
python manage.py check_ocr        reads samples/receipts/03_supermarket_lunch_lille.jpg with Groq
python manage.py check_storage    saves, reads and deletes a file where receipts are kept
python manage.py test claims      the acceptance tests: 28 of 63 pass on day one
```

## What is where

- `docs/CONTEXT.md`: paste it at the start of every chat with your LLM.
- `docs/PROMPTS.md`: a first prompt for each mission.
- `docs/SPECIFICATIONS.md` and `docs/USER_MANUAL.md`: the two documents you hand in, to fill.
- `samples/receipts/`: twelve fictional receipts to test with, and what a good reading of
  each one looks like (`readings.json`).
- `claims/rules.py`, `claims/workflow.py`: contracts to build (missions 3 and 4).
- Pages marked "Not built yet": your missions 2, 4 and 5.
