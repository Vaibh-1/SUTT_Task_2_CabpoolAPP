from django.db import models,transaction
from django.conf import settings
from django.utils import timezone
from django.db.models.functions import Lower
from django.core.exceptions import ValidationError
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from django.core.validators import RegexValidator
from django.db.models import Q
from django.core.mail import send_mail
import logging
logger = logging.getLogger(__name__)
# Create your models here.

class Destinations(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return f"{self.name}"
# Delhi blocks delhi from getting into the database
    class Meta:
            constraints = [
                models.UniqueConstraint(Lower("name"),
                name = "unique_destinations_only"),
            ]

class available_time_slots(models.Model):
    timeSlots = models.CharField(max_length=50)

    def __str__(self):
            return f"{self.timeSlots}"

def no_past_date(travel_date):
    if(travel_date<timezone.localdate()):
         raise ValidationError("Please use a future or present date")

class Cab(models.Model):
    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        DISPATCHED = "DISPATCHED", "Dispatched"

    driver_name = models.CharField(max_length=100)
    seats = models.PositiveIntegerField()
    destination = models.ForeignKey(Destinations, on_delete=models.PROTECT)
    travel_date = models.DateField(validators=[no_past_date])
    time_slot = models.ForeignKey(available_time_slots, on_delete=models.PROTECT)          # same as in RideRequest
    fare = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status ,default=Status.OPEN)
    dispatch_time = models.DateTimeField(default=None,blank = True,null=True)

    def __str__(self):
        return f"{self.driver_name} headed to {self.destination} on {self.travel_date} at {self.time_slot}"    
    
    def seats_filled(self):
        return self.passengers.count()

    def waiting_queue(self):
        if self.status == Cab.Status.OPEN:
            queue = RideRequest.objects.filter(status = RideRequest.Status.WAITING,
                                               travel_date = self.travel_date,destination = self.destination,
                                               time_slot = self.time_slot).order_by("user__studentdetails__joining_year","request_time","id").select_related("user__studentdetails")
            return queue
        else:
            return RideRequest.objects.none()

    def find_matches(self):
        matches = self.waiting_queue()
        matching_requests = matches[:self.seats]#only take self.seats no of passengers
        return matching_requests

    def dispatch_cabs(self):
        with transaction.atomic():
            self.refresh_from_db(from_queryset=Cab.objects.select_for_update())
            final_requests = self.find_matches().select_for_update(of=("self",))
            if self.status == Cab.Status.OPEN:
                if not final_requests:
                    return
                else:
                    self.status = Cab.Status.DISPATCHED
                    self.dispatch_time = timezone.now()
                    self.save()
                for requests in final_requests:
                    requests.status = RideRequest.Status.ASSIGNED
                    requests.cab = self
                    requests.save()
        for requests in final_requests:
            try:
                send_mail("Your Cab Request is confirmed", f"Hi {requests.user.first_name}, your cab for {self.destination} is confirmed on {self.travel_date} at {self.time_slot}.The driver name is {self.driver_name} and your fare would be {(self.fare/final_requests.count()):.2f}.Have a safe and happy journey!", None, [requests.user.email])
            except Exception:
                logger.exception("Dispatch Email failed for %s", requests.user.id)
        return final_requests


class RideRequest(models.Model):
    class Status(models.TextChoices):
        WAITING = "WAITING"
        ASSIGNED = "ASSIGNED"
        CANCEL = "CANCEL"
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    destination = models.ForeignKey(Destinations, on_delete=models.PROTECT)
    time_slot = models.ForeignKey(available_time_slots, on_delete=models.PROTECT)
    request_time = models.DateTimeField(auto_now_add=True)
    travel_date = models.DateField(validators=[no_past_date])
    status = models.CharField(max_length=20, choices=Status ,default=Status.WAITING)
    cab = models.ForeignKey(Cab, on_delete=models.SET_NULL, blank=True, related_name="passengers", null=True)


    def academic_year(self):
        today = timezone.localdate()
        try:
            year = today.year - int(self.user.email[1:5])
            if(today.month>=8): year +=1 
        except ValueError:
            return 0
        return year
    def waiting_order(self):
        if self.status == RideRequest.Status.WAITING:
            total_waiting_requests = RideRequest.objects.filter(travel_date = self.travel_date,destination = self.destination,time_slot = self.time_slot,status = RideRequest.Status.WAITING).count()
            order_in_requests = RideRequest.objects.filter(Q(user__studentdetails__joining_year__lt=self.user.studentdetails.joining_year) 
                                                           | Q(request_time__lt=self.request_time,user__studentdetails__joining_year=self.user.studentdetails.joining_year)
                                                           | Q(request_time=self.request_time,user__studentdetails__joining_year=self.user.studentdetails.joining_year,id__lt=self.id)
                                                           , status = RideRequest.Status.WAITING,travel_date = self.travel_date,destination = self.destination,time_slot = self.time_slot).count()+1
            return {"total_waiting_requests":total_waiting_requests, "order_in_requests":order_in_requests}

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields = ["destination","time_slot","travel_date","user"],

                condition = models.Q(status = "WAITING"),

                name = "one_waiting_request_per_trip_only",
            ),
        ]
@receiver(pre_delete, sender=Cab)
def changing_status_on_deletintg_cab(sender, instance, **kwargs):
     instance.passengers.update(status = RideRequest.Status.WAITING) 


class StudentDetails(models.Model):
    class Hostels(models.TextChoices):
        ASHOK = "ASHOK", "Ashok Bhawan"
        BHAGIRATH = "BHAGIRATH", "Bhagirath Bhawan"
        BUDH = "BUDH", "Budh Bhawan"
        CVR = "CVR", "CVR Bhawan"
        GANDHI = "GANDHI", "Gandhi Bhawan"
        KRISHNA = "KRISHNA", "Krishna Bhawan"
        MALVIYA = "MALVIYA", "Malviya Bhawan"
        MEERA = "MEERA", "Meera Bhawan"
        MSA = "MSA", "MSA Bhawan"
        RAM = "RAM", "Ram Bhawan"
        RANA_PRATAP = "RANA_PRATAP", "Rana Pratap Bhawan"
        SHANKAR = "SHANKAR", "Shankar Bhawan"
        SR = "SR", "Srinivasa Ramanujan Bhawan"
        VISHWAKARMA = "VISHWAKARMA", "Vishwakarma Bhawan"
        VYAS = "VYAS", "Vyas Bhawan"
    mobile_no = models.CharField(max_length=10, validators=[RegexValidator(r"^[6-9]\d{9}$", "give valid phone number")],)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    hostel = models.CharField(max_length=20, choices=Hostels)  
    joining_year = models.IntegerField()