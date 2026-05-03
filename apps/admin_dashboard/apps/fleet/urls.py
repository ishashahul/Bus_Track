"""Fleet URL patterns."""
from django.urls import path
from apps.fleet import views

app_name = "fleet"

urlpatterns = [
    path("", views.live_map, name="live_map"),
    path("buses/", views.bus_list, name="bus_list"),
    path("assignments/", views.assignment_list, name="assignment_list"),
    path("incidents/", views.incident_list, name="incident_list"),
    path("notifications/", views.notification_list, name="notification_list"),
    path("signup/", views.signup, name="signup"),
    path("api/positions/", views.live_positions_json, name="live_positions_json"),
]
