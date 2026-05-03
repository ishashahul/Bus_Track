"""Root URL configuration for PyTransit Admin Dashboard."""
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("django-admin/", admin.site.urls),
    path("accounts/", include("django.contrib.auth.urls")),
    path("", lambda r: __import__('django.shortcuts').shortcuts.redirect('fleet/')),
    path("fleet/", include("apps.fleet.urls")),
    path("analytics/", include("apps.analytics.urls")),
]
