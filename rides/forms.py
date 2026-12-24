from django import forms
from .models import StudentDetails,RideRequest

class StudentLoginForm(forms.ModelForm):
    class Meta:
        model = StudentDetails
        fields = ["mobile_no","hostel"]

class NewRideRequest(forms.ModelForm):
    class Meta:
        model = RideRequest
        fields = ["destination","time_slot","travel_date"]  
        widgets = {
        "travel_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    }      

class EditRideRequest(forms.ModelForm):
    class Meta:
        model = RideRequest
        fields = ["destination","time_slot","travel_date"]  
        widgets = {
        "travel_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
    }    