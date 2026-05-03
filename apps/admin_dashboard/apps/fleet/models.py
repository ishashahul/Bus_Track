"""
Fleet app — Django models.
These are read-only views of the same PostgreSQL tables managed by Alembic.
We set managed=False so Django doesn't try to alter these tables.
"""
from django.db import models


class Bus(models.Model):
    bus_number = models.CharField(max_length=50, unique=True)
    license_plate = models.CharField(max_length=20, null=True, blank=True)
    capacity = models.IntegerField(default=50)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "buses"
        managed = True

    def __str__(self):
        return self.bus_number


class Route(models.Model):
    name = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    route_code = models.CharField(max_length=50, unique=True)
    color = models.CharField(max_length=7, default="#3B82F6")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "routes"
        managed = True

    def __str__(self):
        return f"{self.route_code} — {self.name}"


class Stop(models.Model):
    name = models.CharField(max_length=255)
    latitude = models.FloatField()
    longitude = models.FloatField()
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name="stops")
    sequence_order = models.IntegerField()
    avg_dwell_seconds = models.IntegerField(default=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "stops"
        managed = True

    def __str__(self):
        return f"#{self.sequence_order} {self.name}"


class Trip(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE)
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True)
    status = models.CharField(max_length=20, default="scheduled")
    scheduled_start = models.DateTimeField(null=True, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "trips"
        managed = True

    def __str__(self):
        return f"Trip {self.id} — {self.route.name}"


class TransitUser(models.Model):
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255, null=True, blank=True)
    role = models.CharField(max_length=50, default="passenger")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "users"
        managed = True

    def __str__(self):
        return self.full_name or self.email


class DriverAssignment(models.Model):
    driver = models.ForeignKey(TransitUser, on_delete=models.CASCADE)
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE)
    route = models.ForeignKey(Route, on_delete=models.CASCADE)
    is_active = models.BooleanField(default=True)
    assigned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "driver_assignments"
        managed = True


class IncidentReport(models.Model):
    trip = models.ForeignKey(Trip, on_delete=models.SET_NULL, null=True, blank=True)
    driver = models.ForeignKey(TransitUser, on_delete=models.SET_NULL, null=True, blank=True)
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True)
    incident_type = models.CharField(max_length=30)
    severity = models.CharField(max_length=20, default="high")
    status = models.CharField(max_length=20, default="open")
    title = models.CharField(max_length=255)
    description = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "incident_reports"
        managed = True


class Notification(models.Model):
    type = models.CharField(max_length=50)
    priority = models.CharField(max_length=20, default="normal")
    title = models.CharField(max_length=255)
    message = models.TextField()
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True)
    bus = models.ForeignKey(Bus, on_delete=models.SET_NULL, null=True, blank=True)
    incident = models.ForeignKey(IncidentReport, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        managed = True
