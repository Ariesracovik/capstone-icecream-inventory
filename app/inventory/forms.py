
from django import forms
from .models import Flavor
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model

class ReportForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    min_quantity = forms.IntegerField(required=False, min_value=0)
    max_quantity = forms.IntegerField(required=False, min_value=0)


class FlavorForm(forms.ModelForm):
    class Meta:
        model = Flavor
        fields = ["name", "sku", "units_in_stock", "unit_cost", "reorder_level", "is_active"]




class SignupForm(UserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ("username",)

from .models import Item

class ItemForm(forms.ModelForm):
    class Meta:
        model = Item
        fields = ["name", "category", "stock_quantity", "price", "reorder_threshold"]