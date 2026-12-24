from datetime import date
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.db.models import Avg, Count, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.dateparse import parse_date
from django.urls import reverse
from django.utils import timezone

from .forms import AnnouncementForm, AttendanceForm, GradeForm, HomeworkForm
from .models import Announcement, Attendance, AuditLog, Grade, Homework, Lesson, SchoolClass, StudentProfile, TeachingAssignment, User


class RoleLoginView(LoginView):
    def get_success_url(self):
        if self.request.user.is_superuser:
            return reverse("admin:index")
        if self.request.user.role == User.Role.STUDENT:
            return reverse("student-dashboard")
        if self.request.user.role == User.Role.TEACHER:
            return reverse("teacher-dashboard")
        return reverse("admin:index")


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(request, *args, **kwargs):
            if request.user.role not in roles:
                return HttpResponseForbidden("У вас нет доступа к этой странице.")
            return view(request, *args, **kwargs)
        return wrapped
    return decorator


def dashboard(request):
    if not request.user.is_authenticated:
        return redirect("login")
    if request.user.is_superuser or request.user.role == User.Role.ADMIN:
        return redirect("admin:index")
    if request.user.role == User.Role.STUDENT:
        return redirect("student-dashboard")
    if request.user.role == User.Role.TEACHER:
        return redirect("teacher-dashboard")
    return redirect("admin:index")


def _student(request):
    return get_object_or_404(StudentProfile.objects.select_related("school_class", "user"), user=request.user)


def _teacher_assignments(user):
    return TeachingAssignment.objects.filter(teacher=user).select_related("school_class", "subject")


def _assignment_scope(assignments, class_path="school_class", subject_path="subject"):
    scope = Q()
    first = True
    for class_id, subject_id in assignments.values_list("school_class_id", "subject_id"):
        pair = Q(**{f"{class_path}_id": class_id, f"{subject_path}_id": subject_id})
        scope = pair if first else scope | pair
        first = False
    return Q(pk__in=[]) if first else scope


@role_required(User.Role.STUDENT)
def student_dashboard(request):
    profile = _student(request)
    grades = Grade.objects.filter(student=profile).select_related("subject", "teacher")
    average = grades.aggregate(value=Avg("value"))["value"]
    today_lessons = Lesson.objects.filter(school_class=profile.school_class, weekday=timezone.localdate().weekday()).select_related("subject", "teacher")
    homework = Homework.objects.filter(school_class=profile.school_class, deadline__gte=timezone.localdate()).select_related("subject", "teacher")[:5]
    announcements = Announcement.objects.filter(school_class=profile.school_class).select_related("teacher")[:5]
    return render(request, "school/student_dashboard.html", {"profile": profile, "average": average, "grades": grades[:6], "lessons": today_lessons, "homework": homework, "announcements": announcements})


@role_required(User.Role.TEACHER)
def teacher_dashboard(request):
    assignments = _teacher_assignments(request.user)
    class_ids = assignments.values("school_class_id")
    student_count = StudentProfile.objects.filter(school_class_id__in=class_ids).distinct().count()
    today_lessons = Lesson.objects.filter(teacher=request.user, weekday=timezone.localdate().weekday()).filter(_assignment_scope(assignments)).select_related("subject", "school_class")
    recent_homework = Homework.objects.filter(teacher=request.user).filter(_assignment_scope(assignments)).select_related("school_class", "subject")[:5]
    return render(request, "school/teacher_dashboard.html", {"assignments": assignments, "student_count": student_count, "lessons": today_lessons, "homework": recent_homework})


@role_required(User.Role.STUDENT)
def student_grades(request):
    profile = _student(request)
    grades = Grade.objects.filter(student=profile).select_related("subject", "teacher")
    subject_id = request.GET.get("subject")
    start, end = request.GET.get("from"), request.GET.get("to")
    if subject_id:
        if subject_id.isdigit():
            grades = grades.filter(subject_id=subject_id)
        else:
            messages.error(request, "Выберите корректный предмет.")
    for raw, lookup, label in ((start, "created_at__gte", "начала"), (end, "created_at__lte", "окончания")):
        if raw:
            parsed = parse_date(raw)
            if parsed:
                grades = grades.filter(**{lookup: parsed})
            else:
                messages.error(request, f"Укажите корректную дату {label}.")
    averages = Grade.objects.filter(student=profile).values("subject__name").annotate(average=Avg("value")).order_by("subject__name")
    return render(request, "school/grades.html", {"grades": grades, "subjects": profile.school_class.teaching_assignments.values("subject_id", "subject__name").distinct(), "averages": averages, "average": grades.aggregate(value=Avg("value"))["value"], "is_student": True})


@role_required(User.Role.TEACHER)
def teacher_grades(request):
    assignments = _teacher_assignments(request.user)
    grades = Grade.objects.filter(_assignment_scope(assignments, "student__school_class", "subject")).select_related("student__user", "student__school_class", "subject")
    return render(request, "school/grades.html", {"grades": grades, "averages": grades.values("student__user__first_name", "student__user__last_name", "subject__name").annotate(average=Avg("value")).order_by("student__user__last_name"), "is_student": False})


