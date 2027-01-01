"""The forms people fill in. Django checks every field before anything is saved."""
from decimal import Decimal

from django import forms

from .models import Category, Claim, Envelope, Expense
from .policy import DECISION_REASONS


class Form(forms.Form):
    """Labels without a colon at the end."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


class ModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("label_suffix", "")
        super().__init__(*args, **kwargs)


class DateInput(forms.DateInput):
    input_type = "date"

    def __init__(self, **kwargs):
        super().__init__(format="%Y-%m-%d", **kwargs)


class ClaimForm(ModelForm):
    class Meta:
        model = Claim
        fields = ["title", "origin", "first_day", "last_day"]
        widgets = {"first_day": DateInput(), "last_day": DateInput(),
                   "origin": forms.RadioSelect,
                   "title": forms.TextInput(attrs={"placeholder": "Teaching week, Lille, 1 to 5 September"})}
        help_texts = {"origin": "Where you travel from decides your travel budget."}

    def clean(self):
        data = super().clean()
        first, last = data.get("first_day"), data.get("last_day")
        if first and last and last < first:
            self.add_error("last_day", "The last day comes after the first day.")
        return data


class UploadForm(Form):
    receipt = forms.FileField(label="Your receipt",
                              widget=forms.ClearableFileInput(attrs={"accept": "image/*,.pdf"}))


class CategoryChoice(forms.ModelChoiceField):
    def label_from_instance(self, category):
        return f"{category.icon} {category.name}".strip()


class ExpenseForm(ModelForm):
    category = CategoryChoice(queryset=Category.objects.filter(active=True), widget=forms.RadioSelect,
                              empty_label=None)

    class Meta:
        model = Expense
        fields = ["category", "date", "vendor", "amount", "note"]
        widgets = {"date": DateInput(), "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01"}),
                   "note": forms.TextInput(attrs={"placeholder": "Optional, e.g. dinner for two, my share is half"})}
        labels = {"amount": "Amount paid, in euros"}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("date", "vendor", "amount"):
            self.fields[name].required = True

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount is not None and amount <= 0:
            raise forms.ValidationError("The amount must be more than zero.")
        return amount


class DecisionForm(Form):
    """The FAO's decision on one expense."""

    decision = forms.ChoiceField(choices=[c for c in Expense.DECISIONS if c[0] != Expense.PENDING],
                                 widget=forms.RadioSelect)
    accepted_amount = forms.DecimalField(required=False, min_value=Decimal("0"), decimal_places=2,
                                         max_digits=9, label="Amount accepted (€)")
    reason = forms.ChoiceField(required=False, label="Reason",
                               choices=[("", "Choose a reason")] + [(r, r) for r in DECISION_REASONS]
                               + [("other", "Other (write it below)")])
    reason_text = forms.CharField(required=False, max_length=200, label="Details")
    envelope = forms.ModelChoiceField(queryset=Envelope.objects.all(), required=False,
                                      empty_label="Decided by the rules", label="Budget line")

    def __init__(self, *args, expense=None, **kwargs):
        self.expense = expense
        super().__init__(*args, **kwargs)

    def clean(self):
        data = super().clean()
        decision = data.get("decision")
        amount = data.get("accepted_amount")
        reason = data.get("reason_text") if data.get("reason") == "other" else data.get("reason")
        if decision == Expense.PARTIAL:
            if amount is None:
                self.add_error("accepted_amount", "Say how much is accepted.")
            elif self.expense is not None and self.expense.amount is not None and amount >= self.expense.amount:
                self.add_error("accepted_amount", "Partly accepted means less than what was paid.")
        if decision in (Expense.PARTIAL, Expense.REJECTED) and not reason:
            self.add_error("reason", "Give the professor a reason.")
        data["reason_final"] = reason or ""
        return data


class ChangesForm(Form):
    message = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), label="What needs to change?")


class ExportForm(Form):
    date_from = forms.DateField(required=False, widget=DateInput(), label="Expenses from")
    date_to = forms.DateField(required=False, widget=DateInput(), label="to")
    professor = forms.ModelChoiceField(queryset=None, required=False, empty_label="All professors")
    status = forms.MultipleChoiceField(choices=Claim.STATUSES, required=False,
                                       widget=forms.CheckboxSelectMultiple, label="Claim status")
    envelope = forms.ModelChoiceField(queryset=Envelope.objects.all(), required=False,
                                      empty_label="All budget lines", label="Budget line")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from .models import Professor

        self.fields["professor"].queryset = Professor.objects.order_by("last_name", "first_name")
