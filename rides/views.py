from django.shortcuts import render
from django.contrib.auth.decorators import login_required,permission_required
from django.shortcuts import redirect

# Create your views here.
def bits_login_only(request):
    return render(request, "rides/bits_only.html")

def home(request):
    return render(request, "rides/home.html")

@login_required
def student_page(request):
    return render(request, "rides/student.html")

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def coordinator_page(request):
    return render(request, "rides/coordinator.html")

@login_required
def after_login(request):
    if request.user.has_perm("rides.delete_cab"):
        return redirect("coordinator_page")
    else:
        return redirect("student_page")
