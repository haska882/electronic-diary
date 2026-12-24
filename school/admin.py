from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Announcement, Attendance, AuditLog, Grade, Homework, Lesson, SchoolClass, StudentProfile, Subject, TeacherProfile, TeachingAssignment, User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    fieldsets = BaseUserAdmin.fieldsets + (("Школьная роль", {"fields": ("role",)}),)
    add_fieldsets = BaseUserAdmin.add_fieldsets + (("Школьная роль", {"fields": ("role",)}),)
    list_display = ("username", "first_name", "last_name", "role", "is_active", "is_staff")
    list_filter = ("role", "is_active", "is_staff")


@admin.register(SchoolClass)
class SchoolClassAdmin(admin.ModelAdmin):
    list_display = ("name", "academic_year")
    search_fields = ("name", "academic_year")


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(TeachingAssignment)
class TeachingAssignmentAdmin(admin.ModelAdmin):
    list_display = ("teacher", "school_class", "subject")
    list_filter = ("school_class", "subject")


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "school_class")
    list_filter = ("school_class",)
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(TeacherProfile)
class TeacherProfileAdmin(admin.ModelAdmin):
    search_fields = ("user__username", "user__first_name", "user__last_name")


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ("student", "subject", "value", "grade_type", "teacher", "created_at")
    list_filter = ("subject", "grade_type", "created_at")
    search_fields = ("student__user__first_name", "student__user__last_name", "subject__name")
    readonly_fields = ("created_at",)

    def save_model(self, request, obj, form, change):
        creating = obj.pk is None
        super().save_model(request, obj, form, change)
        AuditLog.objects.create(user=request.user, action="grade_created" if creating else "grade_updated", entity_type="Grade", entity_id=str(obj.pk), details={"student_id": obj.student_id, "subject_id": obj.subject_id, "value": obj.value, "source": "admin"})

    def delete_model(self, request, obj):
        AuditLog.objects.create(user=request.user, action="grade_deleted", entity_type="Grade", entity_id=str(obj.pk), details={"student": str(obj.student), "subject": obj.subject.name, "value": obj.value, "date": str(obj.created_at), "source": "admin"})
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset.select_related("student__user", "subject"):
            AuditLog.objects.create(user=request.user, action="grade_deleted", entity_type="Grade", entity_id=str(obj.pk), details={"student": str(obj.student), "subject": obj.subject.name, "value": obj.value, "date": str(obj.created_at), "source": "admin"})
        super().delete_queryset(request, queryset)


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ("title", "school_class", "subject", "teacher", "deadline")
    list_filter = ("school_class", "subject", "teacher")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("school_class", "weekday", "lesson_number", "subject", "teacher", "start_time", "classroom")
    list_filter = ("school_class", "weekday", "teacher")


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "lesson", "lesson_date", "status", "marked_by")
    list_filter = ("status", "lesson_date", "lesson__school_class")


@admin.register(Announcement)
class AnnouncementAdmin(admin.ModelAdmin):
    list_display = ("title", "school_class", "teacher", "created_at")
    list_filter = ("school_class", "teacher")


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("timestamp", "user", "action", "entity_type", "entity_id")
    list_filter = ("action", "entity_type", "timestamp")
    readonly_fields = ("user", "action", "entity_type", "entity_id", "timestamp", "details")
    def has_add_permission(self, request):
        return False
    def has_change_permission(self, request, obj=None):
        return False
    def has_delete_permission(self, request, obj=None):
        return False
