from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.core.exceptions import ValidationError
from .models import UserProfile

class CustomAuthenticationForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        if not user.is_active:
            raise ValidationError(
                "La cuenta ha sido borrada por el admin.",
                code='inactive',
            )
        super().confirm_login_allowed(user)

class CustomSignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, label="Correo Electrónico")
    document_type = forms.ChoiceField(choices=UserProfile.DOC_TYPES, label="Tipo de Documento")
    document_number = forms.CharField(max_length=20, required=True, label="Número de Documento")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('username', 'email')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        if commit:
            user.save()
            UserProfile.objects.create(
                user=user,
                document_type=self.cleaned_data['document_type'],
                document_number=self.cleaned_data['document_number']
            )
        return user

class CustomUserEditForm(forms.ModelForm):
    first_name = forms.CharField(max_length=30, required=False, label="Nombres")
    last_name = forms.CharField(max_length=30, required=False, label="Apellidos")
    email = forms.EmailField(required=True, label="Correo Electrónico")
    
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email')
