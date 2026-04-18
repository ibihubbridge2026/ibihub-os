from django import forms

from .models import CompanyConfig


class CompanyConfigForm(forms.ModelForm):
    class Meta:
        model = CompanyConfig
        fields = [
            'legal_name',
            'trading_name',
            'slogan',
            'address',
            'city',
            'country',
            'phone',
            'email',
            'website',
            'iban',
            'bic',
            'capital_social',
            'legal_mentions',
        ]
        widgets = {
            'legal_name': forms.TextInput(attrs={'class': 'form-input'}),
            'trading_name': forms.TextInput(attrs={'class': 'form-input'}),
            'slogan': forms.TextInput(attrs={'class': 'form-input'}),
            'address': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 3}),
            'city': forms.TextInput(attrs={'class': 'form-input'}),
            'country': forms.TextInput(attrs={'class': 'form-input'}),
            'phone': forms.TextInput(attrs={'class': 'form-input'}),
            'email': forms.EmailInput(attrs={'class': 'form-input'}),
            'website': forms.URLInput(attrs={'class': 'form-input'}),
            'iban': forms.TextInput(attrs={'class': 'form-input'}),
            'bic': forms.TextInput(attrs={'class': 'form-input'}),
            'capital_social': forms.TextInput(attrs={'class': 'form-input'}),
            'legal_mentions': forms.Textarea(attrs={'class': 'form-textarea', 'rows': 4}),
        }
