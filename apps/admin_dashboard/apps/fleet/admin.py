from django.contrib import admin
from apps.fleet.models import Bus, Route, Stop, Trip

@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ("bus_number", "license_plate", "capacity", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("bus_number", "license_plate")

@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ("route_code", "name", "color", "is_active")
    list_filter = ("is_active",)
    search_fields = ("name", "route_code")

@admin.register(Stop)
class StopAdmin(admin.ModelAdmin):
    list_display = ("name", "route", "sequence_order", "latitude", "longitude")
    list_filter = ("route",)
    search_fields = ("name",)

@admin.register(Trip)
class TripAdmin(admin.ModelAdmin):
    list_display = ("id", "route", "bus", "status", "scheduled_start")
    list_filter = ("status", "route")
