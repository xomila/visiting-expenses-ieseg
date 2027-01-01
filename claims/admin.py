"""
The back office (Django's admin, at /admin/).

- The superadmin sees everything. To create an FAO account: Users, Add user, then
  put the user in the group FAO (that also gives them access to this back office).
- The FAO sees: Visiting professors (create, update, reset a password), Budget lines
  (change the limits), Categories, and Claims in read-only.
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import Group

from .models import Category, Claim, ClaimEvent, Envelope, Expense, OutboxEmail, Professor
from .roles import PROFESSORS


class ProfessorCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Professor
        fields = ("username", "first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("first_name", "last_name", "email"):
            self.fields[name].required = True


@admin.register(Professor)
class ProfessorAdmin(UserAdmin):
    """THE FAO'S LOCK: only professors are listed, and only safe fields can be changed."""

    add_form = ProfessorCreationForm
    list_display = ("username", "last_name", "first_name", "email", "is_active", "last_login")
    list_filter = ("is_active",)
    ordering = ("last_name", "first_name")
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("Who", {"fields": ("first_name", "last_name", "email")}),
        ("Access", {"fields": ("is_active",),
                    "description": "Untick Active to close an account without deleting its claims."}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",),
                "fields": ("username", "first_name", "last_name", "email", "password1", "password2"),
                "description": "Give the professor a temporary password; they can change it "
                               "after logging in (menu, Change my password)."}),
    )
    readonly_fields = ("last_login",)
    filter_horizontal = ()

    def get_queryset(self, request):
        return super().get_queryset(request).filter(groups__name=PROFESSORS, is_superuser=False)

    def save_model(self, request, obj, form, change):
        obj.is_staff = False
        obj.is_superuser = False
        super().save_model(request, obj, form, change)
        obj.groups.add(Group.objects.get(name=PROFESSORS))

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser  # the FAO closes accounts, it does not delete them


@admin.register(Envelope)
class EnvelopeAdmin(admin.ModelAdmin):
    list_display = ("name", "invoice", "cap", "explanation")
    list_editable = ("cap",)
    ordering = ("order",)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "icon", "kind", "campus", "active", "order")
    list_editable = ("active", "order")
    list_filter = ("kind", "campus", "active")
    prepopulated_fields = {"code": ("name",)}

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser  # deactivate instead: old expenses keep their category


class ExpenseInline(admin.TabularInline):
    model = Expense
    extra = 0
    fields = ("date", "category", "vendor", "amount", "envelope", "decision", "accepted_amount",
              "decision_reason", "receipt_purged_at")
    readonly_fields = fields
    can_delete = False
    show_change_link = False


class EventInline(admin.TabularInline):
    model = ClaimEvent
    extra = 0
    fields = ("at", "by", "action", "message")
    readonly_fields = fields
    can_delete = False


@admin.register(Claim)
class ClaimAdmin(admin.ModelAdmin):
    list_display = ("pk", "title", "professor", "status", "first_day", "last_day", "submitted_at")
    list_filter = ("status", "origin")
    search_fields = ("title", "professor__last_name", "professor__first_name", "professor__username")
    date_hierarchy = "first_day"
    inlines = [ExpenseInline, EventInline]
    readonly_fields = ("created_at", "updated_at", "submitted_at", "approved_at", "paid_at")


@admin.register(OutboxEmail)
class OutboxEmailAdmin(admin.ModelAdmin):
    list_display = ("created_at", "to", "subject")
    readonly_fields = ("to", "subject", "body", "claim", "created_at")

    def has_add_permission(self, request):
        return False

