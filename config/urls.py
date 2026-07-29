"""Root URL configuration."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("tracker.urls")),
]

if settings.DEBUG:
    # Serve uploaded meal photos with the dev server.
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
