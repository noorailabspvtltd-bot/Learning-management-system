from django.contrib import admin
from .models import PracticeCourse, Lesson, LessonProgress

admin.site.register(PracticeCourse)
admin.site.register(Lesson)
admin.site.register(LessonProgress)