from django.shortcuts import render,get_object_or_404
from django.contrib.auth.decorators import login_required,permission_required
from django.shortcuts import redirect
from django.utils import timezone
from .forms import StudentLoginForm,NewRideRequest,EditRideRequest,EditorAddCab,EditorAddDestination
from .decorators import fill_the_details_form_first
from django.db import IntegrityError,transaction
from .models import RideRequest,Cab,Destinations
from django.views.decorators.http import require_POST
from django.db.models import Count,Sum,Exists,OuterRef,ProtectedError
from django.contrib import messages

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
            filled_form.joining_year = int(request.user.email[1:5])
            filled_form.save()
            return redirect("student_page")  
    return render(request, "rides/student_login_form.html", {"form": form})

# STUDENT SIDE PAGES
# 
# NEW REQUEST

@login_required
@fill_the_details_form_first
def profile_student_view(request):
    return render(request, "rides/profile_student_view.html")

@login_required
@fill_the_details_form_first
def new_ride_request(request): 
    form = NewRideRequest()
    if request.method == "POST":
        form = NewRideRequest(request.POST)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.user = request.user
            try:
                filled_form.save()
            except IntegrityError:
                form.add_error(None, "You already have a similar request.")
                return render(request, "rides/new_ride_request.html",  {"form": form})
            return redirect("student_page")
    return render(request, "rides/new_ride_request.html",  {"form": form})    

# MY REQUEST

@login_required
@fill_the_details_form_first
def my_requests(request):
    ride_requests = RideRequest.objects.filter(user = request.user).select_related("destination","time_slot").order_by("travel_date")
    return render(request, "rides/my_requests.html", {"ride_requests": ride_requests})

# EDIT THE REQUEST

@login_required
@fill_the_details_form_first
@transaction.atomic
def edit_requests(request, request_id):
    instanc = get_object_or_404(RideRequest.objects.filter(user = request.user).select_for_update(), id=request_id, status=RideRequest.Status.WAITING)
    form = EditRideRequest(instance=instanc)
    if request.method == "POST":
        form = EditRideRequest(request.POST,instance=instanc)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.user = request.user
            if form.has_changed():
                filled_form.request_time = timezone.now()
            try:
                with transaction.atomic():
                    filled_form.save()
            except IntegrityError:
                form.add_error(None, "You already have a similar request.")
                return render(request, "rides/edit_request.html",  {"form": form})
            return redirect("my_requests")
    return render(request, "rides/edit_request.html",  {"form": form})   

# CANCEL THE REQUEST

@login_required
@fill_the_details_form_first
@require_POST
@transaction.atomic
def cancel_request(request,request_id):
    cancelled = get_object_or_404(RideRequest.objects.filter(user = request.user).select_for_update(), id=request_id, status=RideRequest.Status.WAITING)
    cancelled.status = RideRequest.Status.CANCEL
    cancelled.save()
    return redirect("my_requests")

# MYCAB

@login_required
@fill_the_details_form_first
def my_cab(request,cab_id):
    mycab = get_object_or_404(Cab, id=cab_id,passengers__user = request.user)
    Passengers = mycab.passengers.select_related("user__studentdetails")
    fare_share = mycab.fare/Passengers.count()
    return render(request, "rides/my_cab.html", {"cab":mycab,"passengers":Passengers,"fare_share":fare_share})

# TRIP BOARD

@login_required
@fill_the_details_form_first
def trip_board(request):
    cabs = Cab.objects.filter(travel_date__gte=timezone.localdate()).select_related("destination","time_slot").order_by("travel_date").annotate(filled=Count("passengers"))
    waiting_trips = RideRequest.objects.filter(travel_date__gte=timezone.localdate(),status=RideRequest.Status.WAITING).values("destination__name", "time_slot__timeSlots", "travel_date").annotate(total=Count("id")).order_by("travel_date")
    return render(request, "rides/trip_board.html", {"cabs":cabs,"waiting_trips": waiting_trips})

# CORDINATOR PAGES

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def coordinator_page(request):
    cabs = Cab.objects.filter(travel_date__gte=timezone.localdate()).select_related("destination","time_slot").order_by("travel_date").annotate(filled=Count("passengers"))
    return render(request, "rides/coordinator.html", {"cabs":cabs})