@role_required(User.Role.TEACHER)
def grade_create(request):
    form = GradeForm(request.POST or None, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        grade = form.save(commit=False)
        grade.teacher = request.user
        grade.full_clean()
        grade.save()
        AuditLog.objects.create(user=request.user, action="grade_created", entity_type="Grade", entity_id=str(grade.pk), details={"student_id": grade.student_id, "subject_id": grade.subject_id, "value": grade.value})
        messages.success(request, "Оценка сохранена.")
        return redirect("teacher-grades")
    return render(request, "school/form.html", {"form": form, "title": "Новая оценка", "submit": "Выставить оценку"})


@role_required(User.Role.TEACHER)
def grade_edit(request, pk):
    assignments = _teacher_assignments(request.user)
    grade = get_object_or_404(Grade.objects.filter(_assignment_scope(assignments, "student__school_class", "subject")), pk=pk)
    form = GradeForm(request.POST or None, instance=grade, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        saved = form.save(commit=False)
        saved.teacher = request.user
        saved.full_clean()
        saved.save()
        AuditLog.objects.create(user=request.user, action="grade_updated", entity_type="Grade", entity_id=str(saved.pk), details={"value": saved.value})
        messages.success(request, "Оценка изменена.")
        return redirect("teacher-grades")
    return render(request, "school/form.html", {"form": form, "title": "Изменить оценку", "submit": "Сохранить"})


@role_required(User.Role.TEACHER)
def grade_delete(request, pk):
    if request.method != "POST":
        return HttpResponseForbidden("Удаление выполняется только запросом POST.")
    assignments = _teacher_assignments(request.user)
    grade = get_object_or_404(Grade.objects.select_related("student__user", "subject").filter(_assignment_scope(assignments, "student__school_class", "subject")), pk=pk)
    AuditLog.objects.create(user=request.user, action="grade_deleted", entity_type="Grade", entity_id=str(grade.pk), details={"student": str(grade.student.user), "subject": grade.subject.name, "value": grade.value, "date": str(grade.created_at)})
    grade.delete()
    messages.success(request, "Оценка удалена; операция записана в журнал аудита.")
    return redirect("teacher-grades")


@role_required(User.Role.STUDENT, User.Role.TEACHER)
def homework_list(request):
    if request.user.role == User.Role.STUDENT:
        profile = _student(request)
        items = Homework.objects.filter(school_class=profile.school_class)
    else:
        assignments = _teacher_assignments(request.user)
        items = Homework.objects.filter(teacher=request.user).filter(_assignment_scope(assignments))
    subjects = items.values("subject_id", "subject__name").distinct().order_by("subject__name")
    subject_id = request.GET.get("subject")
    if subject_id:
        if subject_id.isdigit():
            items = items.filter(subject_id=subject_id)
        else:
            messages.error(request, "Выберите корректный предмет.")
    items = items.select_related("subject", "teacher", "school_class")
    today = timezone.localdate()
    return render(request, "school/homework_list.html", {"upcoming": items.filter(deadline__gte=today), "overdue": items.filter(deadline__lt=today), "subjects": subjects, "is_teacher": request.user.role == User.Role.TEACHER, "today": today})


@role_required(User.Role.TEACHER)
def homework_create(request):
    form = HomeworkForm(request.POST or None, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.teacher = request.user
        item.full_clean()
        item.save()
        AuditLog.objects.create(user=request.user, action="homework_created", entity_type="Homework", entity_id=str(item.pk), details={"title": item.title})
        messages.success(request, "Домашнее задание создано.")
        return redirect("homework")
    return render(request, "school/form.html", {"form": form, "title": "Новое домашнее задание", "submit": "Создать задание"})


@role_required(User.Role.TEACHER)
def homework_edit(request, pk):
    assignments = _teacher_assignments(request.user)
    item = get_object_or_404(Homework.objects.filter(_assignment_scope(assignments)), pk=pk, teacher=request.user)
    form = HomeworkForm(request.POST or None, instance=item, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.teacher = request.user
        item.full_clean()
        item.save()
        AuditLog.objects.create(user=request.user, action="homework_updated", entity_type="Homework", entity_id=str(item.pk), details={"title": item.title})
        messages.success(request, "Домашнее задание изменено.")
        return redirect("homework")
    return render(request, "school/form.html", {"form": form, "title": "Изменить задание", "submit": "Сохранить"})


@role_required(User.Role.TEACHER)
def homework_delete(request, pk):
    if request.method != "POST":
        return HttpResponseForbidden("Удаление выполняется только запросом POST.")
    assignments = _teacher_assignments(request.user)
    item = get_object_or_404(Homework.objects.filter(_assignment_scope(assignments)), pk=pk, teacher=request.user)
    AuditLog.objects.create(user=request.user, action="homework_deleted", entity_type="Homework", entity_id=str(item.pk), details={"title": item.title})
    item.delete()
    messages.success(request, "Задание удалено.")
    return redirect("homework")


@role_required(User.Role.STUDENT, User.Role.TEACHER)
def schedule(request):
    if request.user.role == User.Role.STUDENT:
        profile = _student(request)
        lessons = Lesson.objects.filter(school_class=profile.school_class)
    else:
        assignments = _teacher_assignments(request.user)
        lessons = Lesson.objects.filter(teacher=request.user).filter(_assignment_scope(assignments))
    lessons = lessons.select_related("school_class", "subject", "teacher")
    days = [(value, label, lessons.filter(weekday=value)) for value, label in Lesson.Weekday.choices]
    return render(request, "school/schedule.html", {"days": days})


@role_required(User.Role.STUDENT, User.Role.TEACHER)
def attendance_list(request):
    if request.user.role == User.Role.STUDENT:
        profile = _student(request)
        records = Attendance.objects.filter(student=profile)
    else:
        assignments = _teacher_assignments(request.user)
        records = Attendance.objects.filter(_assignment_scope(assignments, "lesson__school_class", "lesson__subject"))
    start, end = request.GET.get("from"), request.GET.get("to")
    for raw, lookup, label in ((start, "lesson_date__gte", "начала"), (end, "lesson_date__lte", "окончания")):
        if raw:
            parsed = parse_date(raw)
            if parsed:
                records = records.filter(**{lookup: parsed})
            else:
                messages.error(request, f"Укажите корректную дату {label}.")
    stats = records.aggregate(absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)), late=Count("id", filter=Q(status=Attendance.Status.LATE)), excused=Count("id", filter=Q(status=Attendance.Status.EXCUSED)))
    return render(request, "school/attendance.html", {"records": records.select_related("student__user", "lesson__subject", "lesson__school_class"), "stats": stats, "is_teacher": request.user.role == User.Role.TEACHER})


@role_required(User.Role.TEACHER)
def attendance_mark(request):
    instance = None
    if request.method == "POST":
        lesson_id = request.POST.get("lesson", "")
        student_id = request.POST.get("student", "")
        lesson_date = parse_date(request.POST.get("lesson_date", ""))
        if lesson_id.isdigit() and student_id.isdigit() and lesson_date:
            assignments = _teacher_assignments(request.user)
            instance = Attendance.objects.filter(
                student_id=student_id,
                lesson_id=lesson_id,
                lesson_date=lesson_date,
                lesson__teacher=request.user,
            ).filter(_assignment_scope(assignments, "lesson__school_class", "lesson__subject")).first()
    form = AttendanceForm(request.POST or None, instance=instance, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        entry = form.save(commit=False)
        entry.marked_by = request.user
        entry.full_clean()
        entry.save()
        AuditLog.objects.create(user=request.user, action="attendance_marked", entity_type="Attendance", entity_id=f"{entry.student_id}:{entry.lesson_id}:{entry.lesson_date}", details={"status": entry.status})
        messages.success(request, "Посещаемость сохранена.")
        return redirect("attendance")
    return render(request, "school/form.html", {"form": form, "title": "Отметить посещаемость", "submit": "Сохранить отметку"})


@role_required(User.Role.STUDENT, User.Role.TEACHER)
def announcements(request):
    if request.user.role == User.Role.STUDENT:
        items = Announcement.objects.filter(school_class=_student(request).school_class)
    else:
        assignments = _teacher_assignments(request.user)
        items = Announcement.objects.filter(teacher=request.user, school_class__in=assignments.values("school_class"))
    return render(request, "school/announcements.html", {"items": items.select_related("teacher", "school_class"), "is_teacher": request.user.role == User.Role.TEACHER})


@role_required(User.Role.TEACHER)
def announcement_create(request):
    form = AnnouncementForm(request.POST or None, teacher=request.user)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.teacher = request.user
        item.save()
        AuditLog.objects.create(user=request.user, action="announcement_created", entity_type="Announcement", entity_id=str(item.pk), details={"title": item.title})
        messages.success(request, "Объявление опубликовано.")
        return redirect("announcements")
    return render(request, "school/form.html", {"form": form, "title": "Новое объявление", "submit": "Опубликовать"})


@role_required(User.Role.STUDENT, User.Role.TEACHER)
def profile(request):
    student = _student(request) if request.user.role == User.Role.STUDENT else None
    assignments = _teacher_assignments(request.user) if request.user.role == User.Role.TEACHER else None
    return render(request, "school/profile.html", {"student": student, "assignments": assignments})


@role_required(User.Role.TEACHER)
def students(request):
    profiles = StudentProfile.objects.filter(school_class__in=_teacher_assignments(request.user).values("school_class")).select_related("user", "school_class").distinct()
    return render(request, "school/students.html", {"students": profiles})
