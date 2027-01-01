"""
BLOCK: reading a receipt with a vision model on Groq (Qwen 3.8, as in class).

    reading = read_receipt(data, extension)   # data: the receipt's bytes
    reading.ok         True when the model answered with usable JSON
    reading.vendor, reading.date, reading.total, reading.currency, reading.kind ...
    reading.problems   what Python found suspicious in the answer
    reading.message    a sentence for people when something went wrong

The AI reads. Python checks. People confirm. This function never crashes the
page: without a key, without internet or when Groq is busy, it returns a reading
with ok=False and a message, and the professor types the values by hand.
"""
import base64
import json
import logging
import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.conf import settings

from .files import ReceiptError, picture_for_reading

log = logging.getLogger("claims")

INSTRUCTIONS = """You read receipts for a business school's expense claims.
Return only JSON with these keys:
vendor: the shop, hotel, restaurant, airline or transport company (string)
date: the date of the expense as YYYY-MM-DD. For a ticket, the travel date.
      For a hotel, the arrival date. Otherwise the date of the purchase.
total: the total amount paid, taxes included, as a number (80.5, not "80,50")
currency: the ISO code (EUR, USD, GBP, CHF, CAD...)
kind: one of plane, train, hotel, meal, public_transport, visa, other
city: the city where the expense happened, if printed
route: for a ticket, "from city to city", otherwise null
itemized: true if the receipt lists what was bought, false if it is only a card payment slip
people: for a restaurant bill, the number of people or covers if printed, otherwise null
Use null for anything that is not printed. Copy numbers exactly as printed."""

KINDS = {"plane", "train", "hotel", "meal", "public_transport", "visa", "other"}
SYMBOLS = {"€": "EUR", "$": "USD", "£": "GBP", "EURO": "EUR", "EUROS": "EUR"}


@dataclass
class Reading:
    ok: bool = False
    message: str = ""
    vendor: str = ""
    date: date | None = None
    total: Decimal | None = None
    currency: str = ""
    kind: str = ""
    city: str = ""
    route: str = ""
    itemized: bool | None = None
    people: int | None = None
    problems: list = field(default_factory=list)
    seconds: float = 0.0
    model: str = ""

    def as_json(self):
        """What is saved in Expense.ocr (JSON cannot hold dates or Decimals)."""
        data = asdict(self)
        data["date"] = self.date.isoformat() if self.date else None
        data["total"] = str(self.total) if self.total is not None else None
        return data


def read_receipt(data, extension):
    """Read one receipt. Always returns a Reading, never raises."""
    if not settings.GROQ_API_KEY:
        return Reading(message="Automatic reading is not set up (no GROQ_API_KEY): please type the values.")
    try:
        picture = picture_for_reading(data, extension)
    except ReceiptError as error:
        return Reading(message=str(error))

    started = time.monotonic()
    try:
        answer = ask_model(picture)
    except Exception as error:  # the network, the key, the limits: people get a sentence
        log.warning("Receipt reading failed: %r", error)
        return Reading(message=explain(error), seconds=round(time.monotonic() - started, 1),
                       model=settings.GROQ_MODEL)
    reading = parse(answer)
    reading.seconds = round(time.monotonic() - started, 1)
    reading.model = settings.GROQ_MODEL
    return reading


