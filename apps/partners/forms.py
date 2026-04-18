from django import forms

from .models import Partner


class PartnerForm(forms.ModelForm):
    class Meta:
        model = Partner
        fields = [
            'name',
            'legal_name',
            'logo',
            'email',
            'phone',
            'address',
            'city',
            'zip_code',
            'country',
            'notes',
        ]
        widgets = {
            'name': forms.TextInput(attrs={'class': 'partner-field', 'placeholder': 'Nom affiché'}),
            'legal_name': forms.TextInput(attrs={'class': 'partner-field', 'placeholder': 'Raison sociale'}),
            'logo': forms.ClearableFileInput(
                attrs={
                    'class': 'partner-field-file',
                    'accept': 'image/png,image/jpeg,image/webp,image/svg+xml',
                }
            ),
            'email': forms.EmailInput(attrs={'class': 'partner-field', 'placeholder': 'email@exemple.com'}),
            'phone': forms.TextInput(attrs={'class': 'partner-field', 'placeholder': '+229 …'}),
            'address': forms.Textarea(attrs={'class': 'partner-field', 'rows': 3, 'placeholder': 'Adresse complète'}),
            'city': forms.TextInput(attrs={'class': 'partner-field'}),
            'zip_code': forms.TextInput(attrs={'class': 'partner-field'}),
            'country': forms.TextInput(attrs={'class': 'partner-field'}),
            'notes': forms.Textarea(attrs={'class': 'partner-field', 'rows': 4, 'placeholder': 'Notes internes'}),
        }
