"""
The FAO's policy, as delivered in December 2026, ready to load into the database.

Sources: the FAO's slides "Tool to manage Invoicing Visiting expenses" (the ten
categories) and the Excel template "Visiting expenses" (the budget lines and
their limits, tab "Feuille vierge"). Migration 0002 loads them once; after that,
the FAO changes limits and categories in the admin, never in this file.

Open question for the FAO: the Excel's example tab uses older limits
(Lille 750, Paris 1,000, weekend 300). The blank tab, used here, says 850, 1,050, 350.
"""

ENVELOPES = [
    # code, name, invoice, cap (None: no limit), order, explanation
    ("travel-europe", "Travel from Europe", 1, "500.00", 1,
     "Return trip between home and campus, for visitors coming from Europe."),
    ("travel-overseas", "Travel from outside Europe", 1, "1500.00", 2,
     "Return trip between home and campus, for visitors coming from outside Europe."),
    ("week-lille", "Week in Lille", 2, "850.00", 3, "Hotel, meals and local transport in Lille, Monday to Friday."),
    ("week-paris", "Week in Paris", 2, "1050.00", 4, "Hotel, meals and local transport in Paris, Monday to Friday."),
    ("weekend", "Weekend", 2, "350.00", 5, "Hotel, meals and local transport on a Saturday or a Sunday."),
    ("commuting", "Commuting Lille and Paris", 2, None, 6, "Trains between the two IÉSEG campuses."),
    ("visa", "Visa", 2, "60.00", 7, "Visa fees, photos and tax stamps."),
]

CATEGORIES = [
    # code, name, kind, campus, icon, order
    ("plane-non-eu", "Plane (non-EU countries)", "travel", "", "✈️", 1),
    ("plane-eu", "Plane (EU)", "travel", "", "✈️", 2),
    ("train-eu", "Train (EU)", "travel", "", "🚆", 3),
    ("hotel-lille", "Hotel, Lille", "stay", "lille", "🛏️", 4),
    ("hotel-paris", "Hotel, Paris", "stay", "paris", "🛏️", 5),
    ("meal-lille", "Meal or snack, Lille", "stay", "lille", "🍽️", 6),
    ("meal-paris", "Meal or snack, Paris", "stay", "paris", "🍽️", 7),
    ("transport-lille", "Public transport, Lille", "stay", "lille", "🚇", 8),
    ("transport-paris", "Public transport, Paris", "stay", "paris", "🚇", 9),
    ("train-campuses", "Train between IÉSEG campuses", "commuting", "", "🚄", 10),
    ("visa", "Visa", "visa", "", "🛂", 11),
]

# Reasons the FAO picks from when it does not reimburse everything (seen in the Excel)
DECISION_REASONS = [
    "Only the professor's share is reimbursed",
    "Card slip only: the itemised receipt is needed",
    "Outside the reimbursement policy",
    "Over the limit for this budget line",
    "Duplicate of another receipt",
    "Receipt unreadable",
]
