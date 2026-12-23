from django.shortcuts import render

# Create your views here.
def bits_login_only(request):
    return render(request, "rides/bits_only.html")

def home(request):
    return render(request, "rides/home.html")