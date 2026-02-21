from django import forms
from django.contrib.auth.forms import AuthenticationForm
from .models import *

class RegisterForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput)
    repeat_password = forms.CharField(widget=forms.PasswordInput)

    class Meta:
        model = User
        fields = ('username', 'mail', 'password')


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='username')


class CategoriaForm(forms.ModelForm):
    class Meta:
        model = category
        fields = ('name', 'description')
        widgets = {
            'name': forms.TextInput(attrs={'class': 'input','placeholder': 'Nombre de la categoría',}),
            'description': forms.Textarea(attrs={'class': 'textarea','placeholder': 'Descripción detallada (opcional)','rows': 3,}),
        }