from django import forms
from .models import StudentDetails

class StudentLoginForm(forms.ModelForm):
    class Meta:
        model = StudentDetails
        fields = ["mobile_no","hostel"]