@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def find_matches(request,cab_id):
    cab = get_object_or_404(Cab, id=cab_id)
    matches = cab.find_matches()
    return render(request, "rides/find_matches.html", {"cab":cab ,"matches":matches})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
@require_POST
def dispatch_cab(request,cab_id):
    cab = get_object_or_404(Cab, id=cab_id)
    dispatch = cab.dispatch_cabs()
    if dispatch:
        messages.success(request, "Cab Dispatched")
    else:
        messages.error(request, "Cab was not Dispatched(unable to find matches)")
    return redirect("coordinator_page")

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def cab_list(request):
    cabs = Cab.objects.filter(travel_date__gte=timezone.localdate()).select_related("destination","time_slot").order_by("travel_date").annotate(filled=Count("passengers"))
    return render(request, "rides/cab_list.html", {"cabs":cabs})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
@transaction.atomic
def edit_cab(request,cab_id):
    instanc = get_object_or_404(Cab.objects.filter(id=cab_id, status=Cab.Status.OPEN).select_for_update())
    form = EditorAddCab(instance=instanc)
    if request.method == "POST":
        form = EditorAddCab(request.POST,instance=instanc)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.save()
            return redirect("cab_list")
    return render(request, "rides/cab_form.html", {"form":form})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def add_cab(request):
    form = EditorAddCab()
    if request.method == "POST":
        form = EditorAddCab(request.POST)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.save()
            return redirect("cab_list")
    return render(request, "rides/cab_form.html", {"form":form})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
@require_POST
@transaction.atomic
def delete_cab(request,cab_id):
    cab = get_object_or_404(Cab.objects.filter(id = cab_id,status = Cab.Status.OPEN).select_for_update())
    cab.delete()
    return redirect("cab_list")

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def dashboard(request):
    cab_dispatched_today = Cab.objects.filter(dispatch_time__date = timezone.localdate()).count()
    free_seats = Cab.objects.filter(travel_date__gte=timezone.localdate(),status = Cab.Status.OPEN).aggregate(total=Sum("seats"))["total"] or 0
    waiting_requests = RideRequest.objects.filter(status = RideRequest.Status.WAITING,travel_date__gte=timezone.localdate()).values("destination__name", "time_slot__timeSlots", "travel_date").annotate(total=Count("id")).order_by("travel_date")
    #trips with cabs
    trips_with_cab = Cab.objects.filter(status = Cab.Status.OPEN,travel_date__gte=timezone.localdate(),destination = OuterRef("destination"),time_slot = OuterRef("time_slot"),travel_date = OuterRef("travel_date"))
    trips_without_cab = RideRequest.objects.filter(~Exists(trips_with_cab), status = RideRequest.Status.WAITING,travel_date__gte=timezone.localdate()).values("destination__name", "time_slot__timeSlots", "travel_date").annotate(total=Count("id")).order_by("travel_date")
    return render(request, "rides/dashboard.html",{"cabs_dispatched_today": cab_dispatched_today,"waiting_requests":waiting_requests,"free_seats":free_seats,"trips_without_cab":trips_without_cab})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def destinations(request):
    destinations = Destinations.objects.filter()
    return render(request, "rides/destinations.html",{"destinations": destinations})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def edit_destination(request,destination_id):
    instanc = get_object_or_404(Destinations.objects.filter(id=destination_id))
    form = EditorAddDestination(instance=instanc)
    if request.method == "POST":
        form = EditorAddDestination(request.POST,instance=instanc)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.save()
            return redirect("destinations")
    return render(request, "rides/edit_destination.html", {"form":form})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
def add_destination(request):
    form = EditorAddDestination()
    if request.method == "POST":
        form = EditorAddDestination(request.POST)
        if(form.is_valid()):
            filled_form = form.save(commit=False)
            filled_form.save()
            return redirect("destinations")
    return render(request, "rides/edit_destination.html", {"form":form})

@login_required
@permission_required("rides.delete_cab", raise_exception=True)
@require_POST
def delete_destination(request,destination_id):
    destination = get_object_or_404(Destinations,id = destination_id)
    try:
        destination.delete()
        messages.success(request,"The destination was removed")
    except ProtectedError:
        messages.error(request,"This destination has cabs or requests")
    return redirect("destinations")