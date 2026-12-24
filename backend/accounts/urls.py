from django.urls import path

from .views import MeView, TrainerListView

urlpatterns = [
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("trainers/", TrainerListView.as_view(), name="trainer-list"),
]
