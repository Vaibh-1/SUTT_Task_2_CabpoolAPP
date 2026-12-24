from django.shortcuts import render
from django.contrib.auth.decorators import login_required,permission_required
from django.shortcuts import redirect
from .forms import StudentLoginForm
from .decorators import fill_the_details_form_first

# Create your views here.
def bits_login_only(request):
    return render(request, "rides/bits_only.html")

def home(request):
    return render(request, "rides/home.html")

@login_required
@fill_the_details_form_first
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
        if hasattr(request.user, "studentdetails"):
            return redirect("student_page")
        else:
            return redirect("student_details")

@login_required
def student_login_form(request):
    instanc = getattr(request.user, "studentdetails", None)
    form = StudentLoginForm(instance=instanc)
    if request.method =="POST":
        form = StudentLoginForm(request.POST,instance=instanc)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.user = request.user
            filled_form.save()
            return redirect("student_page")  
    return render(request, "rides/student_login_form.html", {"form": form})
    