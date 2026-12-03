from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User

from .models import UserProfile


class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=80, required=False)

    class Meta:
        model = User
        fields = ('username', 'email', 'first_name')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'af-input'


class StyledLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'af-input'


class ProfileUpdateForm(forms.ModelForm):
    first_name = forms.CharField(max_length=80, required=False)
    email = forms.EmailField(required=True)

    class Meta:
        model = UserProfile
        fields = ('bio', 'avatar_color', 'avatar_image', 'preferred_theme', 'preferred_language')
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'class': 'af-input'}),
            'avatar_color': forms.TextInput(attrs={'type': 'color', 'class': 'af-color-input'}),
            'preferred_theme': forms.Select(attrs={'class': 'af-input'}),
            'preferred_language': forms.Select(
                choices=[
                    ('Japanese (English Sub)', 'Japanese (English Sub)'),
                    ('English Dub', 'English Dub'),
                    ('Japanese (Español Sub)', 'Japanese (Español Sub)'),
                ],
                attrs={'class': 'af-input'},
            ),
        }

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            self.fields['first_name'].initial = user.first_name
            self.fields['email'].initial = user.email
        self.fields['first_name'].widget.attrs['class'] = 'af-input'
        self.fields['email'].widget.attrs['class'] = 'af-input'
        self.fields['avatar_image'].widget.attrs['class'] = 'af-input'