def ask_model(jpeg):
    """One call to Groq, exactly like the class notebook: text, then the image, JSON only."""
    from groq import Groq

    client = Groq(api_key=settings.GROQ_API_KEY, base_url=settings.GROQ_BASE_URL,
                  timeout=settings.OCR_TIMEOUT_SECONDS, max_retries=0)
    image_url = "data:image/jpeg;base64," + base64.b64encode(jpeg).decode()
    reply = client.chat.completions.create(
        model=settings.GROQ_MODEL,
        messages=[{
            "role": "user",
            "content": [
                {"type": "text", "text": INSTRUCTIONS},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        }],
        response_format={"type": "json_object"},
        reasoning_format="hidden",
    )
    return reply.choices[0].message.content or ""


def explain(error):
    """A sentence people understand, for each way the call can fail."""
    name = type(error).__name__
    status = getattr(error, "status_code", None)
    if name == "RateLimitError" or status == 429:
        wait = ""
        response = getattr(error, "response", None)
        if response is not None and response.headers.get("retry-after"):
            wait = f" in about {response.headers['retry-after']} seconds"
        return f"The reading service is busy (free plan limit): try again{wait}, or type the values."
    if name == "AuthenticationError" or status == 401:
        return "The Groq key is not valid: check GROQ_API_KEY. You can type the values meanwhile."
    if name in ("APITimeoutError", "APIConnectionError"):
        return "The reading service did not answer: check the internet connection, or type the values."
    if status == 404:
        return f"The model {settings.GROQ_MODEL} is not available: check GROQ_MODEL."
    if status == 413 or status == 400:
        return "The reading service refused this picture: type the values."
    return "The receipt could not be read automatically: please type the values."


def parse(text):
    """Turn the model's answer into a Reading, then let Python check it."""
    text = re.sub(r"^```(?:json)?|```$", "", (text or "").strip()).strip()
    try:
        raw = json.loads(text)
    except json.JSONDecodeError:
        return Reading(message="The answer was not valid JSON: please type the values.")
    if not isinstance(raw, dict):
        return Reading(message="The answer had an unexpected shape: please type the values.")

    reading = Reading(ok=True)
    reading.vendor = clean_text(raw.get("vendor"), 120)
    reading.date = to_date(raw.get("date"))
    reading.total = to_amount(raw.get("total"))
    reading.currency = to_currency(raw.get("currency"))
    kind = clean_text(raw.get("kind"), 30).lower().replace(" ", "_")
    reading.kind = kind if kind in KINDS else ("other" if kind else "")
    reading.city = clean_text(raw.get("city"), 60)
    reading.route = clean_text(raw.get("route"), 120)
    reading.itemized = raw.get("itemized") if isinstance(raw.get("itemized"), bool) else None
    people = raw.get("people")
    reading.people = people if isinstance(people, int) and not isinstance(people, bool) and 0 < people < 100 else None
    reading.problems = check(reading)
    if not reading.currency and reading.total is not None:
        reading.currency = "EUR"
    return reading


def check(reading):
    """Python checks what the AI read. The AI can misread a digit, and it will not say so."""
    problems = []
    if not reading.vendor:
        problems.append("No vendor was read.")
    if reading.date is None:
        problems.append("No date was read.")
    else:
        if reading.date > date.today():
            problems.append("The date read is in the future.")
        if reading.date < date.today() - timedelta(days=400):
            problems.append("The date read is more than a year old.")
    if reading.total is None:
        problems.append("No total was read.")
    elif reading.total <= 0 or reading.total > Decimal("20000"):
        problems.append("The total read looks wrong.")
    return problems


# ---------- small cleaners ----------
def clean_text(value, limit):
    if value is None or isinstance(value, (dict, list)):
        return ""
    return " ".join(str(value).split())[:limit]


def to_date(value):
    """2025-09-02, or 02/09/2025 read the European way (day first)."""
    text = clean_text(value, 30)
    for pattern in ("%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(text, pattern).date()
        except ValueError:
            continue
    return None


def to_amount(value):
    """80.5, "80,50", "1 385,40", "1,385.40 €" -> Decimal with 2 decimals."""
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        text = repr(value)
    else:
        text = re.sub(r"[^\d,.\-]", "", str(value))
        if "," in text and "." in text:
            if text.rfind(",") > text.rfind("."):
                text = text.replace(".", "").replace(",", ".")  # 1.385,40
            else:
                text = text.replace(",", "")  # 1,385.40
        elif "," in text:
            whole, _, decimals = text.rpartition(",")
            text = f"{whole.replace(',', '')}.{decimals}" if len(decimals) in (1, 2) else text.replace(",", "")
    try:
        amount = Decimal(text).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None
    return amount


def to_currency(value):
    text = clean_text(value, 10).upper()
    text = SYMBOLS.get(text, text)
    return text if re.fullmatch(r"[A-Z]{3}", text) else ""
