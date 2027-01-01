"""Loads the FAO's budget lines and categories once (claims/policy.py).
After that, the FAO changes them in the admin."""
from decimal import Decimal

from django.db import migrations


def load_policy(apps, schema_editor):
    from claims.policy import CATEGORIES, ENVELOPES

    Envelope = apps.get_model("claims", "Envelope")
    Category = apps.get_model("claims", "Category")
    for code, name, invoice, cap, order, explanation in ENVELOPES:
        Envelope.objects.update_or_create(code=code, defaults={
            "name": name, "invoice": invoice, "cap": Decimal(cap) if cap else None,
            "order": order, "explanation": explanation})
    for code, name, kind, campus, icon, order in CATEGORIES:
        Category.objects.update_or_create(code=code, defaults={
            "name": name, "kind": kind, "campus": campus, "icon": icon, "order": order})


class Migration(migrations.Migration):
    dependencies = [("claims", "0001_initial")]
    operations = [migrations.RunPython(load_policy, migrations.RunPython.noop)]
