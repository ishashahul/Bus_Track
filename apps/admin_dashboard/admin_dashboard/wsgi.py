"""WSGI config for PyTransit Admin Dashboard."""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "admin_dashboard.settings")
application = get_wsgi_application()
