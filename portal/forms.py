from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from .models import Job

class StudentRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    cgpa = forms.FloatField(required=True)
    experience = forms.CharField(required=False)
    resume = forms.FileField(required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

class CompanyRegisterForm(UserCreationForm):
    email = forms.EmailField(required=True)
    company_name = forms.CharField(required=True)
    website = forms.URLField(required=False)

    class Meta:
        model = User
        fields = ['username', 'email', 'password1', 'password2']

class JobForm(forms.ModelForm):
    class Meta:
        model = Job
        fields = ['title', 'description', 'min_cgpa', 'experience_required']
        widgets = {
            'description': forms.Textarea(attrs={'rows':4}),
        }
 