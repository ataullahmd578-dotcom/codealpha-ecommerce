from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Order


class RegistrationForm(UserCreationForm):
    """Customer sign-up form with name and email fields."""

    first_name = forms.CharField(max_length=80, required=True)
    last_name = forms.CharField(max_length=80, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email


class CheckoutForm(forms.ModelForm):
    """Shipping and payment form used during order placement."""

    class Meta:
        model = Order
        fields = (
            'full_name',
            'email',
            'phone',
            'address_line',
            'city',
            'state',
            'postal_code',
            'country',
            'payment_method',
            'notes',
        )
        widgets = {
            'payment_method': forms.RadioSelect,
            'notes': forms.Textarea(attrs={'rows': 2, 'placeholder': 'Optional delivery instructions'}),
        }
