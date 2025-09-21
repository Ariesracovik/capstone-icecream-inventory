from django import forms

class ReportForm(forms.Form):
    start_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    end_date = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    min_quantity = forms.IntegerField(required=False, min_value=0)
    max_quantity = forms.IntegerField(required=False, min_value=0)
