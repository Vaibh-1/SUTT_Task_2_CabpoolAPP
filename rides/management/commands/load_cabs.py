import json
from django.core.management.base import BaseCommand
from rides.models import Cab,Destinations,available_time_slots
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

class Command(BaseCommand):
    help = "Load cabs from a JSON file"

    def add_arguments(self, parser):
        parser.add_argument("json_file", type=str)


    def handle(self, *args, **options):

        with open(options['json_file']) as f:
            data_list = json.load(f)


        for data in data_list:
            try:
                dest = Destinations.objects.get(name=data["destination"])
                time_slot = available_time_slots.objects.get(timeSlots=data["time_slot"])
                #Creating the row as a data model
                cab_data = {
                        "driver_name": data["driver_name"],
                        "seats": data["seats"],
                        "destination": dest,
                        "travel_date": data["travel_date"],
                        "time_slot": time_slot,
                        "fare": float(str(data["fare"])),
                        "status": data.get("status", Cab.Status.OPEN),                   
                }
                cab = Cab(**cab_data)
                cab.full_clean()
                with transaction.atomic():
                    _, created = Cab.objects.get_or_create(
                        driver_name=cab.driver_name,
                        destination=dest,
                        time_slot=time_slot,
                        travel_date=cab.travel_date,
                        defaults={
                            "seats": cab.seats,
                            "fare": cab.fare,
                            "status": cab.status,
                        }
                    )

            except (ValueError,KeyError,Destinations.DoesNotExist,available_time_slots.DoesNotExist,ValidationError) as e:
                self.stdout.write(self.style.WARNING(f"The row {data} is wrong becuase {e}")) 
        self.stdout.write(self.style.SUCCESS("done"))
