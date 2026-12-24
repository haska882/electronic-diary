from datetime import date, time

from django.test import TestCase
from django.urls import reverse

from .models import Attendance, Grade, Homework, Lesson, SchoolClass, StudentProfile, Subject, TeachingAssignment, User


class DiaryAccessTests(TestCase):
    def setUp(self):
        self.school_class = SchoolClass.objects.create(name="7А", academic_year="2026–2027")
        self.other_class = SchoolClass.objects.create(name="7Б", academic_year="2026–2027")
        self.math = Subject.objects.create(name="Математика")
        self.history = Subject.objects.create(name="История")
        self.teacher = User.objects.create_user(username="teacher", password="safe-pass-123", role=User.Role.TEACHER, first_name="Ирина", last_name="Петрова")
        self.other_teacher = User.objects.create_user(username="other", password="safe-pass-123", role=User.Role.TEACHER)
        self.student_user = User.objects.create_user(username="student", password="safe-pass-123", role=User.Role.STUDENT, first_name="Анна", last_name="Иванова")
        self.other_student_user = User.objects.create_user(username="student2", password="safe-pass-123", role=User.Role.STUDENT)
        self.student = StudentProfile.objects.create(user=self.student_user, school_class=self.school_class)
        self.other_student = StudentProfile.objects.create(user=self.other_student_user, school_class=self.other_class)
        TeachingAssignment.objects.create(teacher=self.teacher, school_class=self.school_class, subject=self.math)
        TeachingAssignment.objects.create(teacher=self.teacher, school_class=self.other_class, subject=self.history)
        self.grade = Grade.objects.create(student=self.student, teacher=self.teacher, subject=self.math, value=4, grade_type=Grade.GradeType.TEST, comment="Хорошо")

    def test_login_redirects_to_role_dashboard(self):
        response = self.client.post(reverse("login"), {"username": "student", "password": "safe-pass-123"})
        self.assertRedirects(response, reverse("student-dashboard"))
        self.assertEqual(self.client.get(reverse("student-dashboard")).status_code, 200)

    def test_student_cannot_access_teacher_actions(self):
        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(reverse("grade-create")).status_code, 403)
        self.assertEqual(self.client.post(reverse("grade-create"), {"value": 5}).status_code, 403)
        self.assertEqual(self.client.post(reverse("grade-edit", args=[self.grade.pk]), {"value": 2}).status_code, 403)
        self.assertEqual(self.client.post(reverse("grade-delete", args=[self.grade.pk]), {}).status_code, 403)

    def test_student_sees_only_own_grades_and_average_is_computed(self):
        Grade.objects.create(student=self.other_student, teacher=self.other_teacher, subject=self.history, value=2)
        Grade.objects.create(student=self.student, teacher=self.teacher, subject=self.math, value=2)
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("student-grades"))
        self.assertContains(response, "Средний балл")
        self.assertAlmostEqual(response.context["average"], 3.0)
        self.assertNotContains(response, "student2")
        self.assertEqual(response.context["grades"].count(), 2)

    def test_teacher_can_add_grade_for_assigned_class_and_subject(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("grade-create"), {"student": self.student.pk, "subject": self.math.pk, "value": "5", "grade_type": "oral", "comment": "Отлично"})
        self.assertRedirects(response, reverse("teacher-grades"))
        self.assertTrue(Grade.objects.filter(student=self.student, value=5, teacher=self.teacher).exists())

    def test_teacher_cannot_add_grade_outside_assignment_pair(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("grade-create"), {"student": self.student.pk, "subject": self.history.pk, "value": "5", "grade_type": "oral", "comment": ""})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "одного из ваших назначений")
        self.assertFalse(Grade.objects.filter(student=self.student, subject=self.history).exists())

    def test_teacher_cannot_open_another_class_grade_for_edit(self):
        foreign = Grade.objects.create(student=self.other_student, teacher=self.other_teacher, subject=self.history, value=3)
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(reverse("grade-edit", args=[foreign.pk])).status_code, 404)

    def test_teacher_can_create_homework_only_for_assignment_pair(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse("homework-create"), {"title": "Упражнения", "description": "Стр. 15", "school_class": self.school_class.pk, "subject": self.math.pk, "deadline": "2027-01-15"})
        self.assertRedirects(response, reverse("homework"))
        self.assertTrue(Homework.objects.filter(title="Упражнения", teacher=self.teacher).exists())

    def test_schedule_is_limited_to_students_class(self):
        lesson = Lesson.objects.create(school_class=self.school_class, subject=self.math, teacher=self.teacher, weekday=0, lesson_number=1, start_time=time(9), end_time=time(9, 45), classroom="12")
        Lesson.objects.create(school_class=self.other_class, subject=self.history, teacher=self.other_teacher, weekday=0, lesson_number=1, start_time=time(9), end_time=time(9, 45), classroom="14")
        self.client.force_login(self.student_user)
        response = self.client.get(reverse("schedule"))
        self.assertContains(response, "Математика")
        self.assertNotContains(response, "История")
        self.assertEqual(response.status_code, 200)

    def test_attendance_mark_updates_existing_unique_record(self):
        lesson = Lesson.objects.create(school_class=self.school_class, subject=self.math, teacher=self.teacher, weekday=0, lesson_number=1, start_time=time(9), end_time=time(9, 45))
        self.client.force_login(self.teacher)
        url = reverse("attendance-mark")
        payload = {"lesson": lesson.pk, "student": self.student.pk, "lesson_date": "2026-12-21", "status": "absent", "comment": ""}
        self.assertRedirects(self.client.post(url, payload), reverse("attendance"))
        payload["status"] = "late"
        self.assertRedirects(self.client.post(url, payload), reverse("attendance"))
        self.assertEqual(Attendance.objects.filter(student=self.student, lesson=lesson, lesson_date=date(2026, 12, 21)).count(), 1)
        self.assertEqual(Attendance.objects.get(student=self.student, lesson=lesson).status, Attendance.Status.LATE)

    def test_wrong_role_does_not_read_another_student_profile(self):
        self.client.force_login(self.student_user)
        self.assertEqual(self.client.get(reverse("students")).status_code, 403)

