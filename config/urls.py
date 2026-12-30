"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from rides import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path("accounts/",include("allauth.urls")),
    path("", views.home, name="home"),
    path("bits-only/", views.bits_login_only, name="bits_login_only"),
    path("student/",views.student_page,name = "student_page"),
    path("coordinator/",views.coordinator_page,name = "coordinator_page"),   
    path("after_login/",views.after_login,name = "after_login"),
    path("student_details/",views.student_login_form,name = "student_details"),
    path("profile_student_view/",views.profile_student_view,name = "profile_student_view"),
    path("new_request/",views.new_ride_request,name = "new_ride_request"),
    path("my_requests/",views.my_requests,name = "my_requests"),
    path("my_requests/<int:request_id>/edit/", views.edit_requests, name="edit_requests"),
    path("my_requests/<int:request_id>/cancel/", views.cancel_request, name="cancel_request"),
    path("my_cab/<int:cab_id>/", views.my_cab, name="my_cab"),
    path("trip_board/", views.trip_board, name="trip_board"),
    path("find_matches/<int:cab_id>/",views.find_matches, name="find_matches"),
    path("dispatch_cab/<int:cab_id>/",views.dispatch_cab, name="dispatch_cab"),
    path("cab_list/",views.cab_list, name="cab_list"),
    path("add_cab/",views.add_cab, name="add_cab"),
    path("edit_cab/<int:cab_id>/",views.edit_cab, name="edit_cab"),
    path("delete_cab/<int:cab_id>/",views.delete_cab, name="delete_cab"),
    path("dashboard/",views.dashboard,name="dashboard"),
    path("destinations/",views.destinations,name = "destinations"),
    path("add_destination/",views.add_destination, name="add_destination"),
    path("edit_destination/<int:destination_id>/",views.edit_destination, name="edit_destination"),
    path("delete_destination/<int:destination_id>/",views.delete_destination, name="delete_destination"),    
]
