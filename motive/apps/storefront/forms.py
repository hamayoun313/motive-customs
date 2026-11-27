import re

from django import forms
from django.core.exceptions import ValidationError

from apps.core.models import AU_STATES

BUDGETS = [("", "Select a range"), ("Under $1,000", "Under $1,000"), ("$1,000 – $5,000", "$1,000 – $5,000"),
           ("$5,000 – $15,000", "$5,000 – $15,000"), ("$15,000+", "$15,000+"), ("Not sure yet", "Not sure yet")]
STATE_CHOICES = [("", "State")] + AU_STATES


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.FileField):
    widget = MultipleFileInput

    def __init__(self, *args, max_files=6, **kwargs):
        self.max_files = max_files
        kwargs.setdefault("required", False)
        super().__init__(*args, **kwargs)
        self.widget.attrs.update({"accept": "image/jpeg,image/png,image/webp", "multiple": True})

    def clean(self, data, initial=None):
        files = data if isinstance(data, (list, tuple)) else ([data] if data else [])
        if len(files) > self.max_files:
            raise ValidationError(f"Please attach up to {self.max_files} photos.")
        return [super(MultipleImageField, self).clean(f, initial) for f in files]


class HoneypotMixin(forms.Form):
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={"tabindex": "-1", "autocomplete": "off"}))

    def clean_website(self):
        if self.cleaned_data.get("website"):
            raise ValidationError("Invalid submission.")
        return ""


def clean_phone(value):
    value = (value or "").strip()
    if value and not re.fullmatch(r"[\d\s+()-]{6,20}", value):
        raise ValidationError("Enter a valid phone number.")
    return value


class ContactForm(HoneypotMixin):
    name = forms.CharField(max_length=120)
    email = forms.EmailField()
    phone = forms.CharField(max_length=40, required=False)
    subject = forms.CharField(max_length=160, required=False)
    message = forms.CharField(widget=forms.Textarea, max_length=5000)

    def clean_phone(self):
        return clean_phone(self.cleaned_data.get("phone"))


class QuoteForm(HoneypotMixin):
    name = forms.CharField(label="Full name", max_length=120)
    email = forms.EmailField()
    phone = forms.CharField(max_length=40, required=False)
    service = forms.ChoiceField(label="Service interested in", choices=[])
    vehicle_make = forms.CharField(label="Vehicle make", max_length=60, required=False)
    vehicle_model = forms.CharField(label="Vehicle model", max_length=80, required=False)
    vehicle_year = forms.CharField(label="Vehicle year", max_length=4, required=False)
    budget = forms.ChoiceField(label="Estimated budget (AUD)", choices=BUDGETS, required=False)
    preferred_date = forms.DateField(label="Preferred appointment date", required=False,
                                     widget=forms.DateInput(attrs={"type": "date"}))
    requested_modifications = forms.CharField(label="Tell us about the build", widget=forms.Textarea, max_length=5000)
    vehicle_photos = MultipleImageField(label="Photos of your vehicle (optional)")
    reference_photos = MultipleImageField(label="Reference / inspiration images (optional)")
    product = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, services=(), **kwargs):
        super().__init__(*args, **kwargs)
        choices = [("", "Select a service")] + [(s.slug, s.title) for s in services]
        choices += [("product-inquiry", "Shop product enquiry"), ("freight", "Freight quote for a large part"),
                    ("full-build", "Full custom build"), ("other", "Other / not sure")]
        self.fields["service"].choices = choices

    def clean_vehicle_year(self):
        y = (self.cleaned_data.get("vehicle_year") or "").strip()
        if y and not (y.isdigit() and 1950 <= int(y) <= 2100):
            raise ValidationError("Enter a 4-digit year.")
        return y

    def clean_phone(self):
        return clean_phone(self.cleaned_data.get("phone"))


class NewsletterForm(HoneypotMixin):
    email = forms.EmailField()
    consent = forms.BooleanField(required=True, label="I agree to receive emails from Motive Customs")


class OrderLookupForm(forms.Form):
    number = forms.CharField(label="Order number", max_length=20)
    email = forms.EmailField(label="Email used at checkout")


class CheckoutForm(forms.Form):
    email = forms.EmailField()
    phone = forms.CharField(max_length=40)
    first_name = forms.CharField(max_length=80)
    last_name = forms.CharField(max_length=80)
    marketing_consent = forms.BooleanField(required=False, label="Email me news and offers")

    shipping_method_id = forms.IntegerField(widget=forms.HiddenInput)

    shipping_name = forms.CharField(max_length=160, required=False, label="Full name")
    shipping_company = forms.CharField(max_length=120, required=False, label="Company (optional)")
    shipping_line1 = forms.CharField(max_length=160, required=False, label="Street address")
    shipping_line2 = forms.CharField(max_length=160, required=False, label="Apartment, unit, etc. (optional)")
    shipping_suburb = forms.CharField(max_length=80, required=False, label="Suburb")
    shipping_state = forms.ChoiceField(choices=STATE_CHOICES, required=False, label="State")
    shipping_postcode = forms.CharField(max_length=4, required=False, label="Postcode")

    billing_same = forms.BooleanField(required=False, initial=True, label="Billing address same as delivery")
    billing_line1 = forms.CharField(max_length=160, required=False, label="Street address")
    billing_line2 = forms.CharField(max_length=160, required=False, label="Apartment, unit, etc.")
    billing_suburb = forms.CharField(max_length=80, required=False, label="Suburb")
    billing_state = forms.ChoiceField(choices=STATE_CHOICES, required=False, label="State")
    billing_postcode = forms.CharField(max_length=4, required=False, label="Postcode")

    vehicle_details = forms.CharField(max_length=200, required=False, label="Your vehicle (make, model, year, variant)")
    installation_request = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False, max_length=2000,
                                           label="Installation notes")
    preferred_install_date = forms.DateField(required=False, label="Preferred fitting date",
                                             widget=forms.DateInput(attrs={"type": "date"}))
    customer_note = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False, max_length=2000,
                                    label="Order notes (optional)")
    accept_terms = forms.BooleanField(required=True, label="I agree to the terms and conditions")

    def __init__(self, *args, needs_address=True, **kwargs):
        self.needs_address = needs_address
        super().__init__(*args, **kwargs)

    def clean_phone(self):
        return clean_phone(self.cleaned_data.get("phone"))

    def _postcode(self, field):
        pc = (self.cleaned_data.get(field) or "").strip()
        if pc and not re.fullmatch(r"\d{4}", pc):
            self.add_error(field, "Australian postcodes are 4 digits.")
        return pc

    def clean(self):
        data = super().clean()
        if self.needs_address:
            for f in ("shipping_line1", "shipping_suburb", "shipping_state", "shipping_postcode"):
                if not data.get(f):
                    self.add_error(f, "Required for delivery.")
            if not data.get("shipping_name"):
                data["shipping_name"] = f"{data.get('first_name', '')} {data.get('last_name', '')}".strip()
        self._postcode("shipping_postcode")
        if data.get("billing_same"):
            for f in ("line1", "line2", "suburb", "state", "postcode"):
                data[f"billing_{f}"] = data.get(f"shipping_{f}", "")
        else:
            for f in ("billing_line1", "billing_suburb", "billing_state", "billing_postcode"):
                if not data.get(f):
                    self.add_error(f, "Required.")
            self._postcode("billing_postcode")
        return data
