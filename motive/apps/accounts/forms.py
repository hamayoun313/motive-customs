from django import forms
from django.contrib.auth import password_validation
from django.contrib.auth.forms import PasswordResetForm
from django.utils import timezone

from apps.notifications import emails
from apps.vehicles.models import Generation, Make, VehicleModel

from .models import Address, SavedVehicle, User


class LoginForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email", "autofocus": True}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))


class MFACodeForm(forms.Form):
    code = forms.CharField(label="6-digit code", max_length=8,
                           widget=forms.TextInput(attrs={"inputmode": "numeric", "autocomplete": "one-time-code",
                                                         "autofocus": True, "pattern": "[0-9 ]*"}))


class RegisterForm(forms.Form):
    first_name = forms.CharField(max_length=80, widget=forms.TextInput(attrs={"autocomplete": "given-name"}))
    last_name = forms.CharField(max_length=80, widget=forms.TextInput(attrs={"autocomplete": "family-name"}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={"autocomplete": "email"}))
    phone = forms.CharField(max_length=40, required=False, widget=forms.TextInput(attrs={"autocomplete": "tel"}))
    password1 = forms.CharField(label="Password", widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}),
                                help_text="At least 10 characters. Avoid common passwords.")
    password2 = forms.CharField(label="Confirm password",
                                widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    marketing_consent = forms.BooleanField(required=False, label="Email me news and offers (optional)")
    website = forms.CharField(required=False)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email already exists. Try signing in or resetting "
                                        "your password.")
        return email

    def clean(self):
        data = super().clean()
        if data.get("website"):
            raise forms.ValidationError("Invalid submission.")
        p1, p2 = data.get("password1"), data.get("password2")
        if p1 and p2 and p1 != p2:
            self.add_error("password2", "Passwords don't match.")
        if p1:
            user = User(email=data.get("email", ""), first_name=data.get("first_name", ""),
                        last_name=data.get("last_name", ""))
            try:
                password_validation.validate_password(p1, user)
            except forms.ValidationError as e:
                self.add_error("password1", e)
        return data

    def save(self):
        d = self.cleaned_data
        return User.objects.create_user(
            d["email"], d["password1"], first_name=d["first_name"], last_name=d["last_name"], phone=d["phone"],
            marketing_consent=d["marketing_consent"],
            marketing_consent_at=timezone.now() if d["marketing_consent"] else None)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "phone", "marketing_consent"]
        labels = {"marketing_consent": "Email me news and offers"}

    def save(self, commit=True):
        user = super().save(commit=False)
        if "marketing_consent" in self.changed_data:
            user.marketing_consent_at = timezone.now() if user.marketing_consent else None
        if commit:
            user.save()
        return user


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        fields = ["label", "full_name", "company", "line1", "line2", "suburb", "state", "postcode", "phone",
                  "is_default"]
        labels = {"is_default": "Use as my default address"}

    def clean_postcode(self):
        pc = self.cleaned_data["postcode"].strip()
        if not (pc.isdigit() and len(pc) == 4):
            raise forms.ValidationError("Enter a 4-digit Australian postcode.")
        return pc


class VehicleForm(forms.ModelForm):
    make = forms.ModelChoiceField(queryset=Make.objects.filter(is_active=True), empty_label="Manufacturer")
    model = forms.ModelChoiceField(queryset=VehicleModel.objects.filter(is_active=True).select_related("make"),
                                   empty_label="Model")
    generation = forms.ModelChoiceField(queryset=Generation.objects.filter(is_active=True), required=False,
                                        empty_label="Generation (optional)")

    class Meta:
        model = SavedVehicle
        fields = ["make", "model", "generation", "year", "nickname", "is_primary"]
        labels = {"is_primary": "This is my main vehicle"}

    def clean(self):
        data = super().clean()
        make, model, gen, year = data.get("make"), data.get("model"), data.get("generation"), data.get("year")
        if make and model and model.make_id != make.pk:
            self.add_error("model", "That model doesn't belong to the selected manufacturer.")
        if gen and model and gen.model_id != model.pk:
            self.add_error("generation", "That generation doesn't belong to the selected model.")
        if year and not (1950 <= year <= timezone.now().year + 1):
            self.add_error("year", "Enter a valid year.")
        return data


class LoggedPasswordResetForm(PasswordResetForm):
    """Sends reset emails through the platform email log instead of Django's bare send_mail."""

    def send_mail(self, subject_template_name, email_template_name, context, from_email, to_email,
                  html_email_template_name=None):
        ctx = {"reset_path": f"/account/reset/{context['uid']}/{context['token']}/", "user": context["user"]}
        emails.send("password_reset", to_email, "Reset your Motive Customs password", ctx, context["user"])
