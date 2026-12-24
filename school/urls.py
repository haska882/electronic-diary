from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("student/", views.student_dashboard, name="student-dashboard"),
    path("teacher/", views.teacher_dashboard, name="teacher-dashboard"),
    path("grades/", views.student_grades, name="student-grades"),
    path("teacher/grades/", views.teacher_grades, name="teacher-grades"),
    path("teacher/grades/add/", views.grade_create, name="grade-create"),
    path("teacher/grades/<int:pk>/edit/", views.grade_edit, name="grade-edit"),
    path("teacher/grades/<int:pk>/delete/", views.grade_delete, name="grade-delete"),
    path("homework/", views.homework_list, name="homework"),
    path("teacher/homework/add/", views.homework_create, name="homework-create"),
    path("teacher/homework/<int:pk>/edit/", views.homework_edit, name="homework-edit"),
    path("teacher/homework/<int:pk>/delete/", views.homework_delete, name="homework-delete"),
    path("schedule/", views.schedule, name="schedule"),
    path("attendance/", views.attendance_list, name="attendance"),
    path("teacher/attendance/mark/", views.attendance_mark, name="attendance-mark"),
    path("announcements/", views.announcements, name="announcements"),
    path("teacher/announcements/add/", views.announcement_create, name="announcement-create"),
    path("students/", views.students, name="students"),
    path("profile/", views.profile, name="profile"),
]
