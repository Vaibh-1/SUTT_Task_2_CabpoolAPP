from django import forms
from .models import StudentDetails,RideRequest,Cab,Destinations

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

class EditorAddCab(forms.ModelForm):
    class Meta:
        model = Cab
        fields = ["destination","time_slot","travel_date","seats","driver_name","fare"]
        widgets = {
            "travel_date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
        } 

class EditorAddDestination(forms.ModelForm):
    class Meta:
        model = Destinations
        fields = ["name"]