from django.contrib import admin

# Register your models here.
from .models import Destinations, available_time_slots, Cab, RideRequest

admin.site.register(Destinations)
admin.site.register(available_time_slots)
admin.site.register(Cab)
admin.site.register(RideRequest)