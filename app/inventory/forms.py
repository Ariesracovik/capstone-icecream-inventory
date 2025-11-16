
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import password_validators_help_text_html
from .models import Item
from django.contrib.auth.forms import AuthenticationForm

# Report form for filtering inventory reports
class ReportForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    min_quantity = forms.IntegerField(required=False, min_value=0)
    max_quantity = forms.IntegerField(required=False, min_value=0)

# Item form for creating/editing inventory items
class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["name", "category", "stock_quantity", "price", "reorder_threshold"]


# Upload form for bulk inventory uploads
class InventoryUploadForm(forms.Form):
    file = forms.FileField(
        label="Upload CSV File",
        widget=forms.FileInput(attrs={'accept': '.csv'})
    )

    def clean_file(self):
        file = self.cleaned_data['file']
        # Check CSV file extension and content type
        if not file.name.lower().endswith('.csv'):
            raise forms.ValidationError("Only CSV files are allowed.")
        if file.content_type not in ['text/csv', 'application/vnd.ms-excel']:
            raise forms.ValidationError("Invalid file type. Please upload a valid CSV file.")

        return file


# Signup form with Bootstrap styling and UX improvements
class SignupForm(UserCreationForm):
    
    new_user_password = forms.BooleanField(
        required=False,
        initial=True,
        label="Require password change on first login"
    )
    class Meta:
        model = get_user_model()
        fields = ("username", "role", "new_user_password")  

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Django’s bullet list 
        self.fields["password1"].help_text = password_validators_help_text_html()
        self.fields["password2"].help_text = "Enter the same password again to confirm."

        # Added Bootstrap class to all inputs
        for name, field in self.fields.items():
            existing = field.widget.attrs.get("class", "")
            
            if name == "new_user_password":
                field.widget.attrs["class"] = "form-check-input"
            else:
                field.widget.attrs["class"] = (existing + " form-control").strip()

        # UX extras
        self.fields["username"].widget.attrs.setdefault("placeholder", "Choose a username")
        self.fields["password1"].widget.attrs.setdefault("autocomplete", "new-password")
        self.fields["password2"].widget.attrs.setdefault("autocomplete", "new-password")


# Login form with Bootstrap styling
class LoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "class": "form-control",
            "placeholder": "your username",
            "autofocus": "autofocus",
        })
        self.fields["password"].widget.attrs.update({
            "class": "form-control",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
        })
