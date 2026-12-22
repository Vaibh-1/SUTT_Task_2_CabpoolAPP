from django.contrib import admin
from django import forms
# Register your models here.
from .models import Destinations, available_time_slots, Cab, RideRequest

admin.site.register(Destinations)
admin.site.register(available_time_slots)

@admin.action(description="Dispatch Selected Cabs")
def dispatch_cabs(modeladmin, request, queryset):
    queryset.update(status = Cab.Status.DISPATCHED)

@admin.action(description="Open Selected Cabs")
def open_cabs(modeladmin, request, queryset):
    queryset.update(status = Cab.Status.OPEN)

@admin.register(Cab)
class CabAdmin(admin.ModelAdmin):
    list_display = ("driver_name", "destination", "travel_date", "time_slot", "seats", "status")
    list_filter = ("destination", "travel_date", "status")
    search_fields = ("driver_name",)
    actions = [dispatch_cabs,open_cabs]

@admin.action(description="Cancel selected requests")
def cancel_requests(modeladmin, request, queryset):
    queryset.update(status = RideRequest.Status.CANCEL,cab = None)

@admin.action(description="Set selected requests to waiting")
def set_waiting(modeladmin, request, queryset):
    queryset.update(status = RideRequest.Status.WAITING,cab = None)

@admin.action(description="Set selected requests to assigned")
def set_assigned(modeladmin, request, queryset):
    queryset.update(status = RideRequest.Status.ASSIGNED)

@admin.register(RideRequest)
class RideRequestAdmin(admin.ModelAdmin):
    list_display = ("user", "destination", "time_slot", "travel_date", "status", "cab")
    list_filter = ("destination", "status", "travel_date")
    search_fields = ("user__email",)
    actions = [cancel_requests, set_waiting, set_assigned]     


    