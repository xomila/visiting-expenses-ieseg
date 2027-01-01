"""
BLOCK: the three doors.

- Visiting professors: in the group "Professors". They see their own claims only.
- The FAO: in the group "FAO". They review every claim, create professors in the
  admin, change the budget limits. They cannot open the users or groups tables.
- The superadmin: a superuser, everything in /admin/.

Two locks protect each page: who you are (the decorators below) and what you
own (claims.views checks that a claim belongs to the professor asking for it).
"""
from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied

PROFESSORS = "Professors"
FAO = "FAO"

# What the FAO may do in the admin: create and update professors, change limits and
# categories, look at claims, expenses, history and the outbox.
FAO_RIGHTS = {
    "claims": [
        "review_claim", "view_claim", "view_expense", "view_claimevent", "view_outboxemail",
        "view_envelope", "change_envelope",
        "view_category", "add_category", "change_category",
        "view_professor", "add_professor", "change_professor",
    ],
}


def in_group(user, name):
    return user.is_authenticated and user.groups.filter(name=name).exists()


def is_professor(user):
    return in_group(user, PROFESSORS)


def is_fao(user):
    return user.is_authenticated and (user.is_superuser or in_group(user, FAO))


def professor_required(view):
    """THE LOCK for professor pages: logged in, and in the Professors group."""

    @login_required
    @wraps(view)
    def locked(request, *args, **kwargs):
        if not is_professor(request.user):
            raise PermissionDenied("Visiting professors only.")
        return view(request, *args, **kwargs)

    return locked


def fao_required(view):
    """THE LOCK for the FAO desk: logged in, and in the FAO group (or superuser)."""

    @login_required
    @wraps(view)
    def locked(request, *args, **kwargs):
        if not is_fao(request.user):
            raise PermissionDenied("FAO only.")
        return view(request, *args, **kwargs)

    return locked


def role_context(request):
    """Every template can ask {{ role }}: professor, fao or None."""
    user = getattr(request, "user", None)
    role = None
    if user is not None and user.is_authenticated:
        role = "fao" if is_fao(user) else "professor" if is_professor(user) else None
    return {"role": role}


def create_groups(sender, **kwargs):
    """Runs after every migrate: the two groups exist, with exactly their rights."""
    from django.contrib.auth.models import Group, Permission

    Group.objects.get_or_create(name=PROFESSORS)
    fao, _ = Group.objects.get_or_create(name=FAO)
    rights = Permission.objects.none()
    for app_label, codenames in FAO_RIGHTS.items():
        rights = rights | Permission.objects.filter(content_type__app_label=app_label,
                                                    codename__in=codenames)
    fao.permissions.set(rights)


def fao_members_get_back_office(sender, instance, action, pk_set, **kwargs):
    """Put someone in the FAO group, and they can log into the admin (staff status).
    Take them out, and they lose it (unless they are a superuser)."""
    from django.contrib.auth.models import Group, User

    if action not in ("post_add", "post_remove", "post_clear"):
        return
    users = [instance] if isinstance(instance, User) else User.objects.filter(pk__in=pk_set or [])
    if not isinstance(instance, User) and isinstance(instance, Group) and instance.name != FAO:
        return
    for user in users:
        staff = user.is_superuser or user.groups.filter(name=FAO).exists()
        if user.is_staff != staff:
            User.objects.filter(pk=user.pk).update(is_staff=staff)
            user.is_staff = staff
