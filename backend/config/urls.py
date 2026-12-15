from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(url="http://localhost:5173/students/", permanent=False)),
    path("admin/", admin.site.urls),
    path("api/", include("students.urls")),
    path("api/", include("assignments.urls")),
    path("api/", include("batches.urls")),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
