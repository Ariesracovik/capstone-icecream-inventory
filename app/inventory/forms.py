<<<<<<< HEAD
from django import forms

class ReportForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    min_quantity = forms.IntegerField(required=False, min_value=0)
    max_quantity = forms.IntegerField(required=False, min_value=0)
=======
from django import forms
from .models import Flavor

class FlavorForm(forms.ModelForm):
    class Meta:
        model = Flavor
        fields = ["name", "sku", "units_in_stock", "unit_cost", "reorder_level", "is_active"]
>>>>>>> 16ceec9bbf4144889fcc3830a768fc8240eff522
