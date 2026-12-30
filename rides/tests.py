from django.test import TestCase
from rides.models import RideRequest,Destinations,available_time_slots,StudentDetails,Cab
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.utils import timezone
from datetime import timedelta

class RideRequestTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="a", email="f20240001@pilani.bits-pilani.ac.in")
        self.destination = Destinations.objects.create(name="Delhi Airport")
        self.slot = available_time_slots.objects.create(timeSlots="Morning")
        self.trip = {
            "user": self.user,
            "destination": self.destination,
            "time_slot": self.slot,
            "travel_date": timezone.localdate() + timedelta(days=5),
        }
        RideRequest.objects.create(**self.trip)

    def test_only_one_same_request(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                RideRequest.objects.create(**self.trip) 

class CabsTests(TestCase):

    def setUp(self):
        self.destination = Destinations.objects.create(name="Delhi Airport")
        self.slot = available_time_slots.objects.create(timeSlots="Morning")
        trip = {
            "destination": self.destination,
            "time_slot": self.slot,
            "travel_date": timezone.localdate() + timedelta(days=5),
        }
        self.cab = Cab.objects.create(driver_name="Ramesh", seats=2, fare=900, **trip)

        # the most senior student asks last, on purpose
        for year in [2025, 2024, 2022]:
            user = get_user_model().objects.create_user(
                username=f"student{year}",
                email=f"f{year}0001@pilani.bits-pilani.ac.in",
            )
            StudentDetails.objects.create(
                user=user, mobile_no="9876543210", hostel="Ram", joining_year=year
            )
            RideRequest.objects.create(user=user, **trip)

    def test_preview_same_as_dispatch(self):
        self.assertEqual(list(self.cab.find_matches()),list(self.cab.dispatch_cabs()))

