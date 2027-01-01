"""The doors: home sends each person to their own place."""
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .roles import is_fao, is_professor


def home(request):
    user = request.user
    if not user.is_authenticated:
        return redirect("login")
    if is_fao(user):
        return redirect("queue")
    if is_professor(user):
        return redirect("my_claims")
    return render(request, "no_role.html", status=403)


@login_required
def help_page(request):
    return render(request, "help.html", {"days": settings.RECEIPT_RETENTION_DAYS})


def not_built(request, mission, title, todo, test="", back=""):
    """The polite page of a gap in the starter kit."""
    return render(request, "not_built.html", {"mission": mission, "title": title, "todo": todo,
                                              "test": test, "back": back})
