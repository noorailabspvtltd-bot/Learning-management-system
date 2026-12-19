from rest_framework.routers import DefaultRouter
from .views import (
    PracticeCourseViewSet,
    LessonViewSet,
    LessonProgressViewSet
)

router = DefaultRouter()

router.register(r"courses", PracticeCourseViewSet, basename="practice-course")
router.register(r"lessons", LessonViewSet, basename="lesson")
router.register(r"progress", LessonProgressViewSet, basename="lesson-progress")

urlpatterns = router.urls