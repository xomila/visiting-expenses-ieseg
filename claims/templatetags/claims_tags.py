"""Small helpers for the pages: {{ amount|euros }}, {% status claim %}."""
from decimal import Decimal

from django import template
from django.utils.html import format_html

register = template.Library()


@register.filter
def euros(value):
    """1234.5 -> 1,234.50 €  (empty stays empty)"""
    if value is None or value == "":
        return ""
    try:
        return f"{Decimal(str(value)):,.2f} €"
    except Exception:
        return value


@register.simple_tag
def status(claim):
    return format_html('<span class="pill pill-{}">{}</span>', claim.status, claim.get_status_display())


@register.simple_tag
def decision(expense):
    return format_html('<span class="pill pill-{}">{}</span>', expense.decision, expense.get_decision_display())


@register.filter
def receipt_is_pdf(expense):
    return expense.is_pdf


@register.filter
def get_item(mapping, key):
    """{{ counts|get_item:code }}: a value from a dictionary."""
    return mapping.get(key, 0) if hasattr(mapping, "get") else ""
